import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


SCRIPT = Path(__file__).parents[1] / "scripts" / "generate_proxyip_best.py"
SPEC = importlib.util.spec_from_file_location("generate_proxyip_best", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class GenerateProxyipBestTests(unittest.TestCase):
    def test_accepts_successful_worker_probe_with_real_exit_ip(self):
        payload = {
            "success": True,
            "responseTime": 37,
            "probe_results": {
                "ipv4": {"ok": True, "exit": {"ip": "203.0.113.8"}},
                "ipv6": {"ok": False, "exit": None},
            },
        }

        self.assertEqual(MODULE.parse_checker_result(payload), 37)

    def test_rejects_success_without_a_validated_exit(self):
        payload = {
            "success": True,
            "responseTime": 1,
            "probe_results": {"ipv4": {"ok": True, "exit": {"ip": "not-an-ip"}}},
        }

        self.assertIsNone(MODULE.parse_checker_result(payload))

    def test_checker_url_contains_candidate_and_stage_timeout(self):
        url = MODULE.checker_request_url("https://example.com/check?token=x", "[2001:db8::1]:443", 3)

        self.assertIn("token=x", url)
        self.assertIn("proxyip=%5B2001%3Adb8%3A%3A1%5D%3A443", url)
        self.assertIn("timeoutMs=3000", url)

    def test_rank_pool_uses_worker_latency_after_tcp_prefilter(self):
        addresses = ["slow.example:443", "fast.example:443"]

        def worker_result(address, _timeout, _checker_url):
            return (90 if address.startswith("slow") else 12, address, True)

        with mock.patch.object(MODULE, "prefilter_pool", return_value=addresses), mock.patch.object(
            MODULE, "check_one", side_effect=worker_result
        ):
            ranked, attempted, responses = MODULE.rank_pool(
                addresses, 1, 3, 2, "https://checker.example/check", 0.75, 5
            )

        self.assertEqual(ranked, ["fast.example:443"])
        self.assertEqual((attempted, responses), (2, 2))

    def test_main_retains_previous_country_when_checker_is_unavailable(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "proxyip-best.txt"
            argv = [
                "generate_proxyip_best.py",
                "--source",
                "fresh",
                "--fallback-source",
                "previous",
                "--output",
                str(output),
                "--countries",
                "SG",
                "--limit",
                "1",
            ]
            texts = {
                "fresh": "192.0.2.1:443#SG\n",
                "previous": "198.51.100.8:8443#SG\n",
            }
            with mock.patch.object(sys, "argv", argv), mock.patch.object(
                MODULE, "load_text", side_effect=lambda source: texts[source]
            ), mock.patch.object(MODULE, "rank_pool", return_value=([], 5, 0)):
                MODULE.main()

            self.assertEqual(output.read_text(encoding="utf-8"), "198.51.100.8:8443#SG\n")

    def test_main_preserves_output_when_required_fallback_is_missing(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "proxyip-best.txt"
            output.write_text("sentinel\n", encoding="utf-8")
            argv = [
                "generate_proxyip_best.py",
                "--source",
                "fresh",
                "--fallback-source",
                "previous",
                "--output",
                str(output),
                "--countries",
                "SG",
            ]
            texts = {"fresh": "192.0.2.1:443#SG\n", "previous": ""}
            with mock.patch.object(sys, "argv", argv), mock.patch.object(
                MODULE, "load_text", side_effect=lambda source: texts[source]
            ), mock.patch.object(MODULE, "rank_pool", return_value=([], 5, 0)):
                with self.assertRaises(RuntimeError):
                    MODULE.main()

            self.assertEqual(output.read_text(encoding="utf-8"), "sentinel\n")


if __name__ == "__main__":
    unittest.main()
