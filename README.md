# Sähkövahti

[![CI](https://github.com/onniytikka/sahkovahti/actions/workflows/ci.yml/badge.svg)](https://github.com/onniytikka/sahkovahti/actions/workflows/ci.yml)

A small backend service for Finnish spot electricity prices. It fetches the hourly
Nord Pool day-ahead prices for Finland, stores them in PostgreSQL, and answers practical
questions through a REST API, such as *"when are the cheapest three hours to charge
the car tomorrow?"*

> Status: work in progress. Price ingestion (`flask ingest`), `GET /prices` and
> `GET /cheapest` work end to end; metrics and the AI endpoint are next.

## Stack

| Layer | Choice |
| --- | --- |
| API | Python 3.12, Flask (application factory + blueprints) |
| Database | PostgreSQL 16 via SQLAlchemy |
| Data source | [Elering open data API](https://dashboard.elering.ee/v3/api-docs) (Nord Pool prices, no API key) |
| Tests | pytest (SQLite locally, real PostgreSQL in CI) |
| Packaging | Docker, Docker Compose |
| CI | GitHub Actions: lint (ruff), tests, Docker build |

## Run it

With Docker:

```bash
docker compose up --build -d
docker compose logs ingest                       # prices are fetched at start, then hourly
curl http://localhost:8000/health
```

To fetch prices immediately without waiting for the next hourly run, use
`docker compose exec api flask --app app ingest`.

## API

| Endpoint | Answers |
| --- | --- |
| `GET /health` | Is the service and its database up? |
| `GET /prices?date=YYYY-MM-DD` | All prices for one Finnish calendar day (default today) |
| `GET /cheapest?hours=3&date=YYYY-MM-DD` | Cheapest consecutive 3 hours of that day |

```bash
curl "http://localhost:8000/cheapest?hours=3&date=2026-11-27"
```

```json
{
  "area": "fi",
  "date": "2026-11-27",
  "hours": 3,
  "starts_at": "2026-11-26T23:15:00+00:00",
  "ends_at": "2026-11-27T02:15:00+00:00",
  "average_eur_mwh": 117.61,
  "average_c_kwh": 11.761,
  "prices": ["... the 12 quarter-hour prices in the window ..."]
}
```

Times are UTC. Prices are VAT-free spot prices. A day without enough stored prices
returns 404 (tomorrow's prices are published around 14:00 Finnish time).

Locally for development:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

## Project structure

```
app/
  __init__.py        application factory
  config.py          settings from environment variables
  extensions.py      SQLAlchemy instance
  models.py          Price table (unique per area + hour)
  api/routes.py      HTTP endpoints
  ingest/elering.py  fetching and storing prices from Elering
  ingest/cli.py      `flask ingest` command (today + tomorrow, Finnish time)
  services/          business logic, e.g. cheapest time window
tests/               pytest tests
.github/workflows/   CI pipeline
```

## Roadmap

- [x] Project skeleton, `/health`, tests, Docker Compose, CI
- [x] Fetch and store prices from Elering, without duplicates (`flask ingest`)
- [x] Scheduled ingest: an `ingest` service in Docker Compose runs it hourly
- [x] `GET /prices?date=` and `GET /cheapest?hours=`
- [ ] Prometheus metrics at `/metrics`
- [ ] `POST /ask`: an AI agent that answers questions using the API as its tools

## How this was built

Developed with AI-assisted tooling (Claude). I designed the scope, reviewed and ran every
change, and can explain each part of the code.

## License

MIT, see [LICENSE](LICENSE).
