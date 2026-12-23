#!/bin/sh
set -eu

# Local deployment settings may override the example Chengdu profile.
if [ -r /etc/cfopt/runner.env ]; then
    set -a
    . /etc/cfopt/runner.env
    set +a
fi
NAMESPACE="${CFOPT_NETNS:-cfopt}"
BASE_DIR="${CFOPT_BASE_DIR:-/opt/cfopt}"
REPO_DIR="$BASE_DIR/repo"
WORK_DIR="${CFOPT_WORK_DIR:-/opt/cfopt-work}"
TOKEN_FILE="${CFOPT_TOKEN_FILE:-/etc/cfopt/github-token}"
LOCK_DIR="/tmp/cfopt-openwrt.lock"
CFOPT_OWNER="${CFOPT_OWNER:-GuardSkill}"
CFOPT_REPO="${CFOPT_REPO:-CFOpt}"
CFOPT_BRANCH="${CFOPT_BRANCH:-main}"
ARCHIVE_URL="${CFOPT_ARCHIVE_URL:-https://codeload.github.com/$CFOPT_OWNER/$CFOPT_REPO/tar.gz/refs/heads/$CFOPT_BRANCH}"

if ! mkdir "$LOCK_DIR" 2>/dev/null; then
    echo "CFOpt OpenWrt benchmark is already running."
    exit 0
fi
cleanup() {
    rm -rf "$LOCK_DIR"
}
trap cleanup EXIT INT TERM

if [ ! -s "$TOKEN_FILE" ]; then
    echo "Missing GitHub token file: $TOKEN_FILE" >&2
    exit 1
fi
if [ ! -x "$BASE_DIR/bin/cfst" ]; then
    echo "Missing CFST executable: $BASE_DIR/bin/cfst" >&2
    exit 1
fi

mkdir -p "$BASE_DIR" "$WORK_DIR"
archive_path="/tmp/cfopt-main.tar.gz"
new_repo="$BASE_DIR/repo.new"
extract_root="/tmp/cfopt-repo-extract"
rm -rf "$new_repo" "$extract_root" "$archive_path"
mkdir -p "$extract_root"
curl --fail --location --retry 5 --retry-delay 3 --retry-all-errors \
    --output "$archive_path" "$ARCHIVE_URL"
tar -xzf "$archive_path" -C "$extract_root"
extracted_repo=""
for candidate in "$extract_root"/*; do
    if [ -d "$candidate" ]; then
        extracted_repo="$candidate"
        break
    fi
done
test -n "$extracted_repo"
mv "$extracted_repo" "$new_repo"
test -f "$new_repo/scripts/linux/invoke-cfopt-auto-push-linux.sh"
chmod 755 \
    "$new_repo/scripts/linux/invoke-cfopt-auto-push-linux.sh" \
    "$new_repo/scripts/openwrt/setup-cfopt-netns.sh"
rm -rf "$REPO_DIR"
mv "$new_repo" "$REPO_DIR"

"$REPO_DIR/scripts/openwrt/setup-cfopt-netns.sh"

egress="$(ip netns exec "$NAMESPACE" python3 - <<'PY'
import json
import urllib.request

request = urllib.request.Request(
    "https://api.ip.sb/geoip",
    headers={"User-Agent": "CFOpt-OpenWrt"},
)
with urllib.request.urlopen(request, timeout=15) as response:
    payload = json.load(response)
print(" ".join(str(payload.get(key, "")) for key in ("ip", "city", "isp", "asn")))
PY
)"
expected_city="${CFOPT_EXPECTED_CITY:-Chengdu}"
expected_isp="${CFOPT_EXPECTED_ISP:-China Telecom}"
expected_asn="${CFOPT_EXPECTED_ASN:-4134}"
case "$egress" in
    *"$expected_city"*"$expected_isp"*"$expected_asn"*) ;;
    *)
        echo "Refusing benchmark through unexpected OpenWrt egress: $egress" >&2
        exit 1
        ;;
esac
echo "Verified direct OpenWrt benchmark egress: $egress"

# A locally deployed candidate helper can be used before the next repository release.
if [ -f "$BASE_DIR/generic_candidate_pool.py" ]; then
    export GENERIC_POOL_SCRIPT="$BASE_DIR/generic_candidate_pool.py"
fi
if [ -f "$BASE_DIR/channel_latency_pool.py" ]; then
    cp "$BASE_DIR/channel_latency_pool.py" "$REPO_DIR/scripts/channel_latency_pool.py"
fi
if [ -f "$BASE_DIR/domain_candidate_pool.py" ]; then
    cp "$BASE_DIR/domain_candidate_pool.py" "$REPO_DIR/scripts/domain_candidate_pool.py"
fi
if [ -f "$BASE_DIR/cfopt-ctc-quality-run.sh" ]; then
    cp "$BASE_DIR/cfopt-ctc-quality-run.sh" "$REPO_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh"
fi

token="$(cat "$TOKEN_FILE")"
ip netns exec "$NAMESPACE" env \
    HOME=/root \
    GITHUB_TOKEN_CFOPT="$token" \
    WORK_DIR="$WORK_DIR" \
    CFST_PATH="$BASE_DIR/bin/cfst" \
    OWNER="$CFOPT_OWNER" \
    REPO="$CFOPT_REPO" \
    BRANCH="$CFOPT_BRANCH" \
    TARGET_PATH="${CFOPT_TARGET_PATH:-CTC_CD.csv}" \
    TEST_LOCATION_NAME="${CFOPT_TEST_LOCATION:-CD}" \
    FORCE=1 \
    CFOPT_GENERIC_REGIONAL="${CFOPT_GENERIC_REGIONAL:-1}" \
    CFOPT_NEARBY_MAX_LATENCY_MS="${CFOPT_NEARBY_MAX_LATENCY_MS:-180}" \
    CFST_LOSS_RATE_LIMIT=0 \
    MIN_RECEIVED="${CFOPT_LATENCY_ATTEMPTS:-4}" \
    CFST_LATENCY_TEST_COUNT="${CFOPT_LATENCY_ATTEMPTS:-4}" \
    DOMAIN_CANDIDATE_ATTEMPTS="${CFOPT_LATENCY_ATTEMPTS:-4}" \
    CFST_THREADS=32 \
    TCP_PRECHECK_ENABLED=0 \
    BESTCF_PROBE_CONCURRENCY=1 \
    PROXYIP_BEST_WORKERS=24 \
    MAX_PARALLEL_CFST=1 \
    bash "$REPO_DIR/scripts/linux/invoke-cfopt-auto-push-linux.sh"
