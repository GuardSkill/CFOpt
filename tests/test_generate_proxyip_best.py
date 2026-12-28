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
    def test_token_only_sent_to_exact_https_checker_without_redirects(self):
        endpoint = "https://private.example/check"
        with mock.patch.dict(MODULE.os.environ, {
            "PROXYIP_BEST_AUTH_URL": endpoint, "PROXYIP_BEST_AUTH_TOKEN": "test-key",
        }), mock.patch.object(MODULE, "direct_urlopen", side_effect=OSError) as opener:
            for url in (endpoint, "https://backup.example/check", endpoint + "/other"):
                MODULE.check_one("example.org", 1, url)
                request = opener.call_args.args[0]
                expected = "Bearer test-key" if url == endpoint else None
                self.assertEqual(request.get_header("Authorization"), expected)
                self.assertNotIn("Authorization", request.headers)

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

    def test_snippets_error_is_not_a_candidate_failure(self):
        with mock.patch.object(MODULE, "direct_urlopen") as opener:
            response = opener.return_value.__enter__.return_value
            response.status = 200
            response.read.return_value = (
                b'{"success":false,"probe_results":{"ipv4":{"ok":false,'
                b'"error":"connect() is not available in Snippets"}}}'
            )
            with self.assertRaises(MODULE.CheckerUnavailable):
                MODULE.check_one("example.org", 1, MODULE.DEFAULT_CHECKER_URL)

    def run_generation(self, results, *extra):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "proxyip-best.txt"
            output.write_text("old#SG\nold2#HK\n", encoding="utf-8")
            argv = ["generate", "--source", str(output), "--fallback-source", str(output),
                    "--output", str(output), "--countries", "SG,HK", "--backup-checker-url", "", *extra]
            with mock.patch.object(sys, "argv", argv), mock.patch.object(
                MODULE, "rank_pool", side_effect=results
            ) as rank:
                try:
                    MODULE.main()
                except RuntimeError:
                    self.assertEqual(output.read_text(encoding="utf-8"), "old#SG\nold2#HK\n")
                    raise
            return output.read_text(encoding="utf-8"), rank.call_args_list

    def test_empty_country_retains_previous_entries(self):
        output, _ = self.run_generation([([], 5, 5), (["fresh"], 2, 2)])
        self.assertEqual(output, "old#SG\nfresh#HK\n")

    def test_outage_skips_primary_for_remaining_countries(self):
        output, calls = self.run_generation(
            [MODULE.CheckerUnavailable(), (["one"], 1, 1), (["two"], 1, 1)],
            "--backup-checker-url", "https://backup.example/check",
        )
        self.assertEqual(output, "one#SG\ntwo#HK\n")
        self.assertEqual([call.args[4] for call in calls], [
            MODULE.DEFAULT_CHECKER_URL, "https://backup.example/check", "https://backup.example/check"
        ])

    def test_all_retained_or_too_few_never_replaces_output(self):
        for responses in (0, 5):
            with self.assertRaisesRegex(RuntimeError, "fresh=0"):
                self.run_generation([([], 5, responses)] * 2)
        with self.assertRaisesRegex(RuntimeError, "minimum=10"):
            self.run_generation([(["new"], 1, 1)] * 2, "--min-entries", "10")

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
