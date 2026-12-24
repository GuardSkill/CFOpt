#!/usr/bin/env python3
"""Select distinct Cloudflare endpoints for Peak groups."""
import argparse
import csv
import io
import ipaddress
import os
import socket
import statistics
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor

DL_HOST = "speed.cloudflare.com"
PORTS = {443, 2053, 2083, 2087, 2096, 8443}
COLOS = {"SIN": "SG", "HKG": "HK", "NRT": "JP", "KIX": "JP", "FUK": "JP",
         "OKA": "JP", "ICN": "KR", "TPE": "TW", "KHH": "TW"}


def tcp_probe(item):
    ip, ports = item
    for port in sorted(ports, key=lambda p: (p != 443, p))[:2]:
        times = []
        for _ in range(4):
            start = time.monotonic()
            try:
                with socket.create_connection((ip, port), timeout=1):
                    times.append((time.monotonic() - start) * 1000)
            except OSError:
                break
        if len(times) == 4 and statistics.mean(times) <= 180:
            return ip, port, statistics.mean(times), statistics.stdev(times)
    return None


def check_entry(item):
    ip, port, latency, jitter = item
    cmd = ["curl", "--noproxy", "*", "-fsS", "--connect-timeout", "3", "--max-time", "8",
           "--resolve", f"{DL_HOST}:{port}:{ip}"]
    url = f"https://{DL_HOST}:{port}/"
    try:
        trace = subprocess.run(cmd + [url + "cdn-cgi/trace"], capture_output=True, text=True, check=True)
        colo = next((line[5:] for line in trace.stdout.splitlines() if line.startswith("colo=")), "")
        if colo not in COLOS:
            return None
        speeds = []
        for _ in range(2):
            result = subprocess.run(cmd + [url + "__down?bytes=524288", "-o", "/dev/null",
                                          "-w", "%{http_code} %{size_download} %{speed_download}"],
                                    capture_output=True, text=True, check=True)
            status, size, speed = result.stdout.split()
            if status != "200" or int(size) != 524288:
                return None
            speeds.append(float(speed) / 1_000_000)
    except (OSError, ValueError, subprocess.CalledProcessError):
        return None
    if min(speeds) < 0.5:
        return None
    return dict(ip=ip, port=port, colo=colo, lat=latency, jit=jitter,
                min=min(speeds), avg=statistics.mean(speeds))


def select_peak(generic_path, top_n):
    candidates = {}
    with open(generic_path, encoding="ascii", newline="") as stream:
        for row in csv.reader(stream):
            if len(row) < 3 or not row[2].startswith("generic-"):
                continue
            try:
                ip = ipaddress.IPv4Address(row[0].strip())
                port = int(row[1])
            except ValueError:
                continue
            if ip.is_global and not ip.is_multicast and port in PORTS:
                candidates.setdefault(str(ip), set()).add(port)
    with ThreadPoolExecutor(20) as pool:
        passed = [p for p in pool.map(tcp_probe, candidates.items()) if p]
    passed.sort(key=lambda p: (p[2], p[3], p[0]))
    with ThreadPoolExecutor(4) as pool:
        rows = [row for row in pool.map(check_entry, passed[:65]) if row]
    print(f"Peak: {len(candidates)} unique IPs, {len(passed)} passed TCP, {len(rows)} passed downloads")
    rows.sort(key=lambda r: (-r["min"], r["lat"], r["jit"]))
    return rows[:top_n]


def merge_into_csv(csv_path, peak_rows):
    with open(csv_path, encoding="utf-8-sig", newline="") as f:
        raw = f.read()
    lines = raw.splitlines()
    if not lines:
        return
    header = lines[0]
    selected = {(r["ip"], str(r["port"])) for r in peak_rows}
    kept = [line for line in lines[1:] if line.strip() and "PK#" not in line
            and tuple(line.split(",", 2)[:2]) not in selected]
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["IP地址", "端口", "数据中心", "城市", "TLS", "已发送", "已接收", "丢包率", "平均延迟", "下载速度(MB/s)"])
    for i, r in enumerate(peak_rows, 1):
        w.writerow([r["ip"], r["port"], r["colo"], "%s [PK#%02d %.1fMB/s]" % (COLOS[r["colo"]], i, r["avg"]),
                    "true", 4, 4, 0, "%.2f" % r["lat"], "%.2f" % r["avg"]])
    new_rows = out.getvalue().splitlines()[1:]
    tmp = csv_path + ".peak.tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(header + "\n" + "\n".join(new_rows + kept) + "\n")
    os.replace(tmp, csv_path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--generic", required=True)
    ap.add_argument("--csv", required=True)
    ap.add_argument("--top", type=int, default=10)
    args = ap.parse_args()
    rows = select_peak(args.generic, args.top)
    if not rows:
        print("peak_entry_pool: no qualifying entries; keeping CSV unchanged")
        return 1
    merge_into_csv(args.csv, rows)
    print("peak_entry_pool: appended %d PK# rows: %s" % (
        len(rows), ", ".join("%s:%d %.1fMB/s" % (r["ip"], r["port"], r["avg"]) for r in rows)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
