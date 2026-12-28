"""Refresh public CDN candidates on OpenWrt and import them on a NAS over pinned TLS."""
import concurrent.futures
from datetime import datetime
import hashlib
import http.client
import ipaddress
import json
import os
from pathlib import Path
import re
import socket
import ssl
import sys
import tempfile
import time
import urllib.request

# Additional hostnames from 0xkaka/cf-node-launcher, tested like all other candidates.
HOSTS_FILE = Path(__file__).with_name("launcher_domains.txt")
if not HOSTS_FILE.exists():
    HOSTS_FILE = Path(__file__).resolve().parents[1] / "launcher_domains.txt"
BESTCF = "https://raw.githubusercontent.com/cmliu/CF-Pages-BestCF/main/cf_domains.txt"
CLEAN = "https://cleanip.io/api/cf-best-ip?format=txt"
VVHAN = "https://api.4ce.cn/api/bestCFIP"
NAME = "cfopt-public-candidates.json"
HOST = "speed.cloudflare.com"
CTX = ssl.create_default_context()


def atomic(path, data, mode=0o600):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(json.dumps(data, ensure_ascii=False, allow_nan=False).encode())
    os.chmod(f.name, mode)
    os.replace(f.name, path)


def ipv4(value):
    try:
        ip = ipaddress.IPv4Address(value)
        return ip.is_global and not ip.is_multicast
    except ValueError:
        return False


def domain(value):
    return (
        isinstance(value, str)
        and len(value) <= 253
        and bool(
            re.fullmatch(
                r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}", value
            )
        )
    )


def fetch(url):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for retry in range(2):
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "CFOpt-candidate-pool/1.0"}
            )
            with opener.open(req, timeout=10) as r:
                return r.read(1024 * 1024).decode("utf-8-sig")
        except (OSError, ValueError, http.client.HTTPException):
            if retry:
                return ""


def measure(host):
    try:
        ip = next(
            x[4][0]
            for x in socket.getaddrinfo(host, 443, socket.AF_INET, socket.SOCK_STREAM)
            if ipv4(x[4][0])
        )
        start = time.monotonic()
        with socket.create_connection((ip, 443), timeout=3) as sock:
            with CTX.wrap_socket(sock, server_hostname=HOST) as tls:
                ms = round(1000 * (time.monotonic() - start), 1)
                tls.sendall(
                    b"GET /cdn-cgi/trace HTTP/1.1\r\nHost: speed.cloudflare.com\r\nConnection: close\r\n\r\n"
                )
                response = http.client.HTTPResponse(tls)
                response.begin()
                colo = re.search(rb"(?m)^colo=([A-Z]{3})\s*$", response.read(4096))
                if response.status == 200 and colo and ms < 1500:
                    return dict(
                        server=host,
                        port=443,
                        latency=ms,
                        speed=0,
                        region=colo[1].decode(),
                        source="CFOpt-" + colo[1].decode()
                        if ipv4(host)
                        else "BestCF 域名",
                    )
    except (OSError, StopIteration, ValueError, http.client.HTTPException):
        return None


def rotate(values, count, period):
    # Walk a stable permutation instead of drawing the same subset each run.
    seq = sorted(set(values), key=lambda h: hashlib.sha256(h.encode()).digest())
    start = (period * count) % max(len(seq), 1)
    return (seq[start:] + seq[:start])[:count]


def vvhan_ips(text, now):
    try:
        data = json.loads(text)["data"]
        if data.get("updatedAt"):
            stamp = datetime.fromisoformat(data["updatedAt"].replace("Z", "+00:00"))
            if not -120 <= now - stamp.timestamp() <= 7200:
                return []
        return list(
            dict.fromkeys(
                r["ip"]
                for r in data["items"]
                if r.get("loss") == 0 and ipv4(r.get("ip"))
            )
        )[:64]
    except (KeyError, TypeError, ValueError, AttributeError):
        return []


def produce(path):
    now = int(time.time())
    try:
        old = json.loads(path.read_text())
    except (OSError, ValueError):
        old = {}
    status = {}
    out = dict(old)

    def update(key, rows, minimum):
        if len(rows) >= minimum:
            out[key] = dict(timestamp=now, rows=rows)
        status[key] = dict(valid=len(rows), refreshed=len(rows) >= minimum)

    clean = [
        v.split("#")[0].strip()[:-4]
        for v in fetch(CLEAN).splitlines()
        if v.split("#")[0].strip().endswith(":443")
    ]
    clean = list(dict.fromkeys(v for v in clean if ipv4(v)))[:128]
    update("cleanip", clean, 5)
    vv = vvhan_ips(fetch(VVHAN), now)
    update("vvhan", vv, 1)
    if (
        all(
            now - old.get(k, {}).get("timestamp", 0) < 10500 for k in ("domains", "ips")
        )
        or now - old.get("last_probe", 0) < 1700
    ):
        status.update(
            {
                k: old["status"][k]
                for k in ("domains", "ips", "tested", "bestcf_count")
                if k in old.get("status", {})
            }
        )
        out.update(status=status, generated=now)
        atomic(path, out, 0o644)
        return
    out["last_probe"] = now
    domains = [
        v.split("#")[0].strip().lower().split(":")[0]
        for v in fetch(BESTCF).splitlines()
    ]
    domains = {v for v in domains if domain(v)}
    status["bestcf_count"] = len(domains)
    period = now // 10800

    def prior(key):
        return [r["server"] for r in old.get(key, {}).get("rows", [])]

    extra = [
        h for h in HOSTS_FILE.read_text(encoding="ascii").splitlines() if domain(h)
    ]
    names = list(
        dict.fromkeys(
            extra + prior("domains") + rotate(domains - set(extra), 64, period)
        )
    )
    jp = fetch(CLEAN + "&region=JP&count=50").splitlines()
    japan = [
        line.split(":")[0]
        for line in jp
        if ipv4(line.split(":")[0]) and ":443#" in line
    ]
    ips = prior("ips") + japan + rotate(clean, 24, period) + vv
    # Keep sampling the previously successful NRT Cloudflare prefixes.
    for prefix in ("172.64.229.", "172.64.53."):
        ips += rotate([prefix + str(i) for i in range(1, 255)], 18, period)
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        results = [r for r in pool.map(measure, dict.fromkeys(names + ips)) if r]
    results.sort(key=lambda r: r["latency"])
    domain_rows = [r for r in results if domain(r["server"])]
    ip_rows = [r for r in results if ipv4(r["server"])]
    nrt = [r for r in ip_rows if r["region"] == "NRT"]
    # Keep an NRT shortlist alongside the fastest measured alternatives.
    picks = nrt[:20] + [r for r in ip_rows if r not in nrt[:20]]
    update("ips", picks[:30], 10)
    update("domains", domain_rows[:22], 5)
    status["tested"] = dict(domains=len(names), ips=len(set(ips)), nrt=len(nrt))
    out.update(status=status, generated=now)
    atomic(path, out, 0o644)
    print(now, status, flush=True)


def consume(host, fingerprint, root):
    # The router uses a local certificate. Pin it before sending the GET.
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    conn = http.client.HTTPSConnection(host, timeout=10, context=ctx)
    conn.connect()
    if (
        hashlib.sha256(conn.sock.getpeercert(binary_form=True)).hexdigest()
        != fingerprint
    ):
        raise ValueError("Router TLS certificate changed")
    conn.request("GET", "/" + NAME)
    res = conn.getresponse()
    if res.status != 200:
        raise ValueError("Router feed unavailable")
    data = json.loads(res.read(256 * 1024))
    conn.close()
    now = time.time()
    if not -120 <= now - data["generated"] <= 7200:
        raise ValueError("Stale router feed")
    install(data, root, now)


def install(data, root, now):
    for key, target, age in [
        ("ips", "custom-ip-candidates.json", 14400),
        ("domains", "custom-domain-candidates.json", 14400),
        ("cleanip", "public-custom-cleanip.txt", 1800),
        ("vvhan", "public-custom-vvhan.txt", 1800),
    ]:
        part = data.get(key, {})
        path = root / target
        stamp = part.get("timestamp", 0)
        if not -120 <= now - stamp <= age or (
            path.exists() and path.stat().st_mtime >= stamp
        ):
            continue
        rows = part["rows"]
        if not rows:
            continue
        if key in ("ips", "domains"):
            valid = ipv4 if key == "ips" else domain
            if any(not valid(v["server"]) or v["port"] != 443 for v in rows):
                raise ValueError("Invalid candidate")
            atomic(path, rows)
        elif all(ipv4(v) for v in rows):
            if key == "vvhan":
                atomic(path, dict(data=dict(items=[dict(ip=v, loss=0) for v in rows])))
            else:
                tmp = path.with_suffix(".incoming")
                tmp.write_text("".join(v + ":443\n" for v in rows))
                os.chmod(tmp, 0o600)
                os.replace(tmp, path)
        else:
            raise ValueError("Invalid public IP")
        os.utime(path, (stamp, stamp))
        print(key, len(rows))
    atomic(
        root / "candidate-health.json",
        dict(
            generated=data["generated"],
            status=data["status"],
            timestamps={
                k: v["timestamp"]
                for k, v in data.items()
                if isinstance(v, dict) and "timestamp" in v
            },
        ),
    )


if __name__ == "__main__":
    if sys.argv[1] == "produce":
        produce(Path(sys.argv[2]) / NAME)
    elif sys.argv[1] == "consume":
        consume(sys.argv[2], sys.argv[3], Path(sys.argv[4]))
