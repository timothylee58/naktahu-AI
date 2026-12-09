# Observability — Grafana Cloud (hosted) + optional local Prometheus/Grafana

The API exposes Prometheus metrics at `GET /metrics` (also `/api/v1/metrics`),
defined in `apps/api/app/core/prometheus_metrics.py` and served by
`apps/api/app/routers/metrics.py`. Production observability runs on the
**Grafana Cloud free tier** (stack `timothylee58`, https://timothylee58.grafana.net).
The API itself runs on Render (`https://naktahu-api-sg.onrender.com`).

## Grafana Cloud setup (push model)

| Piece | Where |
|---|---|
| Prometheus datasource | built-in `grafanacloud-prom` (uid `grafanacloud-prom`) |
| Dashboard | folder **naktahu** → "NakTahu — API overview" (uid `naktahu-overview`), JSON in `grafana/dashboards/naktahu-overview.json` |
| Alert rules | folder **naktahu**, group `naktahu-alerts` (same queries as `grafana/provisioning/alerting/rules.yml`) |
| Ingestion | **GitHub Actions** workflow `.github/workflows/push-metrics.yml` — `remote_write` every ~20 minutes |

### Why push instead of Grafana Metrics Endpoint scrape

Render's free plan sleeps the API after ~15 minutes idle. A hosted scrape job
must wake the service on every poll; Grafana Cloud's shortest scrape interval is
**2 minutes**, which keeps the instance awake 24/7 and burns the shared **750
instance-hour** monthly allowance.

The push workflow wakes the API only when it runs (~3 times per hour), fetches
`/metrics` once (with retries for cold start), and `remote_write`s to Grafana
Cloud Prometheus. Graphs are intentionally **coarse and gappy** — that is
expected, not a sign of failure.

### Repository secrets (GitHub → Settings → Secrets)

| Secret | Used by |
|---|---|
| `METRICS_AUTH_TOKEN` | Same bearer token as on the Render API (`Authorization: Bearer …` for `/metrics`) |
| `GRAFANA_PUSH_TOKEN` | Grafana Cloud access-policy token with metrics **write** scope |

The workflow user id `3102246` is configured in the workflow file (not secret).
Remote-write URL:
`https://prometheus-prod-37-prod-ap-southeast-1.grafana.net/api/prom/push`.

Every pushed series carries `job="naktahu-api"` and
`instance="naktahu-api-sg.onrender.com"` so dashboards and alerts match a
normal scrape target. Verify with `up{job="naktahu-api"}` or
`naktahu_http_requests_total{job="naktahu-api"}` in Explore.

Manual run: **Actions → Push metrics to Grafana Cloud → Run workflow**.

Conversion logic and offline unit tests live in `push_metrics/`.

### `/metrics` authentication

`/metrics` fails closed to 401 unless the request carries
`Authorization: Bearer <METRICS_AUTH_TOKEN>`. Set `METRICS_AUTH_TOKEN` on the
Render service. Never commit the token.

### PromQL windows

Dashboard panels and alert rules in this repo use **`[1h]`** `rate()` / histogram
windows so queries work with ~20-minute sample spacing. Do not use `[5m]` on the
hosted dashboard — those ranges stay empty between pushes.

### Alert notifications

Rules evaluate on their own but notify nobody until a contact point is
attached (Alerting → Contact points, then a notification policy for the
`naktahu` folder or `severity` labels).

If you previously created a Grafana Cloud **Metrics Endpoint** scrape job for
this API, **disable or delete it** after the push workflow is working — running
both defeats the purpose.

## Optional: local / self-hosted setup

The Docker files in this directory still work for a laptop-only Prometheus +
Grafana stack (`docker compose`):

```
infra/observability/
├── prometheus/
│   ├── Dockerfile
│   ├── docker-entrypoint.sh
│   └── prometheus.yml.template   # HTTPS scrape of Render /metrics
├── push_metrics/                 # GitHub Actions push script + tests
└── grafana/
    ├── Dockerfile
    ├── dashboards/naktahu-overview.json
    └── provisioning/             # datasource uid `prometheus`, 3 alert rules
```

Notes for the self-hosted variant:

- `prometheus.yml.template` targets `https://naktahu-api-sg.onrender.com/metrics`
  with bearer auth substituted at container start.
- Set `METRICS_AUTH_TOKEN` on both the API and the Prometheus container (same
  value); never commit it.
- Set the Grafana admin password through `GF_SECURITY_ADMIN_PASSWORD`.
- Local provisioning uses datasource uid `prometheus`; Grafana Cloud uses
  `grafanacloud-prom` on the live dashboard import.