#!/bin/sh
# Refresh public candidate feeds on the NAS host.
set -eu
data_dir="${1:?data directory required}"
umask 077
refresh() {
    name="$1"
    url="$2"
    temp="$(mktemp "$data_dir/.public-custom-$name.XXXXXX")"
    if curl -fsSL --connect-timeout 8 --max-time 20 -A CFOpt-candidate-pool/1.0 "$url" -o "$temp" &&
        python3 - "$name" "$temp" <<'PY'
import ipaddress
import json
import sys
from pathlib import Path

name, path = sys.argv[1:]
text = Path(path).read_text(encoding="utf-8-sig")
if name == "vvhan":
    values = [row["ip"] for row in json.loads(text)["data"]["items"] if row.get("loss") == 0]
else:
    values = [line.split("#", 1)[0].strip().rsplit(":", 1)[0]
              for line in text.splitlines() if line.split("#", 1)[0].strip().endswith(":443")]
for value in values:
    try:
        address = ipaddress.IPv4Address(value)
    except ValueError:
        continue
    if address.is_global and not address.is_multicast:
        sys.exit(0)
sys.exit(1)
PY
    then
        mv -f "$temp" "$data_dir/public-custom-$name.txt"
    else
        rm -f "$temp"
        return 1
    fi
}
refresh vvhan 'https://api.4ce.cn/api/bestCFIP' || echo 'VVHan refresh failed' >&2
refresh cleanip 'https://cleanip.io/api/cf-best-ip?format=txt' || echo 'CleanIP refresh failed' >&2
