# amazon-taxes

Internal CLI tool replacing TaxJar. Pulls Amazon SP-API tax data, generates $0-return filing worksheets for 5 states (WA, NC, GA, OH, MN). Also functions as a Claude Code agent skill.

## Tech Stack

- Python 3.13 (managed via `uv`)
- click — CLI framework
- pandas — data processing (TSV report files)
- rich — terminal table output
- python-amazon-sp-api — Amazon Selling Partner API client
- python-dotenv — credential management

## Project Structure

```
amazon_taxes/          # package source
  __init__.py
  cli.py              # click CLI entry point
  api.py              # SP-API report fetching (request, poll, download)
  aggregator.py       # pandas aggregation by state/period
  models.py           # dataclasses for states, periods, filing config
  output.py           # formatters (rich table, CSV)
data/                 # cached SP-API report downloads (gitignored)
docs/
  PRD.md              # product requirements
  roadmap.md          # phased implementation plan
  research/           # 11 background research documents
tests/                # mirrors source structure
```

## Commands

```bash
uv sync                                           # install deps
uv run amazon-taxes report --quarter Q1-2026       # generate reports
uv run amazon-taxes calendar                        # filing deadlines
uv run amazon-taxes pull --quarter Q1-2026          # fetch SP-API data
uv run pytest                                      # run tests
uv add <package>                                   # add dependency
```

## Environment Variables

SP-API credentials in `.env` (see `.env.example`):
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
- No database — pandas processes TSV files directly
- Filing states hardcoded in `models.py` (5 states, changes rarely)
- Reports cached in `data/` to avoid re-fetching from SP-API

## Key References

- `docs/PRD.md` — full product requirements
- `docs/roadmap.md` — implementation phases
- `docs/research/` — 11 research docs covering TaxJar analysis, SP-API details, tax complexity, cost comparison
