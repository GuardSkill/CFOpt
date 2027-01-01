"""Private OpenWrt route measurements. Only anonymous public candidate rows leave the router."""
import concurrent.futures as futures
import csv, json, os, re, subprocess, sys, time, statistics
from pathlib import Path
from refresh_custom_feeds import ws_check, ipv4, rotate, atomic, NAME

WORK = Path("/opt/cfopt-work")
REGIONS = {
    "JP": "NRT KIX OKA FUK",
    "KR": "ICN",
    "HK": "HKG",
    "TW": "TPE KHH",
    "SG": "SIN",
    "US": "LAX SJC SEA PDX PHX DEN DFW ORD ATL MIA IAD EWR JFK BOS",
    "GB": "LHR MAN EDI",
    "DE": "FRA TXL BER MUC DUS HAM",
}
CODES = {colo: k for k, v in REGIONS.items() for colo in v.split()}
PORTS = {443, 2053, 2083, 2087, 2096, 8443}


def read_profile(path):
    # Keep credentials, WS paths and hostnames out of command arguments, logs and feeds.
    ruby = """
    YAML.safe_load(File.read(ARGV[0]))['proxies'].each do |p|
      next unless p['network']=='ws' && p['tls'] && p['type']=='vless'
      path=p.dig('ws-opts','path').to_s
      code=p['name'].to_s.split[1]
      next unless code && code.match?(/^[A-Z]{2}$/) && path.start_with?('/')
      puts [code,p['server'],p['port'],p['servername'],p['uuid'],path,p.dig('ech-opts','query-server-name'),p['client-fingerprint']].map{|s| s.to_s.unpack1('H*')}.join(':')
    end
    """
    raw = subprocess.check_output(
        ["ruby", "-ryaml", "-e", ruby, path], timeout=10, stderr=subprocess.DEVNULL
    )
    entries = []
    for line in raw.decode().splitlines():
        code, host, port, sni, uuid, path, ech, fp = [
            bytes.fromhex(s).decode() for s in line.split(":")
        ]
        if code in REGIONS and int(port) in PORTS and not re.search(r"\s", path + sni):
            entries.append((code, host, int(port), sni, uuid, path, ech, fp))
    if not entries:
        raise ValueError("No WS TLS entries")
    return entries


def candidates(entries, feed, period):
    pool = {}

    def add(ip, port, speed=0):
        if ipv4(ip) and port in PORTS:
            pool[ip, port] = max(speed, pool.get((ip, port), 0))

    for code, ip, port, *_ in entries:
        add(ip, port)
    for code in REGIONS:
        previous = [
            r
            for r in feed.get("route_quality", {}).get("rows", [])
            if r["country"] == code
        ]
        for r in sorted(previous, key=lambda r: r["ms"])[:8]:
            add(r["server"], r["port"])
    for k in ("ips", "jp_ws"):
        for r in feed.get(k, {}).get("rows", [])[:22]:
            add(r["server"], r["port"])
    for ip in rotate(feed.get("cleanip", {}).get("rows", []), 20, period):
        add(ip, 443)
    csv_path = WORK / "CloudflareSpeedTest.csv"
    if csv_path.exists():
        with csv_path.open(encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                try:
                    if (
                        row["城市"].split()[0] in REGIONS
                        and row["TLS"].lower() == "true"
                        and float(row["丢包率"]) == 0
                    ):
                        add(row["IP地址"], int(row["端口"]), float(row["下载速度(MB/s)"]))
                except (KeyError, ValueError, IndexError, TypeError):
                    continue
    for code, count in [
        ("KR", 25),
        ("TW", 10),
        ("HK", 18),
        ("US", 6),
        ("DE", 5),
        ("GB", 5),
    ]:
        path = WORK / "extract" / "443" / (code + ".txt")
        if path.exists():
            for ip in rotate(path.read_text().splitlines(), count, period):
                add(ip.strip(), 443)
    for code in ("KR", "SG", "HK", "TW"):
        for port in sorted(PORTS):
            path = WORK / "extract" / str(port) / (code + ".txt")
            if path.exists() and (port != 443 or code == "SG"):
                for ip in rotate(
                    path.read_text().splitlines(), 48 if port == 443 else 8, period
                ):
                    add(ip.strip(), port)
    return dict(list(pool.items())[:512])


def qualify(entries, feed, period):
    plain = [r for r in entries if "proxyip=" not in r[5]]
    pool = candidates(entries, feed, period)

    def probe(item):
        i, (ip, port) = item
        r = plain[(i + period) % len(plain)]
        a = ws_check((ip, port, r[3], r[5]), allowed=CODES)
        if a:
            a["country"] = CODES[a["region"]]
            a["speed"] = pool[ip, port]
            a["slot"] = (i + period) % len(plain)
        return a

    with futures.ThreadPoolExecutor(7) as ex:
        rows = [r for r in ex.map(probe, enumerate(pool)) if r]
    print(
        "checked",
        len(pool),
        "passed",
        {k: sum(x["country"] == k for x in rows) for k in REGIONS},
        flush=True,
    )
    return rows


def shortlist(rows, limit):
    ordered = sorted(
        rows, key=lambda r: (r["latency"] + 150 / (1 + r["speed"]), -r["speed"])
    )
    seen = set()
    distinct = []

    for row in ordered:
        prefix = row["server"].rsplit(".", 1)[0]
        if prefix not in seen:
            distinct.append(row)
        seen.add(prefix)
    return (distinct[:4] + [x for x in ordered if x not in distinct[:4]])[:limit]


def proxy(row, target, name, exit_ip=""):
    code, ip, port, host, uuid, path, ech, fp = target
    if exit_ip:
        base, sep, query = path.partition("?")
        path = base.rstrip("/") + "/proxyip=" + exit_ip + sep + query
    node = {
        "name": name,
        "type": "vless",
        "server": row["server"],
        "port": row["port"],
        "uuid": uuid,
        "network": "ws",
        "tls": True,
        "servername": host,
        "client-fingerprint": fp or "chrome",
        "ws-opts": {"headers": {"Host": host}, "path": path},
    }
    if ech:
        node["ech-opts"] = {"enable": True, "query-server-name": ech}
    return node


def measure(nodes, rounds=2, url="https://www.gstatic.com/generate_204"):
    import secrets, tempfile, urllib.parse, urllib.request

    token = secrets.token_hex(24)
    controller = "127.0.0.1:19857"
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def get(path):
        req = urllib.request.Request(
            "http://" + controller + path, headers={"Authorization": "Bearer " + token}
        )
        with opener.open(req, timeout=7) as res:
            return json.load(res)

    def test(p):
        try:
            return int(
                get(
                    "/proxies/"
                    + p["name"]
                    + "/delay?timeout=5200&url="
                    + urllib.parse.quote(url, safe="")
                )["delay"]
            )
        except Exception:
            return 0

    with tempfile.TemporaryDirectory() as td:
        atomic(
            Path(td) / "config.yaml",
            {
                "external-controller": controller,
                "secret": token,
                "log-level": "silent",
                "proxies": nodes,
            },
        )
        with subprocess.Popen(
            ["/etc/openclash/core/clash_meta", "-d", td],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ) as proc:
            try:
                for _ in range(50):
                    if proc.poll() is not None:
                        raise RuntimeError("Probe exited")
                    try:
                        get("/version")
                        break
                    except OSError:
                        time.sleep(0.1)
                else:
                    raise RuntimeError("Probe unavailable")
                with futures.ThreadPoolExecutor(6) as pool:
                    samples = [list(pool.map(test, nodes)) for i in range(rounds)]
                return list(zip(*samples))
            finally:
                proc.terminate()


def score(samples):
    if not samples or min(samples) <= 0:
        return None
    return round((statistics.median(samples) + max(samples)) / 2)


def benchmark(entries, rows):
    plain = [r for r in entries if "proxyip=" not in r[5]]
    selected = []
    live = {(r[1], r[2]) for r in plain}
    for code in REGIONS:
        limit = {"JP": 17, "SG": 32, "KR": 36, "HK": 14}.get(code, 12)
        region = [x for x in rows if x["country"] == code]
        incumbent = [x for x in region if (x["server"], x["port"]) in live][:8]
        selected.extend(incumbent)
        selected.extend(
            shortlist([x for x in region if x not in incumbent], limit - len(incumbent))
        )
    nodes = [
        proxy(r, plain[r["slot"] % len(plain)], "m" + str(i))
        for i, r in enumerate(selected)
    ]
    if not nodes:
        return []
    samples = measure(nodes, 3)
    ranked = []
    for r, t in zip(selected, samples):
        if score(t):
            ranked.append(dict(r, ms=score(t)))
    return sorted(ranked, key=lambda r: r["ms"])


def publish(rows):
    clean = [{key: r[key] for key in ("server", "port", "country", "ms")} for r in rows]
    if len(clean) < 16 or len({r["country"] for r in clean}) < 3:
        raise RuntimeError("Insufficient results, keeping previous measurements")
    atomic(WORK / "route-quality.json", dict(timestamp=int(time.time()), rows=clean))


def main(profile):
    entries = read_profile(profile)
    feed = json.loads((Path("/www") / NAME).read_text())
    rows = qualify(entries, feed, int(time.time() // 3600))
    publish(benchmark(entries, rows))


if __name__ == "__main__":
    main(sys.argv[1])
