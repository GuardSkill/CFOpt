import importlib.util
import json
import pathlib
import unittest
from unittest.mock import patch


SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "generic_candidate_pool.py"
spec = importlib.util.spec_from_file_location("generic_candidate_pool", SCRIPT)
pool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pool)


class GenericCandidatePoolTests(unittest.TestCase):
    def test_retired_source_is_not_requested(self):
        self.assertNotIn("cm", pool.SOURCES)
        self.assertIn("vvhan", pool.SOURCES)

    def test_cleanip_and_vvhan_feed_formats(self):
        text = "104.18.35.36:443#CleanIP | 43ms\n104.18.35.36:443\n127.0.0.1:443\n[::1]:443\n1.1.1.1:80"
        self.assertEqual(pool.sampled_ips("cleanip", text, 10, 1), ["104.18.35.36"])
        data = {"data": {"items": [{"ip": "172.64.229.79", "loss": 0},
                                   {"ip": "104.18.35.36", "loss": 1},
                                   {"ip": "2001:db8::1", "loss": 0}]}}
        self.assertEqual(pool.sampled_ips("vvhan", json.dumps(data), 10, 1), ["172.64.229.79"])

    def test_asn_prefixes_are_bounded_and_rotated(self):
        content = json.dumps({"data": {"prefixes": [
            {"prefix": "104.16.0.0/24"}, {"prefix": "104.17.0.0/24"},
            {"prefix": "104.18.0.0/24"}, {"prefix": "2001:db8::/32"},
            {"prefix": "127.0.0.0/8"},
        ]}})
        self.assertEqual(pool.sampled_ips("as13335", content, 2, 1), ["104.16.0.2", "104.17.0.2"])
        self.assertNotEqual(pool.sampled_ips("as13335", content, 2, 2), pool.sampled_ips("as13335", content, 2, 1))

    def test_tcp_top_is_per_source_and_port_without_country(self):
        with patch.object(pool, "fetch", return_value="104.17.63.208:443\n198.41.208.237:443"), patch.object(
            pool, "tcp_latency", side_effect=lambda ip, port, timeout: 1 if ip == "198.41.208.237" else 10
        ):
            rows = pool.select_candidates(["cleanip"], [443, 2053], 10, 1, 0.1, 2, 1)
        self.assertEqual(rows, [
            ("198.41.208.237", 443, "generic-cleanip"),
            ("198.41.208.237", 2053, "generic-cleanip"),
        ])


if __name__ == "__main__":
    unittest.main()
