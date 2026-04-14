# amazon-taxes

Generic CLI tool that processes Amazon sales tax reports and generates per-state filing summaries. Supports manual CSV import from Seller Central and automated SP-API fetching. Also functions as a Claude Code agent skill.

## Tech Stack

- Python 3.13 (managed via `uv`)
- click — CLI framework
- pandas — data processing (normalized CSV report files)
- rich — terminal table output
- python-amazon-sp-api — Amazon Selling Partner API client
- python-dotenv — credential management

## Project Structure

```text
amazon_taxes/          # package source
  __init__.py
  cli.py              # click CLI entry point
  api.py              # SP-API report fetching (request, poll, download)
  loaders.py          # CSV/TSV import and normalization
  aggregator.py       # pandas aggregation by state/period
  config.py           # SP-API credential loading from .env
  models.py           # dataclasses for periods, report schema
  output.py           # formatters (rich table, CSV)
SKILL.md              # Claude Code agent skill definition
data/                 # cached report downloads (gitignored)
docs/
  PRD.md              # product requirements
  roadmap.md          # phased implementation plan
  research/           # 11 background research documents
tests/                # mirrors source structure
```

## Commands

```bash
uv sync                                                        # install deps
uv run amazon-taxes import <file.csv> --quarter Q1-2026        # import Seller Central CSV
uv run amazon-taxes pull --quarter Q1-2026                     # fetch SP-API data
uv run amazon-taxes report --states WA,NC --quarter Q1-2026    # generate reports
uv run pytest                                                  # run tests
uv add <package>                                               # add dependency
```

## Environment Variables

SP-API credentials in `.env` (see `.env.example`). Only required for the `pull` command:

- `SP_API_REFRESH_TOKEN`
- `SP_API_LWA_APP_ID`
- `SP_API_LWA_CLIENT_SECRET`
- `SP_API_AWS_ACCESS_KEY`
- `SP_API_AWS_SECRET_KEY`
- `SP_API_ROLE_ARN`

## Coding Conventions

- Type hints on all functions
- Docstrings on public functions only
- Prefer functions and dataclasses over classes
- Keep modules small and focused (<200 lines)
- Tests in `tests/` mirroring source structure
- No database — pandas processes normalized CSV files directly
- Reports cached in `data/` as normalized CSV after import/pull
- States are user-provided via `--states` flag, not hardcoded

## Key References

- `docs/PRD.md` — full product requirements
- `docs/roadmap.md` — implementation phases
- `docs/research/` — 11 research docs covering TaxJar analysis, SP-API details, tax complexity, cost comparison
