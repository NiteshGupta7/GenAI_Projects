from __future__ import annotations

import json
from typing import Any


def recheck_nps_numbers(rows: list[dict[str, Any]] | str) -> dict[str, Any]:
    if isinstance(rows, str):
        rows = json.loads(rows)
    total_rows = len(rows)
    valid_rows = sum(1 for row in rows if row.get("score") is not None)
    return {
        "agent": "fact_check_agent",
        "total_rows_seen": total_rows,
        "valid_rows_count": valid_rows,
        "skipped_rows_count": total_rows - valid_rows,
        "status": "passed" if valid_rows > 0 else "failed",
    }
