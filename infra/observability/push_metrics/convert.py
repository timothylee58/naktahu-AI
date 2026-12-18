"""Convert Prometheus text exposition into remote-write samples."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from prometheus_client.parser import text_string_to_metric_families


@dataclass(frozen=True)
class TimeSeriesSample:
    """One labelled value ready for Prometheus remote write."""

    name: str
    labels: dict[str, str]
    value: float


def exposition_to_samples(
    exposition: str,
    *,
    job: str,
    instance: str,
    include_up: bool = True,
) -> list[TimeSeriesSample]:
    """Parse exposition text and attach scrape-style job/instance labels."""
    samples: list[TimeSeriesSample] = []

    for family in text_string_to_metric_families(exposition):
        for sample in family.samples:
            labels = {k: v for k, v in sample.labels.items()}
            labels["job"] = job
            labels["instance"] = instance
            metric_name = sample.name or family.name
            labels["__name__"] = metric_name
            samples.append(
                TimeSeriesSample(name=metric_name, labels=labels, value=float(sample.value))
            )

    if include_up:
        samples.append(
            TimeSeriesSample(
                name="up",
                labels={"__name__": "up", "job": job, "instance": instance},
                value=1.0,
            )
        )

    return samples


def samples_to_metric_items(
    samples: Iterable[TimeSeriesSample],
    timestamp_ms: int,
) -> list[dict[str, object]]:
    """Shape samples for prometheus_remote_writer.MetricItem (plain dicts for tests)."""
    items: list[dict[str, object]] = []
    for sample in samples:
        items.append(
            {
                "metric": dict(sample.labels),
                "values": [sample.value],
                "timestamps": [timestamp_ms],
            }
        )
    return items