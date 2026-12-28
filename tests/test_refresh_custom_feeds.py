import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/openwrt/refresh_custom_feeds.py"
spec = importlib.util.spec_from_file_location("refresh_feeds", SCRIPT)
feeds = importlib.util.module_from_spec(spec)
spec.loader.exec_module(feeds)


class CustomFeedTests(unittest.TestCase):
    def test_rotation_is_reproducible_and_covers_the_list(self):
        names = [f"{i}.example.org" for i in range(426)]
        batches = [feeds.rotate(names, 64, i) for i in range(7)]
        self.assertEqual(batches[0], feeds.rotate(reversed(names), 64, 0))
        self.assertEqual(set().union(*batches), set(names))

    def test_vvhan_rejects_empty_stale_and_nonpublic_addresses(self):
        body = {"data": {"updatedAt": "2026-12-28T17:00:00+08:00", "items": []}}
        now = feeds.datetime.fromisoformat(body["data"]["updatedAt"]).timestamp()
        self.assertEqual(feeds.vvhan_ips(json.dumps(body), now), [])
        body["data"]["items"] = [
            {"ip": "1.1.1.1", "loss": 0},
            {"ip": "127.0.0.1", "loss": 0},
            {"ip": "8.8.8.8", "loss": 1},
        ]
        self.assertEqual(feeds.vvhan_ips(json.dumps(body), now), ["1.1.1.1"])
        self.assertEqual(feeds.vvhan_ips(json.dumps(body), now + 7201), [])

    def test_refetch_does_not_change_previous_probe_time(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(
            feeds, "fetch", return_value=""
        ), patch.object(feeds, "measure", return_value=None) as probe:
            path = Path(folder) / feeds.NAME
            now = int(feeds.time.time())
            old = dict(timestamp=now - 300, rows=[dict(server="1.1.1.1", port=443)])
            feeds.atomic(path, dict(ips=old, domains=old, status={}))
            feeds.produce(path)
            probe.assert_not_called()
            self.assertEqual(json.loads(path.read_text())["ips"], old)
            with patch.object(feeds.time, "time", return_value=now + 10800):
                feeds.produce(path)
            self.assertTrue(probe.called)
            self.assertEqual(json.loads(path.read_text())["ips"], old)

    def test_consumer_does_not_clobber_fresh_data(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            now = int(feeds.time.time())
            data = dict(
                generated=now,
                status={},
                ips=dict(
                    timestamp=now, rows=[dict(server="1.1.1.1", port=443, region="SIN")]
                ),
            )
            feeds.install(data, root, now)
            path = root / "custom-ip-candidates.json"
            good = path.read_bytes()
            data["ips"]["timestamp"] -= 1
            data["ips"]["rows"][0]["server"] = "8.8.8.8"
            feeds.install(data, root, now)
            self.assertEqual(path.read_bytes(), good)
            data["ips"]["timestamp"] = now + 1
            data["ips"]["rows"][0]["server"] = "192.168.0.1"
            with self.assertRaises(ValueError):
                feeds.install(data, root, now + 1)
            self.assertEqual(path.read_bytes(), good)
