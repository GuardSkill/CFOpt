#!/usr/bin/env python3
"""Benchmark classic Cloudflare anycast (AS13335) entries and append the
evening-peak top 10 as PK# rows to the published CTC_CD CSV.

Runs inside the cfopt netns (direct Chengdu Telecom path). Candidate list is
the generic-candidates.csv produced by generic_candidate_pool.py; only
generic-as13335 rows are used. Two-round download speed via
speed.cloudflare.com; rows ranked by min speed, then latency/jitter.
"""
import argparse
import csv
import io
import os
import socket
import statistics
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor

DL_URL = "https://speed.cloudflare.com:%d/__down?bytes=20000000"
DL_HOST = "speed.cloudflare.com"
MAX_DL = 80


def tcp_probe(item):
    ip, port = item
    times, ok = [], 0
    for _ in range(3):
        s = socket.socket()
        s.settimeout(0.8)
        t0 = time.perf_counter()
        try:
            s.connect((ip, port))
            ok += 1
            times.append((time.perf_counter() - t0) * 1000)
        except Exception:
            pass
        finally:
            s.close()
    mean = statistics.mean(times) if times else 9999
    jit = statistics.stdev(times) if len(times) > 1 else 0
    return ip, port, ok, mean, jit


def download(ip, port, secs=2.5):
    cmd = ["curl", "-sk", "--resolve", "%s:%d:%s" % (DL_HOST, port, ip),
           "--max-time", str(secs), "-o", "/dev/null", "-w", "%{speed_download} %{http_code}",
           DL_URL % port]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=secs + 2)
        parts = (p.stdout or "").strip().split()
        if len(parts) >= 2 and parts[1] == "200":
            return float(parts[0]) / 1024 / 1024
    except Exception:
        pass
    return 0.0


def dl_both(item):
    ip, port = item[0], item[1]
    return ip, port, download(ip, port), download(ip, port)


def select_peak(generic_path, top_n):
    cands = set()
    with open(generic_path, encoding="ascii", newline="") as f:
        for row in csv.reader(f):
            if len(row) >= 3 and row[2] == "generic-as13335":
                try:
                    port = int(row[1])
                except ValueError:
                    continue
                if 1 <= port <= 65535:
                    cands.add((row[0].strip(), port))
    if not cands:
        return []
    with ThreadPoolExecutor(64) as ex:
        probes = list(ex.map(tcp_probe, sorted(cands)))
    passed = [p for p in probes if p[2] >= 2 and p[3] <= 250]
    passed.sort(key=lambda p: p[3])
    passed = passed[:MAX_DL]
    if not passed:
        return []
    with ThreadPoolExecutor(16) as ex:
        speeds = {(ip, port): (a, b) for ip, port, a, b in ex.map(dl_both, passed)}
    rows = []
    for ip, port, ok, mean, jit in passed:
        a, b = speeds.get((ip, port), (0.0, 0.0))
        if a <= 0 or b <= 0:
            continue
        rows.append({"ip": ip, "port": port, "lat": mean, "jit": jit, "min": min(a, b), "avg": (a + b) / 2})
    rows.sort(key=lambda r: (-r["min"], r["jit"], r["lat"]))
    return rows[:top_n]


def merge_into_csv(csv_path, peak_rows):
    with open(csv_path, encoding="utf-8-sig", newline="") as f:
        raw = f.read()
    lines = raw.splitlines()
    if not lines:
        return
    header = lines[0]
    kept = [line for line in lines[1:] if line.strip() and "PK#" not in line]
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["IP地址", "端口", "数据中心", "城市", "TLS", "已发送", "已接收", "丢包率", "平均延迟", "下载速度(MB/s)"])
    for i, r in enumerate(peak_rows, 1):
        w.writerow([r["ip"], r["port"], "SIN", "SG [PK#%02d %.1fMB/s]" % (i, r["avg"]),
                    "true", 2, 2, 0, "%.2f" % r["lat"], "%.2f" % r["avg"]])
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
        print("peak_entry_pool: no qualifying AS13335 entries; keeping CSV unchanged")
        return 1
    merge_into_csv(args.csv, rows)
    print("peak_entry_pool: appended %d PK# rows: %s" % (
        len(rows), ", ".join("%s:%d %.1fMB/s" % (r["ip"], r["port"], r["avg"]) for r in rows)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
