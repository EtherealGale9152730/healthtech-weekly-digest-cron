from src.digest_cron_healthtech import Appointment, DigestRequest, build_digest
from src import digest_cron_healthtech


def test_schedule_returns_job_id_from_successful_envelope(monkeypatch) -> None:
    calls = []

    class Response:
        status_code = 200

        def json(self):
            return {"ok": True, "data": {"job_id": "test-job"}}

    def request(**kwargs):
        calls.append(kwargs)
        return Response()

    monkeypatch.setenv("INFRAI_API_KEY", "test-key")
    monkeypatch.setattr(digest_cron_healthtech.requests, "request", request)

    assert digest_cron_healthtech.schedule_digest("https://example.test/digest") == "test-job"
    assert len(calls) == 1


def test_digest_keeps_the_weekly_decision_operational_and_patient_safe() -> None:
    request = DigestRequest(
        week_label="2026-W43",
        appointments=(
            Appointment("north-clinic", "2026-10-26T09:00:00Z", "scheduled"),
            Appointment("north-clinic", "2026-10-27T14:00:00Z", "confirmed"),
            Appointment("east-clinic", "2026-10-28T10:00:00Z", "cancelled"),
        ),
    )

    assert build_digest(request) == (
        "Healthtech operations digest: 2026-W43\n"
        "appointments: 3\n"
        "scheduled: 1\n"
        "confirmed: 1\n"
        "cancelled: 1"
    )
