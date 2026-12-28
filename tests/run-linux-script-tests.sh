#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PATH="$ROOT_DIR/tests/bin:$PATH"
export TARGET_PATH="tests/fixtures/nonexistent.csv"
export ENABLE_GENERIC_CANDIDATE_POOL=0  # Network-free fixtures; the helper has its own mocked tests.
export ENABLE_BESTCF_PROBE=0            # Network-free fixtures; bestcf_probe.py has mocked unit tests.
export ENABLE_DOMAIN_CANDIDATE_POOL=0   # Network-free fixtures; helper has mocked unit tests.

fail() {
  printf 'FAIL: %s\n' "$*" >&2
  exit 1
}

make_zip_fixture() {
  local source_dir="$1"
  local output_path="$2"
  python3 - "$source_dir" "$output_path" <<'PY'
import pathlib
import sys
import zipfile

source = pathlib.Path(sys.argv[1])
output = pathlib.Path(sys.argv[2])
with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
    for path in source.rglob("*"):
        if path.is_file():
            archive.write(path, path.relative_to(source))
PY
}

test_cfst_log_prefix_handles_scopes() {
  local tmp_dir zip_src zip_path stub_cfst stdout_path stderr_path
  tmp_dir="$(mktemp -d)"
  zip_src="$tmp_dir/zip-src"
  zip_path="$tmp_dir/ip.zip"
  stub_cfst="$tmp_dir/cfst"
  stdout_path="$tmp_dir/script.stdout"
  stderr_path="$tmp_dir/script.stderr"

  mkdir -p "$zip_src/443"
  printf '104.16.132.229\n' > "$zip_src/443/HK.txt"
  make_zip_fixture "$zip_src" "$zip_path"

  cat > "$stub_cfst" <<'SH'
#!/usr/bin/env bash
set -euo pipefail
out=""
while (($#)); do
  case "$1" in
    -o)
      out="$2"
      shift 2
      ;;
    *)
      shift
      ;;
  esac
done
printf 'stub stdout\n'
printf 'stub stderr\n' >&2
{
  printf 'IP 地址,已发送,已接收,丢包率,平均延迟,下载速度(MB/s),地区码\n'
  printf '104.16.132.229,1,1,0.00,100.00,1.00,HKG\r\n'
} > "$out"
SH
  chmod +x "$stub_cfst"

  FORCE=1 \
  SKIP_UPLOAD=1 \
  ENABLE_CFBESTIP=0 \
  DOWNLOAD_URL="file://$zip_path" \
  WORK_DIR="$tmp_dir/work" \
  CFST_PATH="$stub_cfst" \
  PORTS=443 \
  COUNTRIES_CSV=HK \
  FOCUS_COUNTRIES_CSV=HK \
  COUNTRY_MIN_SPEED_MB_PER_SEC='' \
  CFST_THREADS=1 \
  CFST_LATENCY_TEST_COUNT=1 \
  CFST_DOWNLOAD_TEST_COUNT=1 \
  CFST_DOWNLOAD_TEST_TIME=1 \
  MIN_SPEED_MBPS=0 \
  bash "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" >"$stdout_path" 2>"$stderr_path"

  if grep -q 'sed: .*unknown option to `s'\''\|unknown option to .s.' "$stderr_path"; then
    fail "cfst log prefix emitted a sed expression error"
  fi
  grep -q 'cfst\[443/focus-HK\]: stub stdout' "$tmp_dir/work/auto-push.log" || fail "prefixed stdout log was not captured"
  grep -q 'cfst\[443/focus-HK\] stderr: stub stderr' "$tmp_dir/work/auto-push.log" || fail "prefixed stderr log was not captured"
  grep -q 'HK \[BJ#01 1.0MB/s\]' "$tmp_dir/work/CloudflareSpeedTest.csv" || fail "generated CSV city should use one-decimal speed labels"
  ! LC_ALL=C grep -q $'\r' "$tmp_dir/work/CloudflareSpeedTest.csv" || fail "generated CSV must not retain CR bytes from CFST CSV rows"
}

test_linux_defaults_are_not_overly_strict_for_local_runs() {
  if grep -q 'MIN_SPEED_MBPS:-0\.01' "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh"; then
    fail "Linux runner default MIN_SPEED_MBPS should not require a nonzero speed floor"
  fi
  if grep -q 'DOWNLOAD_TEST_URL:-https://speed.cloudflare.com/__down?bytes=100000000' "$ROOT_DIR/scripts/linux/install-and-run-cfopt-linux.sh"; then
    fail "installer should not override the runner download-test URL by default"
  fi
}

test_previous_csv_nodes_use_shell_safe_line_endings() {
  (
    local tmp_dir fixture selected_path map_path
    tmp_dir="$(mktemp -d)"
    fixture="$tmp_dir/previous.csv"
    selected_path="$tmp_dir/selected.txt"
    map_path="$tmp_dir/map.csv"

    printf 'IP地址,端口,数据中心,城市,TLS,已发送,已接收,丢包率,平均延迟,下载速度(MB/s)\r\n' > "$fixture"
    printf '203.0.113.10,443,HKG,HK [北京测速#01 previous],true,2,2,0,20,10\r\n' >> "$fixture"

    CFOPT_SOURCE_ONLY=1 source "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh"
    WORK_DIR="$tmp_dir/work"
    PREVIOUS_CSV_PATH="$WORK_DIR/previous.csv"
    PREVIOUS_NODES_PATH="$WORK_DIR/previous-nodes.csv"
    PREVIOUS_NODE_KEYS_PATH="$WORK_DIR/previous-node-keys.txt"
    LOG_FILE="$WORK_DIR/test.log"
    mkdir -p "$WORK_DIR"
    curl() {
      local output=""
      while (($#)); do
        if [[ "$1" == "-o" ]]; then output="$2"; shift 2; else shift; fi
      done
      cp "$fixture" "$output"
    }

    fetch_previous_csv_nodes
    if LC_ALL=C grep -q $'\r' "$PREVIOUS_NODES_PATH"; then
      fail "previous-node intermediate CSV must use LF line endings"
    fi
    : > "$selected_path"
    : > "$map_path"
    [[ "$(append_previous_for_port 443 HK "$selected_path" "$map_path")" == "1" ]] \
      || fail "shell-safe previous node should be added for retesting"
    grep -qx '203.0.113.10,HK,previous' "$map_path" \
      || fail "previous node should retain its country and source"
  )
}

test_linux_country_speed_floor_defaults_and_parser() {
  (
    unset COUNTRY_MIN_SPEED_MB_PER_SEC FOCUS_COUNTRIES_CSV
    CFOPT_SOURCE_ONLY=1 source "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh"

    [[ "$FOCUS_COUNTRIES_CSV" == "SG,HK,TW,JP,KR,US,DE,GB" ]] || fail "TW and US must be default focus countries"
    [[ "$COUNTRY_MIN_SPEED_MB_PER_SEC" == "JP=10,US=2,KR=3,HK=2,DE=5,GB=3,SG=5" ]] || fail "unexpected country floors"
    [[ "$COUNTRY_MIN_SPEED_MB_PER_SEC" != *"TW="* ]] || fail "TW must not have a default country speed floor"
    [[ "$(normalize_country_min_speed_map 'jp=10, US=5' 'HK,JP,US')" == "JP=10,US=5" ]] || fail "country floor normalization failed"
    [[ -z "$(normalize_country_min_speed_map '' 'HK,JP,US')" ]] || fail "empty map must disable floors"

    local valid_case valid_input expected_value parsed_value
    for valid_case in 'JP=0|0' 'JP=10|10' 'JP=10.5|10.5' 'JP=.5|.5'; do
      IFS='|' read -r valid_input expected_value <<< "$valid_case"
      parsed_value="$(normalize_country_min_speed_map "$valid_input" 'HK,JP,US')"
      [[ "$parsed_value" == "JP=$expected_value" ]] || fail "valid country floor was not parsed correctly: $valid_input"
    done

    local invalid_value overflow_speed
    overflow_speed="$(printf '9%.0s' {1..401})"
    for invalid_value in JP JP=x JP=-1 JP=1,JP=2 ZZ=1 JP=1e3 JP=1. JP=+1 JP=NaN JP=Infinity "JP=$overflow_speed"; do
      if normalize_country_min_speed_map "$invalid_value" 'HK,JP,US'; then
        fail "invalid country floor map was accepted: $invalid_value"
      fi
    done
  )

  local chinese_readme english_readme required_text
  chinese_readme="$(sed -n '/^## 中文说明$/,/^## English$/p' "$ROOT_DIR/README.md")"
  english_readme="$(sed -n '/^## English$/,$p' "$ROOT_DIR/README.md")"

  for required_text in 'JP=10,US=2,KR=3,HK=2,DE=5,GB=3,SG=5' 'COUNTRY_MIN_SPEED_MB_PER_SEC' 'CountryMinSpeedMBPerSec' '13.1MB/s'; do
    grep -Fq "$required_text" <<<"$chinese_readme" || fail "Chinese README missing country-floor documentation: $required_text"
    grep -Fq "$required_text" <<<"$english_readme" || fail "English README missing country-floor documentation: $required_text"
  done
  grep -Fq 'TW 默认不设国家下载速度下限' <<<"$chinese_readme" || fail "Chinese README must document no default TW floor"
  grep -Fq 'TW has no country speed floor' <<<"$english_readme" || fail "English README must document no default TW floor"

  grep -Fq '大于等于' <<<"$chinese_readme" || fail "Chinese README must state that equality passes the country speed floor"
  grep -Fq '低延迟节点补位' <<<"$chinese_readme" || fail "Chinese README must document the country minimum fallback"
  grep -Fq 'greater than or equal' <<<"$english_readme" || fail "English README must state that equality passes the country speed floor"
  grep -Fq 'lowest-latency candidates' <<<"$english_readme" || fail "English README must document the country minimum fallback"
}

test_linux_country_speed_floors_filter_raw_mb_per_second_before_rolling_retention() {
  local tmp_dir zip_src zip_path stub_cfst stub_curl stdout_path stderr_path
  tmp_dir="$(mktemp -d)"
  zip_src="$tmp_dir/zip-src"
  zip_path="$tmp_dir/ip.zip"
  stub_cfst="$tmp_dir/cfst"
  stub_curl="$tmp_dir/curl"
  stdout_path="$tmp_dir/script.stdout"
  stderr_path="$tmp_dir/script.stderr"

  mkdir -p "$zip_src/443"
  printf '%s\n' '203.0.113.9' '203.0.113.10' '203.0.113.11' > "$zip_src/443/JP.txt"
  printf '%s\n' '203.0.113.12' > "$zip_src/443/HK.txt"
  printf '%s\n' '203.0.113.20' > "$zip_src/443/DE.txt"
  make_zip_fixture "$zip_src" "$zip_path"

  printf '%s\n' \
    '#!/usr/bin/env bash' \
    'set -euo pipefail' \
    'input=""' \
    'out=""' \
    'while (($#)); do' \
    '  case "$1" in' \
    '    -f) input="$2"; shift 2 ;;' \
    '    -o) out="$2"; shift 2 ;;' \
    '    *) shift ;;' \
    '  esac' \
    'done' \
    '{' \
    '  printf "IP,Sent,Received,Loss,Latency,Speed,DC\\n"' \
    '  while IFS= read -r ip; do' \
    '    case "$ip" in' \
    '      203.0.113.9) printf "%s,1,1,0.00,100.00,9.99,NRT\\n" "$ip" ;;' \
    '      203.0.113.10) printf "%s,1,1,0.00,100.00,10.00,NRT\\n" "$ip" ;;' \
    '      203.0.113.11) printf "%s,1,1,0.00,100.00,11.00,NRT\\n" "$ip" ;;' \
    '      203.0.113.12) printf "%s,1,1,0.00,100.00,1.99,HKG\\n" "$ip" ;;' \
    '      203.0.113.20) printf "%s,1,1,0.00,100.00,0.10,FRA\\n" "$ip" ;;' \
    '    esac' \
    '  done < "$input"' \
    '} > "$out"' > "$stub_cfst"
  chmod +x "$stub_cfst"

  printf '%s\n' \
    '#!/usr/bin/env bash' \
    'set -euo pipefail' \
    'url="${!#}"' \
    'out=""' \
    'while (($#)); do' \
    '  if [[ "$1" == "-o" ]]; then out="$2"; shift 2; else shift; fi' \
    'done' \
    'if [[ "$url" == file://* ]]; then' \
    '  cp "${url#file://}" "$out"' \
    'else' \
    '  printf "IP,Port,DataCenter,City\\n203.0.113.9,443,,JP [BJ#01 previous]\\n" > "$out"' \
    'fi' > "$stub_curl"
  chmod +x "$stub_curl"

  PATH="$tmp_dir:$PATH" \
  FORCE=1 \
  SKIP_UPLOAD=1 \
  ENABLE_CFBESTIP=0 \
  ENABLE_VPS789_CT=0 \
  DOWNLOAD_URL="file://$zip_path" \
  WORK_DIR="$tmp_dir/work" \
  CFST_PATH="$stub_cfst" \
  PORTS=443 \
  COUNTRIES_CSV=JP,HK,DE \
  FOCUS_COUNTRIES_CSV=JP,HK \
  COUNTRY_MIN_SPEED_MB_PER_SEC='JP=10,HK=2' \
  MIN_NODES_PER_COUNTRY=0 \
  TCP_PRECHECK_ENABLED=0 \
  IPZIP_SAMPLE_ENABLED=0 \
  MIN_SPEED_MBPS=0 \
  bash "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" >"$stdout_path" 2>"$stderr_path"

  grep -q '^203\.0\.113\.10,' "$tmp_dir/work/CloudflareSpeedTest.csv" || fail "JP boundary row must survive"
  grep -q '^203\.0\.113\.11,' "$tmp_dir/work/CloudflareSpeedTest.csv" || fail "JP above-floor row must survive"
  ! grep -q '^203\.0\.113\.9,' "$tmp_dir/work/CloudflareSpeedTest.csv" || fail "JP below-floor row survived"
  ! grep -q '^203\.0\.113\.12,' "$tmp_dir/work/CloudflareSpeedTest.csv" || fail "below-floor HK row survived"
  grep -q '^203\.0\.113\.20,' "$tmp_dir/work/CloudflareSpeedTest.csv" || fail "DE should retain global behavior"
  grep -q 'Country speed floor JP >= 10 MB/s: evaluated=3 fallback=0 below=1 passed=2.' "$tmp_dir/work/auto-push.log" || fail "missing JP floor stats"
  grep -q 'Country speed floor HK >= 2 MB/s: evaluated=1 fallback=0 below=1 passed=0.' "$tmp_dir/work/auto-push.log" || fail "missing HK floor stats"
  awk -F',' 'NR > 1 && $4 !~ /^[A-Z][A-Z] \[[^]]+#[0-9][0-9] [0-9]+\.[0-9]MB\/s\]$/ { exit 1 }' "$tmp_dir/work/CloudflareSpeedTest.csv" \
    || fail "final city labels must contain one-decimal measured speed"
  ! grep -Eq 'previous|ip\.zip|unknown|cf-bestip|ip164746|gslege|hot-mine|vps789' "$tmp_dir/work/CloudflareSpeedTest.csv" \
    || fail "final city labels leaked candidate source"
}

test_linux_full_retest_and_rolling_merge_do_not_revive_stale_nodes() {
  local tmp_dir previous current output
  tmp_dir="$(mktemp -d)"
  previous="$tmp_dir/previous.csv"
  current="$tmp_dir/current.csv"
  output="$tmp_dir/output.csv"
  printf '%s\n' \
    'IP,Port,DataCenter,City,TLS,Sent,Received,LossRate,AverageLatency,DownloadSpeedMBps' \
    '203.0.113.200,443,HKG,HK [BJ#01 50.0MB/s],true,2,2,0,50,50' > "$previous"
  printf '%s\n' \
    'IP,Port,DataCenter,City,TLS,Sent,Received,LossRate,AverageLatency,DownloadSpeedMBps' \
    '203.0.113.10,443,NRT,JP [BJ#01 10.0MB/s],true,2,2,0,80,10' > "$current"

  python3 "$ROOT_DIR/scripts/adaptive_pool.py" rolling --previous "$previous" --current "$current" --output "$output" --location BJ
  ! grep -q '^203\.0\.113\.200,' "$output" || fail "rolling merge revived a stale historical node"

  grep -q 'prepare_previous_work_item "$port_value"' "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" \
    || fail "Linux main flow must schedule the dedicated full historical-node retest"
  ! grep -q '"$ADAPTIVE_POOL_SCRIPT" rolling' "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" \
    || fail "Linux main flow must not parse the already-filtered publication through a second rolling pass"
  grep -q 'Rolling publication selection kept \$current_count currently qualified nodes' "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" \
    || fail "Linux main flow must report the retained rows from the authoritative filter output"
}

test_linux_country_minimum_fills_by_latency_without_speed() {
  local tmp_dir index
  tmp_dir="$(mktemp -d)"
  mkdir -p "$tmp_dir/work"
  (
    export CFOPT_SOURCE_ONLY=1 WORK_DIR="$tmp_dir/work" MAX_PER_CITY=20 MIN_NODES_PER_COUNTRY=10
    export COUNTRY_MIN_SPEED_MB_PER_SEC='JP=10' MIN_SPEED_MBPS=0.03 TEST_LOCATION_NAME=TST
    source "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh"
    printf '__none__\n' > "$PREVIOUS_NODE_KEYS_PATH"
    : > "$COMBINED_CANDIDATES_PATH"
    for index in $(seq 1 12); do
      if [[ "$index" == 12 ]]; then speed=12.00; else speed=0.00; fi
      printf '443,JP,ip.zip,203.0.113.%s,2,2,0,%s,%s,NRT\n' "$index" "$index" "$speed" >> "$COMBINED_CANDIDATES_PATH"
    done
    filter_csv
  )
  [[ "$(($(wc -l < "$tmp_dir/work/CloudflareSpeedTest.csv") - 1))" == 10 ]] || fail "Linux country minimum did not retain 10 JP nodes"
  grep -q '^203\.0\.113\.12,' "$tmp_dir/work/CloudflareSpeedTest.csv" || fail "Linux country minimum dropped the speed-qualified JP node"
  for index in $(seq 1 9); do
    grep -q "^203\.0\.113\.$index," "$tmp_dir/work/CloudflareSpeedTest.csv" || fail "Linux latency fallback omitted JP node $index"
  done
  rm -rf "$tmp_dir"
}

test_linux_country_speed_floor_protects_only_available_row() {
  local tmp_dir
  tmp_dir="$(mktemp -d)"

  (
    CFOPT_SOURCE_ONLY=1
    WORK_DIR="$tmp_dir/work"
    COUNTRIES_CSV=JP,US,KR,HK
    COUNTRY_MIN_SPEED_MB_PER_SEC='JP=10,US=5,KR=3,HK=2'
    MIN_NODES_PER_COUNTRY=0
    source "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh"

    mkdir -p "$WORK_DIR"
    printf '443,JP,ip.zip,203.0.113.9,1,1,0.00,100.00,9.99,NRT\n' > "$COMBINED_CANDIDATES_PATH"
    if filter_csv; then
      fail "filter_csv accepted a CSV containing only a below-floor JP row"
    fi

    local expected_summary
    for expected_summary in \
      'Country speed floor JP >= 10 MB/s: evaluated=1 fallback=0 below=1 passed=0.' \
      'Country speed floor US >= 5 MB/s: evaluated=0 fallback=0 below=0 passed=0.' \
      'Country speed floor KR >= 3 MB/s: evaluated=0 fallback=0 below=0 passed=0.' \
      'Country speed floor HK >= 2 MB/s: evaluated=0 fallback=0 below=0 passed=0.'; do
      grep -Fq "$expected_summary" "$LOG_FILE" || fail "missing floor summary: $expected_summary"
    done
  )
}

test_linux_filter_rejects_invalid_candidate_speeds_at_zero_floors() {
  local tmp_dir
  tmp_dir="$(mktemp -d)"

  (
    CFOPT_SOURCE_ONLY=1
    WORK_DIR="$tmp_dir/work"
    COUNTRIES_CSV=JP,HK,DE
    COUNTRY_MIN_SPEED_MB_PER_SEC='JP=0.001,HK=0'
    MIN_SPEED_MBPS=0
    MIN_NODES_PER_COUNTRY=0
    source "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh"

    mkdir -p "$WORK_DIR"
    printf '%s\n' \
      '443,JP,ip.zip,203.0.113.40,1,1,0.00,100.00,0.001,NRT' \
      '443,HK,ip.zip,203.0.113.41,1,1,0.00,100.00,malformed,HKG' \
      '443,HK,ip.zip,203.0.113.42,1,1,0.00,100.00,,HKG' \
      '443,DE,ip.zip,203.0.113.43,1,1,0.00,100.00,NaN,FRA' \
      '443,DE,ip.zip,203.0.113.44,1,1,0.00,100.00,Infinity,FRA' \
      > "$COMBINED_CANDIDATES_PATH"

    filter_csv

    grep -q '^203\.0\.113\.40,' "$CSV_PATH" || fail "finite 0.001 MB/s candidate at its country floor was removed"
    local invalid_ip
    for invalid_ip in 203.0.113.41 203.0.113.42 203.0.113.43 203.0.113.44; do
      ! grep -q "^${invalid_ip//./\\.}," "$CSV_PATH" || fail "invalid candidate speed reached the final CSV: $invalid_ip"
    done
    grep -Fq 'Country speed floor JP >= 0.001 MB/s: evaluated=1 fallback=0 below=0 passed=1.' "$LOG_FILE" \
      || fail "country speed floor log lost three-decimal precision"
  )
}

test_linux_runner_samples_large_country_files() {
  local tmp_dir zip_src zip_path stdout_path stderr_path
  tmp_dir="$(mktemp -d)"
  zip_src="$tmp_dir/zip-src"
  zip_path="$tmp_dir/ip.zip"
  stdout_path="$tmp_dir/script.stdout"
  stderr_path="$tmp_dir/script.stderr"

  mkdir -p "$zip_src/443"
  for i in $(seq 1 100); do
    printf '198.18.0.%s\n' "$i"
  done > "$zip_src/443/DE.txt"
  make_zip_fixture "$zip_src" "$zip_path"

  FORCE=1 \
  DRY_RUN=1 \
  ENABLE_CFBESTIP=0 \
  DOWNLOAD_URL="file://$zip_path" \
  WORK_DIR="$tmp_dir/work" \
  CFST_PATH="$tmp_dir/missing-cfst-ok-for-dry-run" \
  PORTS=443 \
  COUNTRIES_CSV=DE \
  FOCUS_COUNTRIES_CSV=DE \
  COUNTRY_MIN_SPEED_MB_PER_SEC='' \
  IPZIP_SAMPLE_PERCENT=10 \
  IPZIP_COUNTRY_MIN_CANDIDATES=5 \
  IPZIP_COUNTRY_MAX_CANDIDATES=12 \
  bash "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" >"$stdout_path" 2>"$stderr_path"

  local selected_count
  selected_count="$(wc -l < "$tmp_dir/work/selected-ip-443-focus-DE.txt" | tr -d ' ')"
  [[ "$selected_count" == "10" ]] || fail "expected DE focus sampling to keep 10 of 100 candidates, got $selected_count"
}

test_linux_runner_applies_country_sample_multipliers() {
  local tmp_dir zip_src zip_path stdout_path stderr_path
  tmp_dir="$(mktemp -d)"
  zip_src="$tmp_dir/zip-src"
  zip_path="$tmp_dir/ip.zip"
  stdout_path="$tmp_dir/script.stdout"
  stderr_path="$tmp_dir/script.stderr"

  mkdir -p "$zip_src/443"
  for i in $(seq 1 100); do
    printf '198.18.10.%s\n' "$i"
  done > "$zip_src/443/KR.txt"
  for i in $(seq 1 100); do
    printf '198.18.20.%s\n' "$i"
  done > "$zip_src/443/US.txt"
  make_zip_fixture "$zip_src" "$zip_path"

  FORCE=1 \
  DRY_RUN=1 \
  ENABLE_CFBESTIP=0 \
  DOWNLOAD_URL="file://$zip_path" \
  WORK_DIR="$tmp_dir/work" \
  CFST_PATH="$tmp_dir/missing-cfst-ok-for-dry-run" \
  PORTS=443 \
  COUNTRIES_CSV=KR,US \
  FOCUS_COUNTRIES_CSV=KR,US \
  COUNTRY_MIN_SPEED_MB_PER_SEC='' \
  IPZIP_SAMPLE_PERCENT=20 \
  IPZIP_COUNTRY_MIN_CANDIDATES=0 \
  IPZIP_COUNTRY_MAX_CANDIDATES=100 \
  IPZIP_COUNTRY_SAMPLE_MULTIPLIERS="KR=2,US=0.5" \
  bash "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" >"$stdout_path" 2>"$stderr_path"

  local kr_count us_count
  kr_count="$(wc -l < "$tmp_dir/work/selected-ip-443-focus-KR.txt" | tr -d ' ')"
  us_count="$(wc -l < "$tmp_dir/work/selected-ip-443-focus-US.txt" | tr -d ' ')"
  [[ "$kr_count" == "40" ]] || fail "expected KR multiplier to keep 40 candidates, got $kr_count"
  [[ "$us_count" == "10" ]] || fail "expected US multiplier to keep 10 candidates, got $us_count"
}

test_linux_runner_excludes_focus_countries_from_all_scope() {
  local tmp_dir zip_src zip_path stdout_path stderr_path
  tmp_dir="$(mktemp -d)"
  zip_src="$tmp_dir/zip-src"
  zip_path="$tmp_dir/ip.zip"
  stdout_path="$tmp_dir/script.stdout"
  stderr_path="$tmp_dir/script.stderr"

  mkdir -p "$zip_src/443"
  printf '198.18.1.1\n' > "$zip_src/443/HK.txt"
  printf '198.18.2.1\n' > "$zip_src/443/DE.txt"
  make_zip_fixture "$zip_src" "$zip_path"

  FORCE=1 \
  DRY_RUN=1 \
  ENABLE_CFBESTIP=0 \
  DOWNLOAD_URL="file://$zip_path" \
  WORK_DIR="$tmp_dir/work" \
  CFST_PATH="$tmp_dir/missing-cfst-ok-for-dry-run" \
  PORTS=443 \
  COUNTRIES_CSV=HK,DE \
  FOCUS_COUNTRIES_CSV=DE \
  COUNTRY_MIN_SPEED_MB_PER_SEC='' \
  bash "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" >"$stdout_path" 2>"$stderr_path"

  grep -q '^198\.18\.1\.1$' "$tmp_dir/work/selected-ip-443-all.txt" || fail "all scope should keep non-focus HK"
  if grep -q '^198\.18\.2\.1$' "$tmp_dir/work/selected-ip-443-all.txt"; then
    fail "all scope should exclude focus country DE"
  fi
  grep -Eq 'Would run: .*selected-ip-443-all\.txt.* -t 2 .* -dn 15 -dt 4( |$)' "$tmp_dir/work/auto-push.log" \
    || fail "all scope should use the fast CFST profile"
  grep -Eq 'Would run: .*selected-ip-443-focus-DE\.txt.* -t 2 .* -dn 15 -dt 4( |$)' "$tmp_dir/work/auto-push.log" \
    || fail "focus scope should use the fast CFST profile"
}

test_linux_runner_waits_multiple_fast_cfst_jobs() {
  local tmp_dir zip_src zip_path stub_cfst stdout_path stderr_path
  tmp_dir="$(mktemp -d)"
  zip_src="$tmp_dir/zip-src"
  zip_path="$tmp_dir/ip.zip"
  stub_cfst="$tmp_dir/cfst"
  stdout_path="$tmp_dir/script.stdout"
  stderr_path="$tmp_dir/script.stderr"

  mkdir -p "$zip_src/443"
  printf '198.18.1.1\n' > "$zip_src/443/HK.txt"
  printf '198.18.2.1\n' > "$zip_src/443/DE.txt"
  printf '198.18.3.1\n' > "$zip_src/443/GB.txt"
  make_zip_fixture "$zip_src" "$zip_path"

  cat > "$stub_cfst" <<'SH'
#!/usr/bin/env bash
set -euo pipefail
input=""
out=""
while (($#)); do
  case "$1" in
    -f)
      input="$2"
      shift 2
      ;;
    -o)
      out="$2"
      shift 2
      ;;
    *)
      shift
      ;;
  esac
done
ip="$(head -n 1 "$input")"
{
  printf 'IP 地址,已发送,已接收,丢包率,平均延迟,下载速度(MB/s),地区码\n'
  printf '%s,1,1,0.00,100.00,1.00,HKG\n' "$ip"
} > "$out"
SH
  chmod +x "$stub_cfst"

  FORCE=1 \
  SKIP_UPLOAD=1 \
  ENABLE_CFBESTIP=0 \
  DOWNLOAD_URL="file://$zip_path" \
  WORK_DIR="$tmp_dir/work" \
  CFST_PATH="$stub_cfst" \
  PORTS=443 \
  COUNTRIES_CSV=HK,DE,GB \
  FOCUS_COUNTRIES_CSV=DE,GB \
  COUNTRY_MIN_SPEED_MB_PER_SEC='' \
  MAX_PARALLEL_CFST=1 \
  CFST_THREADS=1 \
  CFST_LATENCY_TEST_COUNT=1 \
  CFST_DOWNLOAD_TEST_COUNT=1 \
  CFST_DOWNLOAD_TEST_TIME=1 \
  FOCUS_CFST_DOWNLOAD_TEST_COUNT=1 \
  FOCUS_CFST_DOWNLOAD_TEST_TIME=1 \
  MIN_SPEED_MBPS=0 \
  bash "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" >"$stdout_path" 2>"$stderr_path"

  if grep -q 'pid .* is not a child of this shell' "$stderr_path" "$tmp_dir/work/auto-push.log"; then
    fail "runner should not wait for already-reaped cfst pids"
  fi
  grep -q 'SkipUpload enabled. CSV generated but GitHub upload and success-state update were skipped.' "$tmp_dir/work/auto-push.log" \
    || fail "runner should complete after multiple fast cfst jobs"
}

test_runner_defaults_include_europe_focus_countries() {
  grep -q 'COUNTRIES_CSV="${COUNTRIES_CSV:-HK,TW,JP,KR,SG,PH,VN,MY,KZ,MN,IE,US,DE,GB,NL,IT}"' "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" \
    || fail "Linux runner default Countries should include TW"
  grep -q 'FOCUS_COUNTRIES_CSV="${FOCUS_COUNTRIES_CSV:-SG,HK,TW,JP,KR,US,DE,GB}"' "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" \
    || fail "Linux runner default FocusCountries should include TW"
  grep -q '\[string\[\]\]\$Countries = @("HK", "TW", "JP", "KR", "SG", "PH", "VN", "MY", "KZ", "MN", "IE", "US", "DE", "GB", "NL", "IT")' "$ROOT_DIR/scripts/windows/Invoke-CFOptAutoPush.ps1" \
    || fail "Windows runner default Countries should include TW"
  grep -q '\[string\]\$FocusCountries = "SG,HK,TW,JP,KR,US,DE,GB"' "$ROOT_DIR/scripts/windows/Invoke-CFOptAutoPush.ps1" \
    || fail "Windows runner default FocusCountries should include TW"
  grep -q 'IPZIP_COUNTRY_SAMPLE_MULTIPLIERS="${IPZIP_COUNTRY_SAMPLE_MULTIPLIERS:-KR=2,US=0.5}"' "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" \
    || fail "Linux runner should default to KR and US country sampling multipliers"
  grep -q '\[string\]\$IpZipCountrySampleMultipliers = "KR=2,US=0.5"' "$ROOT_DIR/scripts/windows/Invoke-CFOptAutoPush.ps1" \
    || fail "Windows runner should default to KR and US country sampling multipliers"
  grep -q 'PROXYIP_BEST_COUNTRIES="${PROXYIP_BEST_COUNTRIES:-IE,AT,AU,KR,HK,TW,SG,JP,US,DE,GB}"' "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" \
    || fail "Linux runner must maintain TW ProxyIP best-list candidates"
  grep -q '\[string\]\$ProxyipBestCountries = "IE,AT,AU,KR,HK,TW,SG,JP,US,DE,GB"' "$ROOT_DIR/scripts/windows/Invoke-CFOptAutoPush.ps1" \
    || fail "Windows runner must maintain TW ProxyIP best-list candidates"
  grep -q 'DEFAULT_COUNTRIES = ("IE", "AT", "AU", "KR", "HK", "TW", "SG", "JP", "DE", "GB")' "$ROOT_DIR/scripts/generate_proxyip_best.py" \
    || fail "ProxyIP generator must default to TW candidates"
  for config in CFOpt_Subconverter.ini CFOpt_Subconverter_lite.ini CFOpt_Subconverter_lite_cmliussss.ini; do
    grep -q 'TW Pool' "$ROOT_DIR/$config" || fail "$config must expose a TW Pool"
    grep -q 'TW Proxy' "$ROOT_DIR/$config" || fail "$config must expose a TW Proxy group"
  done
}

test_runners_use_expected_schedules() {
  grep -q 'INTERVAL_HOURS="${INTERVAL_HOURS:-4}"' "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" \
    || fail "Linux runner should default to a 4-hour interval"
  grep -q 'DAILY_AT="${DAILY_AT:-03:32}"' "$ROOT_DIR/scripts/linux/install-and-run-cfopt-linux.sh" \
    || fail "Linux installer should default to a 03:32 daily trigger"
  grep -q 'INTERVAL_HOURS="${INTERVAL_HOURS:-24}"' "$ROOT_DIR/scripts/linux/install-and-run-cfopt-linux.sh" \
    || fail "Linux installer autorun should use a 24-hour success interval"
  grep -q 'cron_line="$minute $hour \* \* \*' "$ROOT_DIR/scripts/linux/install-and-run-cfopt-linux.sh" \
    || fail "Linux cron should use the configured fixed daily time"
  grep -q 'Environment=DAILY_SCHEDULE=1' "$ROOT_DIR/scripts/linux/install-and-run-cfopt-linux.sh" \
    || fail "Linux systemd daily task should use calendar-day gating"
  grep -q 'INTERVAL_HOURS=24 DAILY_SCHEDULE=1' "$ROOT_DIR/scripts/linux/install-and-run-cfopt-linux.sh" \
    || fail "Linux cron daily task should use calendar-day gating"
  grep -q '\[int\]\$IntervalHours = 4' "$ROOT_DIR/scripts/windows/Invoke-CFOptAutoPush.ps1" \
    || fail "Windows runner should default to a 4-hour interval"
  grep -q '\[string\]\$DailyAt = "03:30"' "$ROOT_DIR/scripts/windows/Install-CFOptAutoPushTask.ps1" \
    || fail "Windows scheduled task should default to a 03:30 daily trigger"
  ! grep -q 'Repetition\.Interval' "$ROOT_DIR/scripts/windows/Install-CFOptAutoPushTask.ps1" \
    || fail "Windows task installer must not use unsupported trigger repetition properties"
}

test_self_hosted_workflow_publishes_renamed_csvs() {
  local workflow="$ROOT_DIR/.github/workflows/update-csv.yml"
  [[ -f "$workflow" ]] || fail "missing self-hosted CSV workflow"
  grep -q 'runs-on: \[self-hosted, windows, x64, cfopt, chengdu\]' "$workflow" \
    || fail "workflow must target the Windows self-hosted runner"
  grep -q 'runs-on: \[self-hosted, linux, x64, cfopt, beijing\]' "$workflow" \
    || fail "workflow must target the Linux self-hosted runner"
  grep -q 'TARGET_PATH: CMCC_BJ.csv' "$workflow" \
    || fail "Linux runner must publish CMCC_BJ.csv"
  grep -q '\-AutoDetectNetworkIsp' "$workflow" \
    || fail "Windows runner must select CTC_CD.csv or CMCC_CD.csv from the detected carrier"
  grep -q '\-NetworkIspFallback ChinaTelecom' "$workflow" \
    || fail "Chengdu runner must fall back to Telecom when all ISP probes are unavailable"
  grep -Fq -- '-ExpectedDirectGateway $directGateway' "$workflow" && grep -Fq 'CFOPT_DIRECT_GATEWAY' "$workflow" && grep -Fq "192.168.0.1" "$workflow" \
    || fail "Chengdu runner must verify the configured direct gateway with its LAN default"
  grep -q '\-RejectFakeIpDns' "$workflow" \
    || fail "Chengdu runner must reject OpenClash Fake-IP DNS"
  grep -q -- '-DisableProxyipBest' "$workflow" \
    || fail "Windows CSV runner must avoid competing with the dedicated ProxyIP publisher"
  grep -q 'name: Use preinstalled Python' "$workflow" \
    || fail "Chengdu workflow must expose its preinstalled Python to ranking and BestCF probes"
  grep -q 'uses: actions/checkout@v5' "$workflow" \
    || fail "self-hosted workflow must use the Node 24 checkout action"
  [[ "$(grep -c 'fetch-depth: 1' "$workflow")" -eq 2 ]] \
    || fail "Both self-hosted jobs must use a one-commit shallow checkout"
  [[ "$(grep -c 'GIT_CONFIG_VALUE_0: HTTP/1.1' "$workflow")" -eq 2 ]] \
    || fail "Both self-hosted jobs must force the more reliable HTTP/1.1 Git transport"
  grep -q 'GH_TOKEN:.*github.token' "$workflow" \
    || fail "Windows CFST release lookup must use the scoped Actions token"
  grep -q -- '--retry-all-errors' "$workflow" \
    || fail "Windows CFST asset download must retry transient failures"
  grep -q 'GITHUB_TOKEN_CFOPT:.*github.token' "$workflow" \
    || fail "workflow must publish with the scoped Actions token"
  grep -q 'permissions:' "$workflow" && grep -q 'contents: write' "$workflow" \
    || fail "workflow must grant contents write permission"
  local sc_workflow="$ROOT_DIR/.github/workflows/update-sc-csv.yml"
  grep -q 'runs-on: \[self-hosted, windows, x64, cfopt, sichuan, cmcc\]' "$sc_workflow" \
    || fail "Sichuan runner must be isolated by regional labels"
  grep -q "TargetPath 'CMCC_SC.csv'" "$sc_workflow" \
    || fail "Sichuan runner must publish CMCC_SC.csv"
  grep -q 'GITHUB_TOKEN_CFOPT:.*github.token' "$sc_workflow" \
    || fail "Sichuan workflow must pass its scoped token to the runner process"
  grep -q 'uses: actions/setup-python@v5' "$sc_workflow" \
    || fail "Sichuan workflow must install Python for ranking and BestCF probes"
  grep -q 'uses: actions/checkout@v5' "$sc_workflow" \
    || fail "Sichuan workflow must use the Node 24 checkout action"
  grep -q 'fetch-depth: 1' "$sc_workflow" \
    || fail "Sichuan runner must use a one-commit shallow checkout"
  grep -q 'GIT_CONFIG_VALUE_0: HTTP/1.1' "$sc_workflow" \
    || fail "Sichuan runner must force the more reliable HTTP/1.1 Git transport"
  grep -q 'GH_TOKEN:.*github.token' "$sc_workflow" \
    || fail "Sichuan CFST release lookup must use the scoped Actions token"
  grep -q -- '--retry-all-errors' "$sc_workflow" \
    || fail "Sichuan CFST asset download must retry transient failures"
  grep -q "isp.Isp -ne 'ChinaMobile'" "$sc_workflow" \
    || fail "Sichuan runner must reject non-CMCC networks"
  grep -q -- '-DisableProxyipBest' "$sc_workflow" \
    || fail "Sichuan runner must not race Chengdu when publishing proxyip-best"
  [[ "$(grep -Fc 'shell: powershell -NoProfile -ExecutionPolicy Bypass -Command' "$sc_workflow")" -eq 3 ]] \
    || fail "All Sichuan PowerShell script steps must bypass the runner's restrictive local execution policy"
}

test_focus_scopes_use_fast_download_profile() {
  grep -q 'FOCUS_CFST_DOWNLOAD_TEST_COUNT="${FOCUS_CFST_DOWNLOAD_TEST_COUNT:-15}"' "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" \
    || fail "Linux focus scopes should default to 15 download candidates"
  grep -q 'FOCUS_CFST_DOWNLOAD_TEST_TIME="${FOCUS_CFST_DOWNLOAD_TEST_TIME:-4}"' "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" \
    || fail "Linux focus scopes should default to a 4-second download test"
  grep -q '\[int\]\$FocusCfstDownloadTestCount = 15' "$ROOT_DIR/scripts/windows/Invoke-CFOptAutoPush.ps1" \
    || fail "Windows focus scopes should default to 15 download candidates"
  grep -q '\[int\]\$FocusCfstDownloadTestTime = 4' "$ROOT_DIR/scripts/windows/Invoke-CFOptAutoPush.ps1" \
    || fail "Windows focus scopes should default to a 4-second download test"
  grep -q 'ENABLE_BESTCF_PROBE="${ENABLE_BESTCF_PROBE:-1}"' "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" \
    || fail "Linux runner should enable the same-origin BestCF probe by default"
  grep -q '\[bool\]\$EnableBestCfProbe = \$true' "$ROOT_DIR/scripts/windows/Invoke-CFOptAutoPush.ps1" \
    || fail "Windows runner should enable the same-origin BestCF probe by default"
  grep -Fq 'PROBE_ENDPOINT_PROVIDER="${PROBE_ENDPOINT_PROVIDER:-auto}"' "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" && grep -q 'cloudflare-speed' "$ROOT_DIR/config/probe-endpoints.json" \
    || fail "Linux runner should select a healthy paired identity/download endpoint from the registry"
}

test_candidate_pool_defaults_are_expanded_before_precheck() {
  grep -q 'IPZIP_SAMPLE_PERCENT="${IPZIP_SAMPLE_PERCENT:-40}"' "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" \
    || fail "Linux runner should sample 40 percent of each ip.zip country pool"
  grep -q 'IPZIP_COUNTRY_MIN_CANDIDATES="${IPZIP_COUNTRY_MIN_CANDIDATES:-40}"' "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" \
    || fail "Linux runner should keep at least 40 ip.zip candidates when available"
  grep -q 'IPZIP_COUNTRY_MAX_CANDIDATES="${IPZIP_COUNTRY_MAX_CANDIDATES:-320}"' "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" \
    || fail "Linux runner should cap each ip.zip country pool at 320"
  grep -q 'CFBESTIP_PER_COUNTRY_LIMIT="${CFBESTIP_PER_COUNTRY_LIMIT:-400}"' "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" \
    || fail "Linux runner should collect up to 400 cf-bestip candidates per country"
  grep -q 'VPS789_CT_LIMIT="${VPS789_CT_LIMIT:-100}"' "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" \
    || fail "Linux runner should collect up to 100 VPS789 CT candidates"
  grep -q 'TCP_PRECHECK_MAX_CANDIDATES="${TCP_PRECHECK_MAX_CANDIDATES:-30}"' "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" \
    || fail "Linux runner should retain 30 new candidates per country and source"
}

test_missing_cfbestip_country_is_optional() {
  grep -Fq 'CFBESTIP_BASE_URL="${CFBESTIP_BASE_URL:-}"' "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" \
    || fail "cf-bestip must require an explicit URL"
  grep -q 'curl .*|| curl_status=\$?' "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" \
    || fail "cf-bestip fetch must capture curl failures instead of exiting under set -e"
  grep -q 'Optional cf-bestip source unavailable' "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" \
    || fail "cf-bestip missing-country path must be explicitly optional"
  grep -q 'ip_all.txt' "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" \
    || fail "cf-bestip missing-country path must fall back to the combined list"
  grep -q 'filter_country' "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" \
    || fail "cf-bestip combined-list fallback must filter the requested country"
  grep -q 'cfbestip-all.txt' "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh" \
    || fail "cf-bestip combined-list fallback must cache ip_all.txt instead of downloading it for every country"
}

test_ip164746_source_defaults_and_parser() {
  local tmp_dir selected_path map_path added
  tmp_dir="$(mktemp -d)"
  selected_path="$tmp_dir/selected.txt"
  map_path="$tmp_dir/map.csv"
  : > "$selected_path"
  : > "$map_path"

  CFOPT_SOURCE_ONLY=1 source "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh"
  [[ "$ENABLE_IP164746" == "1" ]] || fail "ip.164746.xyz source should be enabled by default"
  [[ "$IP164746_URL" == "https://ip.164746.xyz/ipTop10.html" ]] || fail "unexpected ip.164746.xyz URL"
  [[ "$IP164746_LIMIT" == "10" && "$IP164746_COUNTRY" == "JP" ]] || fail "unexpected ip.164746.xyz pool defaults"

  IP164746_PATH="$tmp_dir/ip164746.txt"
  printf '%s\n' '162.159.45.218' '172.64.52.209' > "$IP164746_PATH"
  added="$(append_ip164746_for_port 443 'JP' "$selected_path" "$map_path")"
  [[ "$added" == "2" ]] || fail "expected two ip.164746.xyz candidates on JP/443"
  grep -qx '162.159.45.218,JP,ip164746' "$map_path" || fail "missing ip164746 source label"
  [[ "$(append_ip164746_for_port 2053 'JP' "$selected_path" "$map_path")" == "0" ]] || fail "ip164746 must be limited to port 443"
  [[ "$(append_ip164746_for_port 443 'DE' "$selected_path" "$map_path")" == "0" ]] || fail "ip164746 must be limited to its configured country pool"
}

test_linux_tcp_precheck_caps_new_candidates_and_keeps_previous() {
  local tmp_dir selected_path map_path port_path server_pid port new_count total_count
  tmp_dir="$(mktemp -d)"
  selected_path="$tmp_dir/selected.txt"
  map_path="$tmp_dir/map.csv"
  port_path="$tmp_dir/port.txt"

  python3 - "$port_path" <<'PY' &
import socket
import sys

server = socket.socket()
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(("0.0.0.0", 0))
server.listen(256)
with open(sys.argv[1], "w", encoding="ascii") as output:
    output.write(str(server.getsockname()[1]))
while True:
    connection, _ = server.accept()
    connection.close()
PY
  server_pid=$!
  for _ in $(seq 1 100); do
    [[ -s "$port_path" ]] && break
    sleep 0.01
  done
  [[ -s "$port_path" ]] || fail "TCP fixture server did not start"
  port="$(cat "$port_path")"

  for index in $(seq 1 121); do
    printf '127.0.0.%s\n' "$index" >> "$selected_path"
    printf '127.0.0.%s,DE,ip.zip\n' "$index" >> "$map_path"
  done
  printf '192.0.2.1\n' >> "$selected_path"
  printf '192.0.2.1,DE,ip.zip\n' >> "$map_path"
  printf '192.0.2.1,DE,previous\n' >> "$map_path"

  CFOPT_SOURCE_ONLY=1 source "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh"
  [[ "$(positive_tcp_precheck_value 0 1)" == "1" ]] || fail "TCP precheck zero values should use a positive fallback"
  [[ "$(positive_tcp_precheck_value 32 1)" == "32" ]] || fail "TCP precheck positive values should be preserved"
  WORK_DIR="$tmp_dir/work"
  LOG_FILE="$tmp_dir/precheck.log"
  TCP_PRECHECK_ENABLED=1
  TCP_PRECHECK_MIN_CANDIDATES=120
  TCP_PRECHECK_TIMEOUT_MS=200
  TCP_PRECHECK_THREADS=32
  TCP_PRECHECK_MAX_CANDIDATES=30
  mkdir -p "$WORK_DIR"
  apply_tcp_precheck "$port" "$selected_path" "$map_path"
  kill "$server_pid" 2>/dev/null || true
  wait "$server_pid" 2>/dev/null || true

  total_count="$(wc -l < "$selected_path" | tr -d ' ')"
  new_count="$(grep -vc '^192\.0\.2\.1$' "$selected_path")"
  [[ "$total_count" == "31" ]] || fail "TCP precheck should keep 30 new and one previous candidate, got $total_count"
  [[ "$new_count" == "30" ]] || fail "TCP precheck should cap new candidates at 30, got $new_count"
  grep -qx '192.0.2.1' "$selected_path" || fail "TCP precheck should always retain previous candidates"
  grep -q 'TCP precheck input=122 connected=121 kept_new=30 kept_previous=1 elapsed_ms=' "$LOG_FILE" \
    || fail "TCP precheck should log input, connected, retained counts, and elapsed time"

  local infra_selected_path="$tmp_dir/infra-selected.txt"
  local infra_map_path="$tmp_dir/infra-map.csv"
  for index in $(seq 1 121); do
    printf '198.18.0.%s\n' "$index" >> "$infra_selected_path"
    printf '198.18.0.%s,DE,ip.zip\n' "$index" >> "$infra_map_path"
  done
  timeout() { return 127; }
  apply_tcp_precheck "$port" "$infra_selected_path" "$infra_map_path"
  unset -f timeout
  [[ "$(wc -l < "$infra_selected_path" | tr -d ' ')" == "121" ]] \
    || fail "TCP precheck infrastructure failure should retain the original candidates"
  grep -q 'WARN: TCP precheck failed; using original candidates.' "$LOG_FILE" \
    || fail "TCP precheck infrastructure failure should be logged"

  local empty_selected_path="$tmp_dir/empty-selected.txt"
  local empty_map_path="$tmp_dir/empty-map.csv"
  local work_items_path="$tmp_dir/port-work-items.csv"
  for index in $(seq 1 121); do
    printf '127.0.1.%s\n' "$index" >> "$empty_selected_path"
    printf '127.0.1.%s,DE,ip.zip\n' "$index" >> "$empty_map_path"
  done
  apply_tcp_precheck "$port" "$empty_selected_path" "$empty_map_path"
  [[ ! -s "$empty_selected_path" ]] || fail "Valid zero-connect TCP precheck should produce an empty candidate file"
  printf '%s,focus-DE,%s,%s\n' "$port" "$empty_selected_path" "$empty_map_path" > "$work_items_path"
  prune_empty_work_items "$work_items_path"
  [[ ! -s "$work_items_path" ]] || fail "Empty TCP precheck work items should be removed before CFST"
  grep -q 'Skipping empty TCP precheck work item' "$LOG_FILE" \
    || fail "Skipped empty TCP precheck work item should be logged"
}

test_publication_skips_unchanged_and_stale_files() (
  export CFOPT_SOURCE_ONLY=1 GITHUB_TOKEN_CFOPT=mock
  WORK_DIR="$(mktemp -d)"
  source "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh"
  curl() {
    [[ "$*" == *'?ref='* ]] || exit 33
    echo '{"encoding":"base64","content":"YWJj","sha":"mock"}' > "$WORK_DIR/github-meta.json"
    echo 200
  }
  printf abc > "$CSV_PATH"
  publish_file_to_github "$CSV_PATH" test.csv test
  grep -q unchanged "$LOG_FILE" || fail "unchanged CSV was not recognized"
  printf stale > "$PROXYIP_BEST_PATH"
  DISABLE_PROXYIP_BEST=1
  if refresh_proxyip_best; then fail "disabled generation published stale data"; fi
  DISABLE_PROXYIP_BEST=0
  PROXYIP_BEST_SCRIPT="$WORK_DIR/fail.py"
  echo "raise SystemExit(1)" > "$PROXYIP_BEST_SCRIPT"
  if refresh_proxyip_best; then fail "failed generation published stale data"; fi
  [[ ! -f "$WORK_DIR/last-proxyip-success.txt" ]] || fail "unexpected success marker"
)

test_proxyip_best_generator_ranks_candidates_by_worker_latency() {
  local tmp_dir source_txt output_txt ready_file cert_file key_file
  tmp_dir="$(mktemp -d)"
  source_txt="$tmp_dir/all.txt"
  output_txt="$tmp_dir/proxyip-best.txt"
  ready_file="$tmp_dir/ready"
  cert_file="$tmp_dir/cert.pem"
  key_file="$tmp_dir/key.pem"

  openssl req -x509 -newkey rsa:2048 -nodes \
    -keyout "$key_file" -out "$cert_file" -days 1 -subj '/CN=cloudflare.com' \
    >/dev/null 2>&1

  python3 - "$ready_file" "$cert_file" "$key_file" <<'PY' &
import socket
import ssl
import sys
import threading
import time
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ready, cert_file, key_file = sys.argv[1:]
context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
context.load_cert_chain(cert_file, key_file)

def server(port, delay):
    sock = socket.socket()
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("127.0.0.1", port))
    sock.listen()
    while True:
        conn, _ = sock.accept()
        try:
            with context.wrap_socket(conn, server_side=True) as tls_conn:
                tls_conn.recv(4096)
                time.sleep(delay)
                tls_conn.sendall(b"HTTP/1.1 204 No Content\r\nConnection: close\r\n\r\n")
        except (ConnectionError, ssl.SSLError):
            pass

threading.Thread(target=server, args=(19081, 0.001), daemon=True).start()
threading.Thread(target=server, args=(19082, 0.05), daemon=True).start()

class Checker(BaseHTTPRequestHandler):
    def do_GET(self):
        candidate = parse_qs(urlparse(self.path).query).get("proxyip", [""])[0]
        latency = 12 if candidate.endswith(":19081") else 80
        payload = {
            "success": True,
            "responseTime": latency,
            "probe_results": {"ipv4": {"ok": True, "exit": {"ip": "198.51.100.20"}}},
        }
        body = json.dumps(payload).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_args):
        pass

threading.Thread(target=ThreadingHTTPServer(("127.0.0.1", 19084), Checker).serve_forever, daemon=True).start()
open(ready, "w").close()
while True:
    time.sleep(1)
PY
  local server_pid=$!
  for _ in $(seq 1 50); do
    [[ -f "$ready_file" ]] && break
    sleep 0.1
  done

  cat > "$source_txt" <<'TXT'
127.0.0.1:19082#SG
127.0.0.1:19081#SG
TXT

  python3 "$ROOT_DIR/scripts/generate_proxyip_best.py" \
    --source "file://$source_txt" \
    --output "$output_txt" \
    --countries SG \
    --limit 1 \
    --timeout 0.5 \
    --workers 2 \
    --checker-url http://127.0.0.1:19084/check
  kill "$server_pid" 2>/dev/null || true

  grep -q '^127\.0\.0\.1:19081#SG$' "$output_txt" || fail "proxyip best generator should keep the fastest SG proxyip"
  if grep -q '^127\.0\.0\.1:19082#SG$' "$output_txt"; then
    fail "proxyip best generator kept the slower SG proxyip"
  fi
}

test_proxyip_best_generator_rejects_tcp_only_candidates() {
  local tmp_dir source_txt output_txt ready_file
  tmp_dir="$(mktemp -d)"
  source_txt="$tmp_dir/all.txt"
  output_txt="$tmp_dir/proxyip-best.txt"
  ready_file="$tmp_dir/ready"

  python3 - "$ready_file" <<'PY' &
import socket
import sys
import threading
import time
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ready = sys.argv[1]
sock = socket.socket()
sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
sock.bind(("127.0.0.1", 19083))
sock.listen()

class Checker(BaseHTTPRequestHandler):
    def do_GET(self):
        body = json.dumps({"success": False, "responseTime": 1, "probe_results": {}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_args):
        pass

threading.Thread(target=ThreadingHTTPServer(("127.0.0.1", 19085), Checker).serve_forever, daemon=True).start()
open(ready, "w").close()
while True:
    conn, _ = sock.accept()
    time.sleep(0.2)
    conn.close()
PY
  local server_pid=$!
  for _ in $(seq 1 50); do
    [[ -f "$ready_file" ]] && break
    sleep 0.1
  done

  cat > "$source_txt" <<'TXT'
127.0.0.1:19083#SG
TXT

  if python3 "$ROOT_DIR/scripts/generate_proxyip_best.py" \
    --source "file://$source_txt" \
    --output "$output_txt" \
    --countries SG \
    --limit 1 \
    --timeout 0.5 \
    --workers 2 \
    --checker-url http://127.0.0.1:19085/check; then
    kill "$server_pid" 2>/dev/null || true
    fail "empty ProxyIP generation must report failure"
  fi
  kill "$server_pid" 2>/dev/null || true

  [[ ! -s "$output_txt" ]] || fail "proxyip best generator should reject a TCP-only candidate"
}

test_proxyip_best_generator_allows_country_specific_limits() {
  python3 - "$ROOT_DIR" <<'PY'
import importlib.util
import sys
from pathlib import Path

script = Path(sys.argv[1]) / "scripts" / "generate_proxyip_best.py"
spec = importlib.util.spec_from_file_location("generate_proxyip_best", script)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

limits = module.parse_country_limits("HK=50, SG=12")
if limits != {"HK": 50, "SG": 12}:
    raise SystemExit(f"unexpected country-specific proxyip limits: {limits}")
PY
}

test_openwrt_runner_uses_isolated_direct_namespace() {
  local setup="$ROOT_DIR/scripts/openwrt/setup-cfopt-netns.sh"
  local runner="$ROOT_DIR/scripts/openwrt/cfopt-openwrt-run.sh"
  local installer="$ROOT_DIR/scripts/openwrt/install-cfopt-openwrt.sh"
  [[ -f "$setup" && -f "$runner" && -f "$installer" ]] \
    || fail "OpenWrt runner scripts must exist"
  grep -q 'type macvlan mode bridge' "$setup" \
    || fail "OpenWrt runner must use a dedicated macvlan namespace"
  grep -q 'route add default via.*GATEWAY' "$setup" \
    || fail "OpenWrt runner namespace must use the direct gateway"
  grep -Fq 'ip netns exec "$NAMESPACE" env' "$runner" \
    || fail "OpenWrt benchmark must run inside the direct namespace"
  grep -q 'Refusing benchmark through unexpected OpenWrt egress' "$runner" \
    || fail "OpenWrt runner must verify its direct Telecom egress"
  grep -Fq 'TARGET_PATH="${CFOPT_TARGET_PATH:-CTC_CD.csv}"' "$runner" \
    || fail "OpenWrt runner must publish the Chengdu Telecom CSV"
  grep -q 'TCP_PRECHECK_ENABLED=0' "$runner" \
    || fail "OpenWrt runner must avoid the incompatible BusyBox TCP precheck"
  grep -q 'PROXYIP_BEST_WORKERS=24' "$runner" \
    || fail "OpenWrt runner must use a memory-conscious ProxyIP worker count"
  grep -Fq 'CRON_SCHEDULE:-0 11 * * *' "$installer" \
    || fail "OpenWrt UTC cron must default to 19:00 Asia/Shanghai"
}

test_subconverter_group_order_and_pool_names() {
  python3 - "$ROOT_DIR" <<'PY'
from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
full = root / "CFOpt_Subconverter.ini"
lite = root / "CFOpt_Subconverter_lite.ini"
cmliussss = root / "CFOpt_Subconverter_lite_cmliussss.ini"
deleted = root / "CFOpt_Subconverter_lite_twitter_plain.ini"
china_media = root / "rules" / "ChinaMediaDirect.list"
bilibili = root / "rules" / "Bilibili.list"

if deleted.exists():
    raise SystemExit(f"{deleted}: obsolete experimental config should be deleted")

def lines(path, prefix):
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip().startswith(prefix)]

def text(path):
    return path.read_text(encoding="utf-8")

lite_rules = lines(lite, "ruleset=")
cmliussss_rules = lines(cmliussss, "ruleset=")
lite_groups = lines(lite, "custom_proxy_group=")
cmliussss_groups = lines(cmliussss, "custom_proxy_group=")

if lite_rules != cmliussss_rules:
    raise SystemExit("CFOpt_Subconverter_lite.ini rulesets must match CFOpt_Subconverter_lite_cmliussss.ini")
if lite_groups != cmliussss_groups:
    raise SystemExit("CFOpt_Subconverter_lite.ini proxy groups must match CFOpt_Subconverter_lite_cmliussss.ini")

full_rules = set(lines(full, "ruleset="))
for rule in cmliussss_rules:
    if rule not in full_rules:
        raise SystemExit(f"{full}: missing lite baseline ruleset: {rule}")

required_business_groups = [
    "custom_proxy_group=CodeAgent`select`[]JP Proxy ↪`[]HK Proxy ↪`[]US Proxy ↪`[]KR Proxy ↪`[]DE Pool`[]JP Pool`[]TW Proxy ↪`[]SG Proxy ↪`[]Auto`[]DIRECT",
    "custom_proxy_group=Polymarket`select`[]Polymarket DE + AT Pool`[]Polymarket GB + IE Pool`[]Polymarket DE + IE Pool`[]KR Proxy ↪`[]HK Proxy ↪`[]HK Pool`[]Auto`[]DIRECT",
    "custom_proxy_group=OKX`select`[]OKX HK Pool`[]OKX HK Proxy ↪`[]KR Proxy ↪`[]SG Proxy ↪`[]Auto`[]DIRECT",
    "custom_proxy_group=Binance`select`[]Binance JP Pool`[]Binance JP Proxy ↪`[]Binance KR Proxy ↪`[]Binance HK Proxy ↪`[]Auto`[]DIRECT",
    "custom_proxy_group=Twitter`select`[]JP Pool`[]KR Pool`[]SG Pool`[]HK Pool`[]TW Pool`[]Auto`[]DIRECT",
    "custom_proxy_group=Steam`select`[]JP Pool`[]KR Pool`[]SG Pool`[]HK Pool`[]TW Pool`[]Auto`[]DIRECT",
]
full_text = text(full)
for group in required_business_groups:
    if group not in full_text:
        raise SystemExit(f"{full}: missing aligned business group: {group}")

for path in [full, lite, cmliussss]:
    content = text(path)
    hf_mirror_rule = "ruleset=Direct,[]DOMAIN-SUFFIX,hf-mirror.com"
    xethub_rule = "ruleset=Direct,[]DOMAIN-SUFFIX,xethub.hf.co"
    deepdns_rule = "ruleset=Direct,[]DOMAIN-SUFFIX,deepdns.dpdns.org"
    if hf_mirror_rule not in content or xethub_rule not in content or deepdns_rule not in content:
        raise SystemExit(f"{path}: hf-mirror, XetHub, and deepdns.dpdns.org must route Direct")
    mainland_direct_rule = "ruleset=Direct,https://raw.githubusercontent.com/GuardSkill/CFOpt/main/rules/MainlandDirect.list"
    if not content.index(hf_mirror_rule) < content.index(xethub_rule) < content.index(deepdns_rule) < content.index(mainland_direct_rule):
        raise SystemExit(f"{path}: high-priority Direct domain rules must precede MainlandDirect in the expected order")
    if "github.com/GuardSkill/CFOpt/raw/refs/heads/main" in content:
        raise SystemExit(f"{path}: use raw.githubusercontent.com URLs for cmliussss compatibility")
    if "rules/Bilibili.list" in content and "ruleset=Direct,https://raw.githubusercontent.com/GuardSkill/CFOpt/main/rules/Bilibili.list" not in content:
        raise SystemExit(f"{path}: Bilibili rules must route to Direct")
    media_rule = "ruleset=Direct,https://raw.githubusercontent.com/GuardSkill/CFOpt/main/rules/ChinaMediaDirect.list"
    bili_rule = "ruleset=Direct,https://raw.githubusercontent.com/GuardSkill/CFOpt/main/rules/Bilibili.list"
    if media_rule not in content or bili_rule not in content:
        raise SystemExit(f"{path}: missing high-traffic mainland media Direct rules")
    if content.index(media_rule) > content.index("ruleset=Binance,") or content.index(bili_rule) > content.index("ruleset=Binance,"):
        raise SystemExit(f"{path}: mainland media Direct rules must precede exchange proxy rules")
    if "custom_proxy_group=CodeAgent`select`[]JP Proxy ↪`[]HK Proxy ↪`[]US Proxy ↪`[]KR Proxy ↪`[]DE Pool`[]JP Pool`[]TW Proxy ↪`[]SG Proxy ↪`[]Auto`[]DIRECT" not in content:
        raise SystemExit(f"{path}: CodeAgent must prioritize JP, HK, US, and KR Proxy pools in that order")
    codeagent_filters = {
        "JP Proxy ↪": "(🇯🇵 )?JP ↪ \\[",
        "HK Proxy ↪": "(🇭🇰 )?HK ↪ \\[",
        "TW Proxy ↪": "(🇹🇼 )?TW ↪ \\[",
        "KR Proxy ↪": "(🇰🇷 )?KR ↪ \\[",
        "SG Proxy ↪": "(🇸🇬 )?SG ↪ \\[",
        "US Proxy ↪": "(🇺🇸 )?US ↪ \\[",
    }
    for group_name, node_filter in codeagent_filters.items():
        prefix = f"custom_proxy_group={group_name}`url-test`"
        matches = [line for line in lines(path, prefix) if node_filter in line]
        if len(matches) != 1:
            raise SystemExit(f"{path}: expected one shared CodeAgent group for {group_name}, got {matches}")
        if "https://chatgpt.com/backend-api/codex" not in matches[0]:
            raise SystemExit(f"{path}: {group_name} must probe the Codex backend: {matches[0]}")
    if "ruleset=Steam,https://raw.githubusercontent.com/GuardSkill/CFOpt/main/rules/Steam.list" not in content:
        raise SystemExit(f"{path}: missing Steam ruleset")
    if "custom_proxy_group=Steam`select`[]JP Pool`[]KR Pool`[]SG Pool`[]HK Pool`[]TW Pool`[]Auto`[]DIRECT" not in content:
        raise SystemExit(f"{path}: Steam must use plain country pools like Twitter")
    steam_group = next((line for line in lines(path, "custom_proxy_group=Steam`select`")), "")
    if "Proxy ↪" in steam_group or "[]Proxy" in steam_group:
        raise SystemExit(f"{path}: Steam must not use Proxy or ProxyIP chain groups: {steam_group}")
    if "custom_proxy_group=OKX HK Proxy ↪`url-test`^.*HK ↪ \\[`https://www.okx.com/api/v5/market/ticker?instId=BTC-USDT`780,,50" not in content:
        raise SystemExit(f"{path}: OKX HK Proxy must retest every 13 minutes")
    if "custom_proxy_group=OKX HK Pool`url-test`^(🇭🇰 )?HK \\[`https://www.okx.com/api/v5/market/ticker?instId=BTC-USDT`780,,50" not in content:
        raise SystemExit(f"{path}: OKX HK Pool must use plain HK nodes and the OKX probe")
    if "custom_proxy_group=HK Proxy ↪`url-test`^.*HK ↪ \\[`https://www.okx.com/api/v5/market/ticker?instId=BTC-USDT`" in content:
        raise SystemExit(f"{path}: OKX must not reuse the shared HK Proxy group")
    binance_test_url = "https://api.binance.com/api/v3/ping"
    binance_groups = {
        "Binance JP Proxy ↪": "^.*JP ↪ \\[",
        "Binance KR Proxy ↪": "^.*KR ↪ \\[",
        "Binance JP Pool": "^(🇯🇵 )?JP \\[",
        "Binance HK Proxy ↪": "^.*HK ↪ \\[",
    }
    for group_name, node_filter in binance_groups.items():
        matches = [line for line in lines(path, f"custom_proxy_group={group_name}`url-test`")]
        if len(matches) != 1 or node_filter not in matches[0] or binance_test_url not in matches[0]:
            raise SystemExit(f"{path}: invalid Binance business pool {group_name}: {matches}")
    polymarket_test_url = "https://clob.polymarket.com/markets?next_cursor="
    polymarket_url_test_groups = [
        line for line in lines(path, "custom_proxy_group=")
        if "`url-test`" in line and ("Polymarket" in line or "gamma-api.polymarket.com" in line or "clob.polymarket.com" in line)
    ]
    for group in polymarket_url_test_groups:
        if polymarket_test_url not in group:
            raise SystemExit(f"{path}: Polymarket url-test must use stable CLOB markets URL: {group}")
    if "book?token_id=" in content:
        raise SystemExit(f"{path}: Polymarket url-test must not use changing book token URLs")
    plain_pool_patterns = {
        "HK Pool": ["🇭🇰 HK [BJ#01 ip.zip]", "🇭🇰 HK ↪ [BJ#01 ip.zip]"],
        "JP Pool": ["🇯🇵 JP [BJ#01 ip.zip]", "🇯🇵 JP ↪ [BJ#01 ip.zip]"],
        "KR Pool": ["🇰🇷 KR [BJ#01 ip.zip]", "🇰🇷 KR ↪ [BJ#01 ip.zip]"],
        "SG Pool": ["🇸🇬 SG [BJ#01 ip.zip]", "🇸🇬 SG ↪ [BJ#01 ip.zip]"],
        "DE Pool": ["🇩🇪 DE [BJ#01 ip.zip]", "🇩🇪 DE ↪ [BJ#01 ip.zip]"],
    }
    groups = {}
    for line in lines(path, "custom_proxy_group="):
        parts = line[len("custom_proxy_group="):].split("`")
        if len(parts) >= 3 and parts[1] == "url-test":
            groups[parts[0]] = parts[2]
    for group, samples in plain_pool_patterns.items():
        pattern = groups.get(group)
        if not pattern:
            raise SystemExit(f"{path}: missing plain country pool: {group}")
        if "↪" in pattern:
            raise SystemExit(f"{path}: {group} must only match plain nodes, got {pattern}")
        if not re.search(pattern, samples[0]):
            raise SystemExit(f"{path}: {group} does not match plain node {samples[0]!r}")
        if re.search(pattern, samples[1]):
            raise SystemExit(f"{path}: {group} must not match ProxyIP node {samples[1]!r}")
    for forbidden in ["馃", "北京测速", "成都测速", "custom_proxy_group=Region"]:
        if forbidden in content:
            raise SystemExit(f"{path}: forbidden stale content found: {forbidden}")
    if path.name.startswith("CFOpt_Subconverter_lite") and "custom_proxy_group=LB-20min" in content:
        raise SystemExit(f"{path}: lite config should not include LB-20min")

for rule_file in [china_media, bilibili]:
    rules = [line.strip() for line in text(rule_file).splitlines() if line.strip() and not line.startswith("#")]
    if len(rules) != len(set(rules)):
        raise SystemExit(f"{rule_file}: duplicate rules are not allowed")
    invalid = [rule for rule in rules if not rule.startswith(("DOMAIN,", "DOMAIN-SUFFIX,"))]
    if invalid:
        raise SystemExit(f"{rule_file}: unsupported router domain rules: {invalid}")

required_direct_domains = {
    "DOMAIN-SUFFIX,v.qq.com",
    "DOMAIN-SUFFIX,vv.video.qq.com",
    "DOMAIN-SUFFIX,gitv.tv",
    "DOMAIN-SUFFIX,douyin.com",
    "DOMAIN-SUFFIX,douyinvod.com",
    "DOMAIN-SUFFIX,ixigua.com",
    "DOMAIN-SUFFIX,iqiyi.com",
    "DOMAIN-SUFFIX,kumiao.tv",
    "DOMAIN-SUFFIX,mgtv.com",
    "DOMAIN-SUFFIX,kuaishou.com",
    "DOMAIN-SUFFIX,yximgs.com",
    "DOMAIN-SUFFIX,acfun.cn",
    "DOMAIN-SUFFIX,douyu.com",
    "DOMAIN-SUFFIX,huya.com",
    "DOMAIN-SUFFIX,sohu.com",
    "DOMAIN-SUFFIX,aliyundrive.com",
}
media_rules = set(line.strip() for line in text(china_media).splitlines())
missing = required_direct_domains - media_rules
if missing:
    raise SystemExit(f"{china_media}: missing required media/large-traffic Direct domains: {sorted(missing)}")

required_bilibili_domains = {
    "DOMAIN-SUFFIX,bilibili.tv",
    "DOMAIN-SUFFIX,bilivideo.com",
    "DOMAIN-SUFFIX,hdslb.com",
    "DOMAIN-SUFFIX,biliimg.com",
}
bilibili_rules = set(line.strip() for line in text(bilibili).splitlines())
missing = required_bilibili_domains - bilibili_rules
if missing:
    raise SystemExit(f"{bilibili}: missing Bilibili TV/CDN Direct domains: {sorted(missing)}")
PY
}

test_tracked_csv_node_labels_are_ascii_safe() {
  for csv in "$ROOT_DIR/CMCC_BJ.csv" "$ROOT_DIR/CTC_CD.csv"; do
    python3 - "$csv" <<'PY' || fail "tracked CSV header is not canonical UTF-8: $csv"
import csv
import sys

with open(sys.argv[1], encoding="utf-8-sig", newline="") as handle:
    rows = list(csv.reader(handle))
expected_headers = [
    ["IP", "Port", "DataCenter", "City", "TLS", "Sent", "Received", "LossRate", "AverageLatency", "DownloadSpeedMBps"],
    ["IP地址", "端口", "数据中心", "城市", "TLS", "已发送", "已接收", "丢包率", "平均延迟", "下载速度(MB/s)"],
]
if not rows or rows[0] not in expected_headers or any(len(row) != len(rows[0]) for row in rows[1:]):
    raise SystemExit(1)
PY
    if grep -Eq '馃|北京测速|成都测速' "$csv"; then
      fail "tracked CSV contains mojibake or old location labels: $csv"
    fi
  done
}

test_polymarket_rules_cover_core_api_domains() {
  local rules_file="$ROOT_DIR/rules/Polymarket.list"
  local required_rules=(
    "DOMAIN-SUFFIX,gamma-api.polymarket.com"
    "DOMAIN-SUFFIX,data-api.polymarket.com"
    "DOMAIN-SUFFIX,clob.polymarket.com"
    "DOMAIN-SUFFIX,ws-subscriptions-clob.polymarket.com"
    "DOMAIN-SUFFIX,ws-subscriptions-user.polymarket.com"
    "DOMAIN-SUFFIX,bridge.polymarket.com"
    "DOMAIN-SUFFIX,polymarket.com"
    "DOMAIN-SUFFIX,polymarketcdn.com"
    "DOMAIN-KEYWORD,polymarket"
    "DOMAIN-KEYWORD,thegraph"
  )

  for rule in "${required_rules[@]}"; do
    grep -qxF "$rule" "$rules_file" || fail "Polymarket rules missing: $rule"
  done
}

test_polymarket_rules_are_inlined_in_subconverter_configs() {
  local config
  local required_rules=(
    "ruleset=Polymarket,[]DOMAIN-SUFFIX,gamma-api.polymarket.com"
    "ruleset=Polymarket,[]DOMAIN-SUFFIX,data-api.polymarket.com"
    "ruleset=Polymarket,[]DOMAIN-SUFFIX,clob.polymarket.com"
    "ruleset=Polymarket,[]DOMAIN-SUFFIX,ws-subscriptions-clob.polymarket.com"
    "ruleset=Polymarket,[]DOMAIN-SUFFIX,ws-subscriptions-user.polymarket.com"
    "ruleset=Polymarket,[]DOMAIN-SUFFIX,bridge.polymarket.com"
    "ruleset=Polymarket,[]DOMAIN-SUFFIX,polymarket.com"
    "ruleset=Polymarket,[]DOMAIN-SUFFIX,polymarketcdn.com"
    "ruleset=Polymarket,[]DOMAIN-KEYWORD,polymarket"
    "ruleset=Polymarket,[]DOMAIN-KEYWORD,thegraph"
  )

  for config in "$ROOT_DIR/CFOpt_Subconverter.ini" "$ROOT_DIR/CFOpt_Subconverter_lite.ini" "$ROOT_DIR/CFOpt_Subconverter_lite_cmliussss.ini"; do
    for rule in "${required_rules[@]}"; do
      grep -qxF "$rule" "$config" || fail "$config missing inline Polymarket rule: $rule"
    done

    if grep -q '^ruleset=Polymarket,https://' "$config"; then
      fail "$config should inline Polymarket rules instead of depending on remote rule fetch"
    fi
  done
}

test_twitter_rules_cover_core_domains() {
  local rules_file="$ROOT_DIR/rules/Twitter.list"
  local required_rules=(
    "DOMAIN-SUFFIX,x.com"
    "DOMAIN-SUFFIX,twitter.com"
    "DOMAIN-SUFFIX,t.co"
    "DOMAIN-SUFFIX,twimg.com"
    "DOMAIN-SUFFIX,tweetdeck.com"
    "DOMAIN-SUFFIX,periscope.tv"
    "DOMAIN-SUFFIX,pscp.tv"
  )

  for rule in "${required_rules[@]}"; do
    grep -qxF "$rule" "$rules_file" || fail "Twitter rules missing: $rule"
  done
}

test_twitter_rules_are_referenced_in_subconverter_configs() {
  local config
  local rule="ruleset=Twitter,https://raw.githubusercontent.com/GuardSkill/CFOpt/main/rules/Twitter.list"

  for config in "$ROOT_DIR/CFOpt_Subconverter.ini" "$ROOT_DIR/CFOpt_Subconverter_lite.ini" "$ROOT_DIR/CFOpt_Subconverter_lite_cmliussss.ini"; do
    grep -qxF "$rule" "$config" || fail "$config missing Twitter ruleset: $rule"
  done
}

test_steam_rules_cover_core_store_and_community_domains() {
  local rules_file="$ROOT_DIR/rules/Steam.list"
  local required_rules=(
    "DOMAIN-SUFFIX,steampowered.com"
    "DOMAIN-SUFFIX,steamcommunity.com"
    "DOMAIN-SUFFIX,steam-chat.com"
    "DOMAIN-SUFFIX,chat.steamcontent.com"
    "DOMAIN-SUFFIX,steamstatic.com"
    "DOMAIN-SUFFIX,steamusercontent.com"
    "DOMAIN-SUFFIX,valvesoftware.com"
    "DOMAIN,steamcommunity-a.akamaihd.net"
    "DOMAIN,steamstore-a.akamaihd.net"
    "DOMAIN,steamusercontent-a.akamaihd.net"
  )

  for rule in "${required_rules[@]}"; do
    grep -qxF "$rule" "$rules_file" || fail "Steam rules missing: $rule"
  done
}

test_steam_download_domains_are_routed_direct() {
  local direct_rules_file="$ROOT_DIR/rules/MainlandDirect.list"
  local steam_rules_file="$ROOT_DIR/rules/Steam.list"
  local required_rules=(
    "DOMAIN-SUFFIX,steamserver.net"
    "DOMAIN-SUFFIX,steamcontent.com"
    "DOMAIN-SUFFIX,cm.steampowered.com"
    "DOMAIN,steamconnecttest.com"
    "DOMAIN,steamcdn-a.akamaihd.net"
    "DOMAIN,steampipe.akamaized.net"
    "DOMAIN-SUFFIX,clngaa.com"
    "DOMAIN-SUFFIX,eccdnx.com"
    "DOMAIN-SUFFIX,pphimalayanrt.com"
    "DOMAIN-SUFFIX,baishancdnx.cn"
  )

  for rule in "${required_rules[@]}"; do
    grep -qxF "$rule" "$direct_rules_file" || fail "MainlandDirect rules missing Steam download domain: $rule"
  done

  ! grep -qxF "DOMAIN-SUFFIX,steamserver.net" "$steam_rules_file" || fail "Steam download domain must not remain in Steam rules: steamserver.net"
  ! grep -qxF "DOMAIN-SUFFIX,steamcontent.com" "$steam_rules_file" || fail "Steam download domain must not remain in Steam rules: steamcontent.com"
  ! grep -qxF "DOMAIN,steamcdn-a.akamaihd.net" "$steam_rules_file" || fail "Steam download domain must not remain in Steam rules: steamcdn-a.akamaihd.net"
  ! grep -qxF "DOMAIN,steampipe.akamaized.net" "$steam_rules_file" || fail "Steam download domain must not remain in Steam rules: steampipe.akamaized.net"
  grep -qxF "DOMAIN-SUFFIX,steampowered.com" "$steam_rules_file" || fail "Steam rules must retain steampowered.com for API/store traffic"
  ! grep -qxF "DOMAIN,api.steampowered.com" "$direct_rules_file" || fail "api.steampowered.com should remain in the Steam group"
}

test_steam_rules_are_referenced_in_subconverter_configs() {
  local config
  local rule="ruleset=Steam,https://raw.githubusercontent.com/GuardSkill/CFOpt/main/rules/Steam.list"
  local chat_override="ruleset=Steam,[]DOMAIN-SUFFIX,chat.steamcontent.com"
  local cm_override="ruleset=Direct,[]DOMAIN-SUFFIX,cm.steampowered.com"
  local mainland_direct="ruleset=Direct,https://raw.githubusercontent.com/GuardSkill/CFOpt/main/rules/MainlandDirect.list"

  for config in "$ROOT_DIR/CFOpt_Subconverter.ini" "$ROOT_DIR/CFOpt_Subconverter_lite.ini" "$ROOT_DIR/CFOpt_Subconverter_lite_cmliussss.ini"; do
    grep -qxF "$rule" "$config" || fail "$config missing Steam ruleset: $rule"
    grep -qxF "$chat_override" "$config" || fail "$config missing Steam chat priority override"
    grep -qxF "$cm_override" "$config" || fail "$config missing direct Steam CM priority override"
    local chat_line cm_line direct_line
    chat_line="$(grep -nF "$chat_override" "$config" | cut -d: -f1)"
    cm_line="$(grep -nF "$cm_override" "$config" | cut -d: -f1)"
    direct_line="$(grep -nF "$mainland_direct" "$config" | cut -d: -f1)"
    (( chat_line < direct_line )) || fail "$config Steam chat override must precede broad steamcontent direct rule"
    (( cm_line < direct_line )) || fail "$config Steam CM override must precede general routing rules"
  done
}

test_dead_by_daylight_eac_domains_are_routed_direct() {
  local direct_rules_file="$ROOT_DIR/rules/MainlandDirect.list"
  local required_rules=(
    "DOMAIN-SUFFIX,easyanticheat.net"
    "DOMAIN-SUFFIX,eac-cdn.com"
    "DOMAIN-SUFFIX,eac-prod.on.epicgames.com"
  )

  for rule in "${required_rules[@]}"; do
    grep -qxF "$rule" "$direct_rules_file" || fail "MainlandDirect rules missing Dead by Daylight EAC domain: $rule"
  done
}

test_mainland_direct_covers_domestic_ai_model_providers() {
  local rules_file="$ROOT_DIR/rules/MainlandDirect.list"
  local required_rules=(
    "DOMAIN-SUFFIX,deepseek.com"
    "DOMAIN-SUFFIX,doubao.com"
    "DOMAIN-SUFFIX,doubao.com.cn"
    "DOMAIN-SUFFIX,doubao.cn"
    "DOMAIN-SUFFIX,volcengine.com"
    "DOMAIN-SUFFIX,volces.com"
    "DOMAIN-SUFFIX,moonshot.cn"
    "DOMAIN-SUFFIX,moonshot.ai"
    "DOMAIN-SUFFIX,kimi.com"
    "DOMAIN-SUFFIX,qwen.ai"
    "DOMAIN-SUFFIX,dashscope.aliyuncs.com"
    "DOMAIN-SUFFIX,maas.aliyuncs.com"
    "DOMAIN-SUFFIX,hf-mirror.com"
    "DOMAIN-SUFFIX,yuque.com"
    "DOMAIN-SUFFIX,yuque.com.cn"
    "DOMAIN-SUFFIX,yuqueapp.com"
    "DOMAIN-SUFFIX,yuqueapp.cn"
    "DOMAIN-SUFFIX,yuqueusercontent.com"
    "DOMAIN-SUFFIX,zhihu.com"
    "DOMAIN-SUFFIX,zhihu.cn"
    "DOMAIN-SUFFIX,zhimg.com"
    "DOMAIN-SUFFIX,zhihuishu.com"
  )

  for rule in "${required_rules[@]}"; do
    grep -qxF "$rule" "$rules_file" || fail "MainlandDirect rules missing domestic AI provider: $rule"
  done
}

test_adaptive_pool_helper_generates_multiport_candidates() {
  local tmp_dir; tmp_dir="$(mktemp -d)"
  printf '%s\n' '108.162.198.19,443,JP' '45.131.71.183,8443,DE' > "$tmp_dir/previous.csv"
  printf '%s\n' '108.162.192.1,SG' > "$tmp_dir/gslege.csv"
  python3 "$ROOT_DIR/scripts/adaptive_pool.py" generate --previous-nodes "$tmp_dir/previous.csv" --gslege "$tmp_dir/gslege.csv" \
    --ports 443,8443 --ct-cidrs 104.16.0.0/30 --hot-output "$tmp_dir/hot.csv" --ct-output "$tmp_dir/ct.csv" \
    --multipliers DE=3,HK=2,KR=3 --samples 4 --max-prefixes 4 --ct-samples 2
  [[ "$(wc -l < "$tmp_dir/hot.csv" | tr -d ' ')" == 20 ]] || fail "adaptive hot pool count mismatch"
  [[ "$(wc -l < "$tmp_dir/ct.csv" | tr -d ' ')" == 4 ]] || fail "CT pool must cover every configured port"
}

test_linux_publication_rejects_all_zero_speeds() {
  (
    local tmp_dir
    tmp_dir="$(mktemp -d)"
    CFOPT_SOURCE_ONLY=1 source "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh"
    CSV_PATH="$tmp_dir/result.csv"
    PREVIOUS_NODES_PATH="$tmp_dir/previous.csv"
    LOG_FILE="$tmp_dir/runner.log"
    : > "$PREVIOUS_NODES_PATH"
    printf '%s\n' 'IP地址,端口,数据中心,城市,TLS,已发送,已接收,丢包率,平均延迟,下载速度(MB/s)' \
      '192.0.2.1,443,N/A,DE,true,2,2,0,100,0' > "$CSV_PATH"
    if assert_publication_safety; then
      fail "an all-zero result must not replace the published CSV"
    fi
    grep -q 'no node has a positive measured download speed' "$LOG_FILE" || fail "missing all-zero publication diagnosis"
    printf '%s\n' '192.0.2.2,443,FRA,DE,true,2,2,0,100,1.25' >> "$CSV_PATH"
    assert_publication_safety || fail "a result with a measured speed should pass the zero-speed guard"
  )
}

test_linux_probe_profile_and_publication_gate() {
  (
    local tmp_dir
    tmp_dir="$(mktemp -d)"
    export WORK_DIR="$tmp_dir" ENABLE_BESTCF_PROBE=1 CFOPT_SOURCE_ONLY=1
    source "$ROOT_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh"
    PROBE_ENDPOINT_SCRIPT="$tmp_dir/select.py"
    cat > "$PROBE_ENDPOINT_SCRIPT" <<'PY'
import argparse
import json
from pathlib import Path
parser = argparse.ArgumentParser()
for option in ("registry", "provider", "references", "output", "diagnostics"):
    parser.add_argument("--" + option, required=True)
args = parser.parse_args()
assert args.provider == "auto"
assert args.references == "104.16.0.1,172.64.0.1,103.31.4.1"
profile = {"name": "7rs", "host": "w.7rs.net", "identity_path": "/cdn-cgi/trace",
           "identity_format": "trace", "download_path": "/speedtest/?bytes={bytes}"}
Path(args.output).write_text(json.dumps(profile))
Path(args.diagnostics).write_text(json.dumps({"selected": profile}))
PY
    initialize_probe_endpoint
    [[ "$BESTCF_PROBE_HOST_SUFFIX" == "w.7rs.net" ]] || fail "Linux probe must use selected host"
    [[ "$BESTCF_IDENTITY_TEST_URL" == "https://w.7rs.net/cdn-cgi/trace" ]] || fail "Linux probe must use selected identity path"
    [[ "$DOWNLOAD_TEST_URL" == "https://w.7rs.net/speedtest/?bytes=20000000" ]] || fail "Linux probe must use selected download path"
    printf '%s\n' 'raise SystemExit(1)' > "$PROBE_ENDPOINT_SCRIPT"
    if initialize_probe_endpoint; then fail "failed health check must stop the Linux runner"; fi
    [[ ! -e "$PROBE_ENDPOINT_PROFILE_PATH" ]] || fail "failed health check must remove stale profile"

    CSV_PATH="$tmp_dir/result.csv"
    BESTCF_PROBE_DIAGNOSTICS_PATH="$tmp_dir/diagnostics.csv"
    PREVIOUS_NODES_PATH="$tmp_dir/previous.csv"
    MIN_NODES_PER_COUNTRY=3
    : > "$PREVIOUS_NODES_PATH"
    printf '%s\n' 'IP地址,端口,数据中心,城市,TLS,已发送,已接收,丢包率,平均延迟,下载速度(MB/s)' \
      '192.0.2.1,443,FRA,DE,true,2,2,0,100,1.25' \
      '192.0.2.2,443,FRA,DE,true,2,2,0,100,1.25' > "$CSV_PATH"
    printf '%s\n' 'Scope,IP,Port,Status,IdentityHTTP,DownloadHTTP,Error,ExpectedCountry,ConfirmedCountry,ConfirmedColo,IdentityLatencyMs,DownloadBytes,ElapsedSeconds,SpeedMBps' \
      'all,192.0.2.1,443,ok,200,200,,DE,DE,FRA,100,16384,1,1.25' \
      'all,192.0.2.2,443,identity_tls_error,0,200,,DE,,,0,20000,1,1.25' > "$BESTCF_PROBE_DIAGNOSTICS_PATH"
    if assert_publication_safety; then fail "identity TLS failures must not count toward verified downloads"; fi
    sed -i 's/identity_tls_error,0,200,,DE,,,0,20000/ok,200,200,,DE,DE,FRA,0,20000/' "$BESTCF_PROBE_DIAGNOSTICS_PATH"
    assert_publication_safety || fail "two verified downloads should meet the minimum"
  )
}


test_cfst_log_prefix_handles_scopes
test_linux_defaults_are_not_overly_strict_for_local_runs
test_previous_csv_nodes_use_shell_safe_line_endings
test_linux_country_speed_floor_defaults_and_parser
test_linux_country_speed_floors_filter_raw_mb_per_second_before_rolling_retention
test_linux_full_retest_and_rolling_merge_do_not_revive_stale_nodes
test_linux_country_minimum_fills_by_latency_without_speed
test_linux_country_speed_floor_protects_only_available_row
test_linux_filter_rejects_invalid_candidate_speeds_at_zero_floors
test_linux_runner_samples_large_country_files
test_linux_runner_applies_country_sample_multipliers
test_linux_runner_excludes_focus_countries_from_all_scope
test_linux_runner_waits_multiple_fast_cfst_jobs
test_runner_defaults_include_europe_focus_countries
test_runners_use_expected_schedules
test_self_hosted_workflow_publishes_renamed_csvs
test_focus_scopes_use_fast_download_profile
test_candidate_pool_defaults_are_expanded_before_precheck
test_missing_cfbestip_country_is_optional
test_ip164746_source_defaults_and_parser
test_adaptive_pool_helper_generates_multiport_candidates
test_linux_publication_rejects_all_zero_speeds
test_linux_probe_profile_and_publication_gate
test_linux_tcp_precheck_caps_new_candidates_and_keeps_previous
test_publication_skips_unchanged_and_stale_files
test_proxyip_best_generator_ranks_candidates_by_worker_latency
test_proxyip_best_generator_rejects_tcp_only_candidates
test_proxyip_best_generator_allows_country_specific_limits
test_openwrt_runner_uses_isolated_direct_namespace
test_subconverter_group_order_and_pool_names
test_tracked_csv_node_labels_are_ascii_safe
test_polymarket_rules_cover_core_api_domains
test_polymarket_rules_are_inlined_in_subconverter_configs
test_twitter_rules_cover_core_domains
test_twitter_rules_are_referenced_in_subconverter_configs
test_steam_rules_cover_core_store_and_community_domains
test_steam_download_domains_are_routed_direct
test_steam_rules_are_referenced_in_subconverter_configs
test_dead_by_daylight_eac_domains_are_routed_direct
test_mainland_direct_covers_domestic_ai_model_providers

printf 'Linux script tests passed.\n'
