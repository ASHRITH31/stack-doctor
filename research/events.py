"""One line of structured evidence per application event."""

import json
from datetime import datetime, timezone
from time import perf_counter_ns

HOST = "127.0.0.1"


def record(role: str, event: str, request_id: str, **fields: int | float) -> None:
    """Timestamp locally and flush each event before the next step."""
    print(json.dumps({
        "time_utc": datetime.now(timezone.utc).isoformat(timespec="microseconds"),
        "role": role,
        "event": event,
        "request_id": request_id,
        **fields,
    }), flush=True)


def elapsed_ms(start_ns: int) -> float:
    return round((perf_counter_ns() - start_ns) / 1_000_000, 6)
