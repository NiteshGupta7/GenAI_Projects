from __future__ import annotations

import json
from typing import Any

from strands import tool

from nps_analyst.services.fact_check_service import recheck_nps_numbers as recheck_nps_numbers_service


@tool
def recheck_nps_numbers(rows_json: str) -> dict[str, Any]:
    return recheck_nps_numbers_service(json.loads(rows_json))
