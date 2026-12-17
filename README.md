# NPS Analyst Multi-Agent Project

This project builds a local-first, API-ready multi-agent NPS analyst that reads a customer survey CSV, calculates NPS, identifies churn-risk patterns, flags mismatches, and prioritizes callback candidates.

## Project structure

- `app.py` — FastAPI application entrypoint
- `lambda_handler.py` — Lambda adapter for AWS deployment
- `Dockerfile` — container definition for SAM/Lambda builds
- `deploy.sh` — deploy to AWS
- `cleanup.sh` — delete deployed stack
- `nps_analyst/`
  - `core.py` — NPS and report logic
  - `config.py` — thresholds and assumptions
  - `langsmith_logging.py` — LangSmith logging wrapper
  - `agents/` — specialist agents and orchestrator
  - `tools/` — reusable analysis tools
  - `main.py` — local CLI entrypoint
- `data/` — source survey CSV
- `tests/` — validation tests

## Agents

- `orchestrator_agent` — aggregates results into one final report
- `nps_agent` — calculates NPS and segment counts
- `theme_agent` — identifies top issue themes from comments
- `revenue_risk_agent` — evaluates revenue at risk using annual revenue and churn assumptions
- `fact_check_agent` — validates row quality and skip counts

## Tools

- `survey_tools.py` — overview and segment summaries
- `theme_tools.py` — extract themes from comments
- `revenue_tools.py` — compute revenue-at-risk

## Run locally

```bash
python app.py
```

or:

```bash
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

## Run analysis

```bash
curl -X POST http://localhost:8000/analyze \
  -H 'Content-Type: application/json' \
  -d '{"data_path":"data/nps_survey.csv"}'
```

## Deploy to AWS

```bash
./deploy.sh
```

## Cleanup

```bash
./cleanup.sh
```
