"""Schedule a patient-safe weekly operations digest."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any, Mapping

import requests

BASE_URL = "https://api.infrai.cc"


class InfraiError(RuntimeError):
    """A business response returned by Infrai."""

    def __init__(self, code: str, detail: object, status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.status = status


@dataclass(frozen=True)
class Appointment:
    """Only operational fields belong in the digest."""

    clinic: str
    starts_at: str
    state: str


@dataclass(frozen=True)
class DigestRequest:
    week_label: str
    appointments: tuple[Appointment, ...]


def build_digest(request: DigestRequest) -> str:
    """Return a terse digest with no patient identifiers or clinical details."""
    states = {"scheduled": 0, "confirmed": 0, "cancelled": 0}
    for appointment in request.appointments:
        if appointment.state in states:
            states[appointment.state] += 1
    lines = [f"Healthtech operations digest: {request.week_label}"]
    lines.append(f"appointments: {len(request.appointments)}")
    lines.extend(f"{state}: {count}" for state, count in states.items())
    return "\n".join(lines)


def _call(path: str, body: Mapping[str, str], request_key: str) -> dict[str, Any]:
    key = os.environ["INFRAI_API_KEY"]
    headers = {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        "Idempotency-Key": request_key,
    }
    for attempt in range(4):
        response = requests.request(
            method="POST",
            url=f"{BASE_URL}{path}",
            json=dict(body),
            headers=headers,
            timeout=20,
        )
        envelope = response.json()
        if response.status_code == 429:
            retry_after = response.headers.get("Retry-After")
            delay = float(retry_after) if retry_after else 2**attempt
            time.sleep(delay)
            continue
        if not envelope.get("ok"):
            error = envelope.get("error") or {}
            raise InfraiError(
                str(error.get("code", "REQUEST_REJECTED")),
                error,
                response.status_code,
            )
        return envelope["data"]
    raise RuntimeError("cron request did not complete")


def schedule_digest(webhook_url: str) -> str:
    """Register the Monday digest and return Infrai's job identifier."""
    # The call-site idiom is infrai.cron.create; this local boundary keeps it typed.
    data = _call(
        "/v1/cron/create",
        {"cron_expr": "0 8 * * 1", "task": webhook_url},
        request_key="healthtech-weekly-digest",
    )
    return str(data["job_id"])


def main() -> None:
    webhook_url = os.environ["DIGEST_WEBHOOK_URL"]
    job_id = schedule_digest(webhook_url)
    sample = DigestRequest(
        week_label="2026-W43",
        appointments=(
            Appointment("north-clinic", "2026-10-26T09:00:00Z", "scheduled"),
            Appointment("north-clinic", "2026-10-27T14:00:00Z", "confirmed"),
        ),
    )
    print(json.dumps({"job_id": job_id, "digest": build_digest(sample)}))


if __name__ == "__main__":
    main()
