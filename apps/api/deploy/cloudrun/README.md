# Cloud Run deploy (apps/api)

Runs the existing `apps/api/Dockerfile` unchanged. The API currently runs on Render (`naktahu-api-sg`); Render keeps its settings while the service is suspended, so copy the values from there.

## One-time setup

1. Create a GCP project with billing enabled, then `gcloud auth login`.
2. Redis: if Render's `REDIS_URL` already points at Upstash, reuse it. Otherwise create an Upstash Redis database in a Singapore region and copy its `rediss://` URL.
3. Create `.env.cloudrun` in this folder (git-ignored) and fill it from the Render service's Environment tab:
   - Required (the script stops if any is blank): every name in `SECRET_VARS` and `PLAIN_VARS`.
   - Optional (blank ones are skipped with a note): every name in `OPTIONAL_SECRET_VARS` and `OPTIONAL_PLAIN_VARS`.
   - `CORS_ORIGINS` must include `https://naktahu.my` (and the Netlify deploy-preview origin if you use previews).
   - Compare against Render's list: a variable set on Render but named in neither list is not carried over.

## Deploy

```bash
cd apps/api/deploy/cloudrun
GCP_PROJECT=<project-id> ./deploy.sh
```

The script prints the `*.run.app` URL. Check `GET <url>/health`, then send one question to `POST <url>/api/v1/query` and confirm `text/event-stream` events arrive, before cutting over.

## Cutover checklist

1. `netlify.toml`: set `NEXT_PUBLIC_API_URL` to the `*.run.app` URL in both the production and deploy-preview contexts, then let Netlify redeploy the web app.
2. `apps/web/src/app/developer/page.tsx`: same URL as the default API base in the code examples.
3. If Stripe or HitPay webhooks are configured, point them at the new URL and set `PUBLIC_API_URL`.
4. Watch for a week, then delete the Render `naktahu-api-sg` service so it stops counting against the workspace's free hours.

## Behaviour differences to expect

- `MIN_INSTANCES=0` (default) scales to zero, so the first request after idle has a cold start. Set `MIN_INSTANCES=1` to avoid it; an idle instance costs far less than an active one, but not nothing.
- The LangGraph checkpointer uses `DATABASE_URL` (Supabase), so sessions survive across Cloud Run instances. If `DATABASE_URL` is unset it falls back to per-process memory and confirmations will break when more than one instance runs.
- Rate limiting and the query cache use Redis on every request. Check Upstash's current command limits against your traffic.

- `API_BACKEND_URL` and `SUPABASE_SECRET_KEY` are not read by anything in `apps/api`, so the script does not carry them over.
