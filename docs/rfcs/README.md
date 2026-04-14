# Architecture Improvement RFCs

Targeted refactors for the `amazon-taxes` CLI tool. Each RFC explores 3 radically different interface designs, compares trade-offs, and recommends one approach.

## RFCs

| # | Title | Priority | Status | Depends On |
|---|-------|----------|--------|------------|
| [001](001-unify-tax-pipeline.md) | Unify the Tax Report Pipeline | High | Draft | 002, 003 |
| [002](002-schema-contract.md) | Extract a Schema Contract | High | Draft | -- |
| [003](003-decouple-click.md) | Decouple Click from Business Logic | High | Draft | -- |
| [004](004-consolidate-periods.md) | Consolidate Period Handling | Medium | Draft | -- |
| [005](005-data-corruption-guards.md) | Silent Data Corruption Guards | Medium | Draft | 003 |

## Recommended Execution Order

```
Phase 1 (independent, can parallelize):
  002 — Schema contract (StrEnum constants)
  003 — Decouple Click (callback pattern)
  004 — Consolidate periods (single --period flag)

Phase 2 (depends on Phase 1):
  005 — Data corruption guards (uses logging from 003)
  001 — Unify pipeline (uses schema from 002, callbacks from 003)
```

## Design Philosophy

- **Deep modules over shallow ones**: hide complexity behind small interfaces
- **Boundary testing over internal testing**: test at the module API, not the implementation
- **Incremental migration**: each RFC can be implemented independently with a backward-compat shim
- **Right-sized for the project**: ~600 lines of source code. No enterprise patterns where simple functions suffice.
