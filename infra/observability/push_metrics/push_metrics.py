"""Fetch NakTahu /metrics and push to Grafana Cloud via Prometheus remote_write."""

from __future__ import annotations

import argparse
import logging
import sys
import time

import httpx
from prometheus_remote_writer import MetricItem, RemoteWriter

from convert import exposition_to_samples, samples_to_metric_items

logger = logging.getLogger(__name__)

DEFAULT_METRICS_URL = "https://naktahu-api-sg.onrender.com/metrics"
DEFAULT_REMOTE_WRITE_URL = (
    "https://prometheus-prod-37-prod-ap-southeast-1.grafana.net/api/prom/push"
)
DEFAULT_JOB = "naktahu-api"
DEFAULT_INSTANCE = "naktahu-api-sg.onrender.com"


def fetch_exposition(
    client: httpx.Client,
    url: str,
    bearer_token: str,
    *,
    max_attempts: int = 6,
    backoff_seconds: float = 10.0,
) -> str:
    """GET /metrics with retries for Render cold starts and transient errors."""
    headers = {"Authorization": f"Bearer {bearer_token}"}
    last_error: str | None = None

    for attempt in range(1, max_attempts + 1):
        try:
            response = client.get(url, headers=headers)
        except httpx.HTTPError as exc:
            last_error = f"request failed: {exc!s}"
            logger.warning("metrics fetch attempt %s/%s: %s", attempt, max_attempts, last_error)
        else:
            if response.status_code == 401:
                raise RuntimeError("metrics fetch returned 401 — check METRICS_AUTH_TOKEN")
            if response.status_code == 403:
                raise RuntimeError("metrics fetch returned 403 — metrics endpoint refused the token")
            if 200 <= response.status_code < 300:
                return response.text
            if response.status_code in {502, 503, 504} or response.status_code == 429:
                last_error = f"HTTP {response.status_code}"
                logger.warning(
                    "metrics fetch attempt %s/%s: %s (body len %s)",
                    attempt,
                    max_attempts,
                    last_error,
                    len(response.content),
                )
            else:
                raise RuntimeError(
                    f"metrics fetch failed with HTTP {response.status_code}: "
                    f"{response.text[:200]!r}"
                )

        if attempt < max_attempts:
            sleep_for = backoff_seconds * attempt
            logger.info("sleeping %.0fs before retry", sleep_for)
            time.sleep(sleep_for)

    raise RuntimeError(f"metrics fetch failed after {max_attempts} attempts: {last_error}")


def push_samples(
    writer: RemoteWriter,
    samples: list,
    timestamp_ms: int,
) -> None:
    raw_items = samples_to_metric_items(samples, timestamp_ms)
    metric_items = [
        MetricItem(
            metric=item["metric"],  # type: ignore[arg-type]
            values=item["values"],  # type: ignore[arg-type]
            timestamps=item["timestamps"],  # type: ignore[arg-type]
        )
        for item in raw_items
    ]
    result = writer.send(metric_items)
    response = result.last_response
    if response is None or response.status_code // 100 != 2:
        status = getattr(response, "status_code", None)
        body_preview = (response.text[:200] if response is not None else "") or ""
        raise RuntimeError(
            f"remote_write failed: http_status={status} "
            f"series_sent={result.series_sent} body={body_preview!r}"
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metrics-url", default=DEFAULT_METRICS_URL)
    parser.add_argument("--remote-write-url", default=DEFAULT_REMOTE_WRITE_URL)
    parser.add_argument("--grafana-username", default="3102246")
    parser.add_argument("--job", default=DEFAULT_JOB)
    parser.add_argument("--instance", default=DEFAULT_INSTANCE)
    parser.add_argument("--timeout-seconds", type=float, default=120.0)
    parser.add_argument("--log-level", default="INFO")
    args = parser.parse_args(argv)

    logging.basicConfig(level=getattr(logging, args.log_level.upper(), logging.INFO))

    metrics_token = _env_required("METRICS_AUTH_TOKEN")
    push_token = _env_required("GRAFANA_PUSH_TOKEN")

    timeout = httpx.Timeout(args.timeout_seconds, connect=30.0)
    with httpx.Client(timeout=timeout, follow_redirects=True) as client:
        exposition = fetch_exposition(client, args.metrics_url, metrics_token)

    timestamp_ms = int(time.time() * 1000)
    samples = exposition_to_samples(
        exposition,
        job=args.job,
        instance=args.instance,
    )
    logger.info("parsed %s series from exposition", len(samples))

    writer = RemoteWriter(
        url=args.remote_write_url,
        auth={"username": args.grafana_username, "password": push_token},
        timeout=(30.0, args.timeout_seconds),
        retries=3,
    )
    try:
        push_samples(writer, samples, timestamp_ms)
    finally:
        writer.close()

    logger.info("push complete (%s series @ %s)", len(samples), timestamp_ms)
    return 0


def _env_required(name: str) -> str:
    import os

    value = os.environ.get(name, "").strip()
    if not value:
        print(f"Missing required environment variable: {name}", file=sys.stderr)
        raise SystemExit(2)
    return value


if __name__ == "__main__":
    raise SystemExit(main())