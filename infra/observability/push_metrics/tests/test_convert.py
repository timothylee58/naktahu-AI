"""Offline tests for Prometheus exposition → remote-write conversion."""

from __future__ import annotations

import unittest

from convert import exposition_to_samples, samples_to_metric_items

SAMPLE_EXPOSITION = """\
# HELP naktahu_http_requests_total Total HTTP requests
# TYPE naktahu_http_requests_total counter
naktahu_http_requests_total{method="GET",route="/health",status_code="200"} 42
# HELP naktahu_provider_fallback_total Claude fallback invocations
# TYPE naktahu_provider_fallback_total counter
naktahu_provider_fallback_total 3
# HELP naktahu_circuit_breaker_state Circuit breaker state
# TYPE naktahu_circuit_breaker_state gauge
naktahu_circuit_breaker_state{provider="ilmu"} 0
"""


class ExpositionConvertTest(unittest.TestCase):
    def test_adds_job_and_instance_labels(self) -> None:
        samples = exposition_to_samples(
            SAMPLE_EXPOSITION,
            job="naktahu-api",
            instance="naktahu-api-sg.onrender.com",
        )
        names = {s.name for s in samples}
        self.assertIn("naktahu_http_requests_total", names)
        self.assertIn("up", names)

        http = next(s for s in samples if s.name == "naktahu_http_requests_total")
        self.assertEqual(http.labels["job"], "naktahu-api")
        self.assertEqual(http.labels["instance"], "naktahu-api-sg.onrender.com")
        self.assertEqual(http.labels["status_code"], "200")
        self.assertEqual(http.value, 42.0)

        up = next(s for s in samples if s.name == "up")
        self.assertEqual(up.value, 1.0)
        self.assertEqual(up.labels["job"], "naktahu-api")

    def test_metric_items_shape(self) -> None:
        samples = exposition_to_samples(
            SAMPLE_EXPOSITION,
            job="naktahu-api",
            instance="naktahu-api-sg.onrender.com",
        )
        items = samples_to_metric_items(samples, timestamp_ms=1_700_000_000_000)
        self.assertGreaterEqual(len(items), 4)
        first = items[0]
        self.assertIn("__name__", first["metric"])
        self.assertEqual(first["timestamps"], [1_700_000_000_000])


if __name__ == "__main__":
    unittest.main()