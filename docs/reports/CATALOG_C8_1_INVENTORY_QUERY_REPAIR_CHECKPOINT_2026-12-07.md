# C8.1 Inventory Query Repair Checkpoint — 2026-12-07

## Disposition

**MISSING READ-ONLY INVENTORY QUERY RESTORED; RETRY WORKFLOW IN PROGRESS AT THIS CHECKPOINT. No inventory result is claimed yet. C8.1 remains OPEN / BLOCKING — NO-GO.**

## Repair provenance

- PR: [#7 — add read-only PostgreSQL schema inventory query](https://github.com/a7367reza/Catalog/pull/7)
- Merge commit: `05c5e83d9aaf60da3e627cc0588b4dbf7c6b58fd`
- Added path: `devtools/postgres_privilege_proof/inspect_actual_schema.sql`
- The SQL is wrapped in `BEGIN TRANSACTION READ ONLY` / `COMMIT` and queries PostgreSQL catalogs and privilege-check functions only.
- Captures session/database/schema, role attributes/memberships/default ACLs, table and column effective privileges, FK names/columns/deferrability/actions, other constraints, indexes and predicates, sequences and ownership/defaults/privileges, trigger attachments/function security metadata, and routine EXECUTE state.
- Scope labels distinguish Catalog/Measurement objects from other `public` schema objects.

## Retry workflow

- Run: [47701464534](https://github.com/a7367reza/Catalog/actions/runs/47701464534)
- Branch: `catalog-inventory-run/c8-1-readonly-query-retry-2026-12-07`
- Run head: `662df3beab50f6ea661bd36f60e87757a1a20c1d`
- At checkpoint: GitHub reports `in_progress`; no conclusion or artifact is available.

## Verification boundary

- The query received static source review only; no SQL execution result is yet available.
- Run 47700786121 remains a failed attempt due to the absent query file at that earlier commit. It is not retroactively treated as passing.
- No artifact or exact sequence/FK extraction is claimed until retry 47701464534 completes and the artifact is downloaded and parsed.
- No production/staging/developer database was accessed.
- No grants, roles, migrations, triggers, verifier, signing keys, or deployment were changed.
- No local Working Tree was inspected.

## Next action

Recheck run 47701464534. If all four identity captures and artifact upload pass, download the artifact and build the exact 49-sequence and 171-FK maps. If it fails, inspect the first failing query/identity and correct only the specific read-only query defect. Keep C8.2 blocked and do not infer a Runtime grant design.
## Successful retry outcome — 2026-12-07

Retry run [47701464534](https://github.com/a7367reza/Catalog/actions/runs/47701464534) passed all steps, including Runtime, Migrator, Owner and Verifier read-only captures, and uploaded artifact 16009387090. The missing SQL query was added in PR #7. Exact counts, sequence ownership, index predicates, and role privilege observations are recorded in [the exact post-0050 inventory report](CATALOG_C8_1_POST_0050_EXACT_OBJECT_INVENTORY_2026-12-07.md).