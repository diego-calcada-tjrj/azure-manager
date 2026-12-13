import json
import subprocess
import unittest
from unittest.mock import patch

from azure_planner.config import AppError
from azure_planner.holidays import FERIADOS_API_URL, _http_error_message, holidays_for_period


def curl_response(payload, status=200, returncode=0, stderr=""):
    return subprocess.CompletedProcess(
        args=["curl"],
        returncode=returncode,
        stdout=f"{json.dumps(payload)}\n{status:03d}",
        stderr=stderr,
    )


class HolidaySuggestionTests(unittest.TestCase):
    def test_uses_exact_curl_url_and_api_key_header(self):
        response = {"feriados": [
            {"data": "25/12/2026", "nome": "Natal"},
            {"data": "01/01/2026", "nome": "Ano Novo"},
        ]}
        with patch("azure_planner.holidays.shutil.which", return_value="/usr/bin/curl"), patch(
            "azure_planner.holidays.subprocess.run",
            return_value=curl_response(response),
        ) as run_curl:
            holidays = holidays_for_period(
                {"feriados_api_token": "example-secret"}, "2026-12-20", "2026-12-31"
            )

        self.assertEqual(holidays, [{"date": "2026-12-25", "name": "Natal"}])
        self.assertEqual(run_curl.call_count, 1)
        args = run_curl.call_args_list[0].args[0]
        request_config = run_curl.call_args_list[0].kwargs["input"]
        self.assertIn(FERIADOS_API_URL, request_config)
        self.assertEqual(FERIADOS_API_URL, "https://feriadosapi.com/api/v1/feriados/cidade/3550308?ano=2026")
        self.assertIn('header = "X-API-Key: example-secret"', request_config)
        self.assertNotIn("example-secret", args)
        self.assertNotIn("Authorization", request_config)

    def test_requires_token_without_starting_curl(self):
        with patch("azure_planner.holidays.subprocess.run") as run_curl:
            with self.assertRaisesRegex(AppError, "Configure o token"):
                holidays_for_period({}, "2027-02-01", "2027-02-28")
        run_curl.assert_not_called()

    def test_network_error_does_not_include_token(self):
        with patch("azure_planner.holidays.shutil.which", return_value="/usr/bin/curl"), patch(
            "azure_planner.holidays.subprocess.run",
            return_value=subprocess.CompletedProcess(["curl"], 6, "\n000", "Could not resolve host"),
        ):
            with self.assertRaises(AppError) as raised:
                holidays_for_period({"feriados_api_token": "secret-token"}, "2027-02-01", "2027-02-28")
        self.assertNotIn("secret-token", str(raised.exception))

    def test_cloudflare_signature_block_is_non_retryable_and_actionable(self):
        error = _http_error_message(403, {"error_code": "1010", "error_name": "browser_signature_banned"})
        self.assertFalse(error.retryable)
        self.assertIn("Cloudflare 1010", str(error))

    def test_rate_limit_is_retryable(self):
        error = _http_error_message(429, {})
        self.assertTrue(error.retryable)


if __name__ == "__main__":
    unittest.main()
