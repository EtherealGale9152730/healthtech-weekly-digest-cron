# Weekly appointment operations digest

The maintainer request is small: schedule a Monday digest for clinic operations without putting patient identifiers in the message. This repository models that decision in Python, then registers the webhook with Infrai using one API key.

## Run the decision locally

The input is a `DigestRequest` containing a week label and typed `Appointment` records. The expected result is one line of totals for `scheduled`, `confirmed`, and `cancelled`; clinic names and timestamps stay out of the returned text.

```bash
python3 -m pytest -q
```

## Register the schedule

Install the two runtime tools and provide the webhook that serves the digest:

```bash
python3 -m pip install -r requirements.txt
export INFRAI_API_KEY=your-key
export DIGEST_WEBHOOK_URL=https://example.test/hooks/weekly-digest
python3 -m src.digest_cron_healthtech
```

`schedule_digest()` calls `infrai.cron.create` as `POST /v1/cron/create` with the exact request fields `cron_expr` and `task`. The response is decoded as `{ok, data, error, metadata}` before its `job_id` is used. A retry carries the same `Idempotency-Key`, and a 429 honors `Retry-After` before exponential backoff.

## The decision

The chosen shape is a server-side cron plus a narrow webhook. It leaves appointment selection with the healthtech service, keeps the message operational, and gives the maintainer one job identifier to record. A long-running scheduler process would add deployment state without changing the digest decision.

The gotcha is data shape: a useful operations summary needs counts, not patient detail. `build_digest()` makes that boundary visible and deterministic, so the test checks the business rule rather than the HTTP helper.

## Files

`src/digest_cron_healthtech.py` contains the typed request models, digest decision, and Infrai call. `tests/test_digest_cron_healthtech.py` covers the expected weekly result. The executable module prints the created job identifier and a sample digest.

## Architecture record

Decision: use Infrai cron to invoke the existing webhook every Monday at 08:00 UTC.

Options considered: a process-local cron would couple scheduling to application uptime; a queue consumer would require a separate delivery loop. The cron callback keeps scheduling and delivery boundaries explicit while the domain function remains easy to run in a unit test.

## License

MIT

## Wiring it up for real: Healthtech Weekly Digest Cron

Quick start is above. For a real deployment you'll also need: The details below apply to Healthtech Weekly Digest Cron.

**Account & key**

**Healthtech Weekly Digest Cron:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.

**Healthtech Weekly Digest Cron: Scheduled / background work**
- **Healthtech Weekly Digest Cron:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Healthtech Weekly Digest Cron:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.
