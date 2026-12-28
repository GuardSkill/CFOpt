#!/usr/bin/env python3
import argparse
import concurrent.futures
import ipaddress
import json
import math
import os
import socket
import sys
import time
import urllib.request
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse


DEFAULT_COUNTRIES = ("IE", "AT", "AU", "KR", "HK", "TW", "SG", "JP", "DE", "GB")
DEFAULT_CHECKER_URL = "https://api.090227.xyz/check"


def direct_urlopen(request, timeout):
    # The checker runs the measurement from the receiving Cloudflare colo. Do
    # not let a runner-side HTTP proxy silently move that vantage point.
    return urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=timeout)


def load_text(source):
    parsed = urlparse(source)
    if parsed.scheme in ("http", "https"):
        request = urllib.request.Request(source, headers={"User-Agent": "CFOptProxyipBest/1.0"})
        with direct_urlopen(request, timeout=30) as response:
            return response.read().decode("utf-8-sig")
    if parsed.scheme == "file":
        with urllib.request.urlopen(source, timeout=30) as response:
            return response.read().decode("utf-8-sig")
    return Path(source).read_text(encoding="utf-8-sig")


def parse_source(text, countries):
    country_set = {country.upper() for country in countries}
    pools = {country: [] for country in country_set}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "#" not in line:
            continue
        address, country = line.rsplit("#", 1)
        address = address.strip()
        country = country.strip().upper()
        if country not in country_set or not address:
            continue
        if address not in pools[country]:
            pools[country].append(address)
    return pools


def split_host_port(address):
    value = address.strip()
    default_port = 443
    if value.startswith("[") and "]:" in value:
        host, port = value.rsplit("]:", 1)
        return host + "]", int(port)
    if value.count(":") == 1:
        host, port = value.rsplit(":", 1)
        try:
            return host, int(port)
        except ValueError:
            return value, default_port
    return value, default_port


def tcp_probe_one(address, timeout):
    host, port = split_host_port(address)
    if host.startswith("[") and host.endswith("]"):
        host = host[1:-1]
    started = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=timeout) as connection:
            return time.perf_counter() - started, address
    except OSError:
        pass
    return float("inf"), address


def prefilter_pool(addresses, limit, timeout, workers):
    if not addresses:
        return []
    worker_count = max(1, min(workers, len(addresses)))
    with concurrent.futures.ThreadPoolExecutor(max_workers=worker_count) as executor:
        results = list(executor.map(lambda item: tcp_probe_one(item, timeout), addresses))
    reachable = [item for item in results if item[0] != float("inf")]
    ranked = sorted(reachable, key=lambda item: item[0])
    return [address for _latency, address in ranked[:limit]]


def valid_exit_ip(probe):
    if not isinstance(probe, dict) or probe.get("ok") is not True:
        return False
    exit_data = probe.get("exit")
    if not isinstance(exit_data, dict):
        return False
    value = exit_data.get("ip") or exit_data.get("ipAddress")
    try:
        ipaddress.ip_address(value)
    except (TypeError, ValueError):
        return False
    return True


def parse_checker_result(payload):
    if not isinstance(payload, dict) or payload.get("success") is not True:
        return None
    probes = payload.get("probe_results")
    if not isinstance(probes, dict) or not any(valid_exit_ip(probe) for probe in probes.values()):
        return None
    try:
        latency = float(payload["responseTime"])
    except (KeyError, TypeError, ValueError):
        return None
    return latency if math.isfinite(latency) and latency >= 0 else None


def checker_request_url(checker_url, address, timeout):
    parsed = urlparse(checker_url)
    query = dict(parse_qsl(parsed.query, keep_blank_values=True))
    query.update({"proxyip": address, "timeoutMs": str(max(1, round(timeout * 1000)))})
    return urlunparse(parsed._replace(query=urlencode(query)))


class CheckerUnavailable(RuntimeError):
    pass


def check_one(address, timeout, checker_url):
    request = urllib.request.Request(
        checker_request_url(checker_url, address, timeout),
        headers={"Accept": "application/json", "User-Agent": "CFOptProxyipBest/2.0"},
    )
    # Never send the private Worker's credential to a backup checker or redirect.
    if checker_url == os.getenv("PROXYIP_BEST_AUTH_URL") and checker_url.startswith("https://"):
        token = os.environ["PROXYIP_BEST_AUTH_TOKEN"]
        request.add_unredirected_header("Authorization", "Bearer " + token)
    # The reference checker applies the timeout separately to TCP, TLS, and
    # HTTP. Allow enough wall time for those stages plus the HTTP round trip.
    request_timeout = max(5.0, timeout * 4 + 2)
    try:
        with direct_urlopen(request, timeout=request_timeout) as response:
            if response.status != 200:
                return float("inf"), address, False
            payload = json.loads(response.read().decode("utf-8"))
        probes = payload.get("probe_results") if isinstance(payload, dict) else None
        if isinstance(probes, dict) and probes and all(
            isinstance(p, dict) and "connect() is not available in Snippets" in str(p.get("error"))
            for p in probes.values()
        ):
            raise CheckerUnavailable("connect() is not available in Snippets")
        latency = parse_checker_result(payload)
        if latency is not None:
            return latency, address, True
        recognized = (isinstance(probes, dict) and payload.get("success") is False
                      and any(isinstance(p, dict) and p.get("ok") is False for p in probes.values()))
        return float("inf"), address, recognized
    except (OSError, UnicodeError, json.JSONDecodeError):
        pass
    return float("inf"), address, False


def rank_pool(addresses, limit, timeout, workers, checker_url, prefilter_timeout, prefilter_multiplier):
    prefilter_limit = max(limit, limit * prefilter_multiplier)
    candidates = prefilter_pool(addresses, prefilter_limit, prefilter_timeout, workers)
    if not candidates:
        return [], 0, 0
    worker_count = max(1, min(workers, len(candidates)))
    with concurrent.futures.ThreadPoolExecutor(max_workers=worker_count) as executor:
        results = list(executor.map(lambda item: check_one(item, timeout, checker_url), candidates))
    reachable = [item for item in results if item[0] != float("inf")]
    checker_responses = sum(1 for item in results if item[2])
    source_order = {address: index for index, address in enumerate(addresses)}
    ranked = sorted(reachable, key=lambda item: (item[0], source_order[item[1]]))
    return [address for _latency, address, _responded in ranked[:limit]], len(candidates), checker_responses


def checker_is_healthy(attempted, responses, minimum_ratio):
    return attempted > 0 and responses >= max(1, math.ceil(attempted * minimum_ratio))


def parse_country_limits(value):
    limits = {}
    for raw_item in (value or "").split(","):
        item = raw_item.strip()
        if not item:
            continue
        if "=" not in item:
            raise argparse.ArgumentTypeError(f"invalid country limit '{item}', expected COUNTRY=LIMIT")
        country, raw_limit = item.split("=", 1)
        country = country.strip().upper()
        if not country:
            raise argparse.ArgumentTypeError(f"invalid country limit '{item}', missing country")
        try:
            limit = int(raw_limit.strip())
        except ValueError as exc:
            raise argparse.ArgumentTypeError(f"invalid country limit '{item}', limit must be an integer") from exc
        if limit < 1:
            raise argparse.ArgumentTypeError(f"invalid country limit '{item}', limit must be >= 1")
        limits[country] = limit
    return limits


def main():
    parser = argparse.ArgumentParser(description="Generate proxyip-best.txt using Cloudflare Worker-side ProxyIP validation.")
    parser.add_argument("--source", default="https://zip.cm.edu.kg/all.txt")
    parser.add_argument("--output", required=True)
    parser.add_argument("--countries", default=",".join(DEFAULT_COUNTRIES))
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--country-limits", default="", help="Comma-separated COUNTRY=LIMIT overrides, for example HK=50.")
    parser.add_argument("--timeout", type=float, default=3.0, help="Per TCP/TLS/HTTP stage timeout used by the Worker checker.")
    parser.add_argument("--workers", type=int, default=32)
    parser.add_argument("--backup-checker-url", default=os.getenv("PROXYIP_BEST_BACKUP_CHECKER_URL", ""))
    parser.add_argument("--min-entries", type=int, default=1)
    parser.add_argument("--checker-url", default=DEFAULT_CHECKER_URL, help="CF-Workers-CheckProxyIP compatible /check endpoint.")
    parser.add_argument("--checker-min-response-ratio", type=float, default=0.5, help="Minimum recognized checker response ratio before fresh results are trusted.")
    parser.add_argument("--fallback-source", default="", help="Previously published list retained per country when the checker is unavailable.")
    parser.add_argument("--prefilter-timeout", type=float, default=0.75, help="Runner-side TCP prefilter timeout.")
    parser.add_argument("--prefilter-multiplier", type=int, default=5, help="Number of TCP-reachable candidates sent to the checker per output slot.")
    args = parser.parse_args()

    if args.limit < 1 or args.min_entries < 1:
        parser.error("limits must be positive")
    if args.timeout <= 0 or args.prefilter_timeout <= 0 or args.workers < 1 or args.prefilter_multiplier < 1:
        parser.error("timeouts, workers, and prefilter multiplier must be positive")
    if not 0 < args.checker_min_response_ratio <= 1:
        parser.error("checker minimum response ratio must be in (0, 1]")

    countries = [item.strip().upper() for item in args.countries.split(",") if item.strip()]
    country_limits = parse_country_limits(args.country_limits)
    pools = parse_source(load_text(args.source), countries)
    fallback_pools = parse_source(load_text(args.fallback_source), countries) if args.fallback_source else {}
    lines = []
    fresh = 0
    checkers = {"primary": args.checker_url}
    if args.backup_checker_url and args.backup_checker_url != args.checker_url:
        checkers["backup"] = args.backup_checker_url
    for country in countries:
        country_limit = country_limits.get(country, args.limit)
        for name, url in list(checkers.items()):
            try:
                ranked, attempted, responses = rank_pool(
                    pools[country], country_limit, args.timeout, args.workers, url,
                    args.prefilter_timeout, args.prefilter_multiplier,
                )
            except CheckerUnavailable as exc:
                print(f"WARN: disabling {name} checker for this run: {exc}", file=sys.stderr)
                del checkers[name]
                continue
            print(f"{country} {name}: source={len(pools[country])} recognized={responses}/{attempted} "
                  f"selected={len(ranked)}", file=sys.stderr)
            if ranked and checker_is_healthy(attempted, responses, args.checker_min_response_ratio):
                fresh += len(ranked)
                break
        else:
            ranked = fallback_pools.get(country, [])[:country_limit]
            if args.fallback_source and not ranked:
                raise RuntimeError(f"No usable results or fallback for {country}")
            print(f"WARN: {country} no trusted results, retained={len(ranked)}", file=sys.stderr)
        lines.extend(f"{address}#{country}" for address in ranked)

    if not fresh or len(lines) < args.min_entries:
        raise RuntimeError(f"ProxyIP publication blocked: fresh={fresh}, total={len(lines)}, minimum={args.min_entries}")
    print(f"ProxyIP fresh={fresh} retained={len(lines) - fresh}", file=sys.stderr)

    # Keep the published list stable across Linux and Windows runners.
    output_path = Path(args.output)
    temporary_path = output_path.with_name(output_path.name + ".tmp")
    with temporary_path.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write("\n".join(lines) + ("\n" if lines else ""))
    temporary_path.replace(output_path)


if __name__ == "__main__":
    main()
