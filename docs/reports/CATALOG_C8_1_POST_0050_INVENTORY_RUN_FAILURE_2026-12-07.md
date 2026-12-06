# C8.1 Post-0050 Inventory Run Failure Analysis — 2026-12-07

## Disposition

**MIGRATION BOOTSTRAP PASS; INVENTORY CAPTURE FAILED BEFORE ARTIFACT CREATION. C8.1 remains OPEN / BLOCKING — NO-GO. C8.2 remains blocked.**

## Run provenance

- Repository: `a7367reza/Catalog`
- Workflow: `.github/workflows/catalog-schema-inventory.yml` (active)
- Run: [47700786121](https://github.com/a7367reza/Catalog/actions/runs/47700786121)
- Run head: `42e92baca17e48dc666404ecf3ecb67ad7d39953`
- Branch: `catalog-inventory-run/c8-1-exact-sequence-inventory-2026-12-07`
- Job: `schema-inventory`, job ID `146244128640`
- Conclusion: **failure**
- No artifact was uploaded.

## What succeeded

The workflow successfully started disposable PostgreSQL 18.6 / PostGIS 3.6.4, checked out the exact run commit, installed project dependencies, provisioned disposable principals/database, applied the repository migration set (Catalog 0001–0050 and Measurement through 0004, plus other installed app migrations), and wrote the schema-inventory migration/platform manifest.

This proves only that the migration bootstrap stage passed on this exact isolated CI snapshot. It does not prove that inventory capture or privilege observations passed.

## Failure cause

The first read-only inventory capture failed at step **Capture read-only inventory as Runtime login** with:

```text
psql: error: devtools/postgres_privilege_proof/inspect_actual_schema.sql: No such file or directory
```

The workflow references this path for all four identity captures. A recursive tree inspection of the current main snapshot shows no tracked `inspect_actual_schema.sql` at that path. The current `devtools/postgres_privilege_proof/README.md` and `run.sh` also refer to the same absent file. This is a repository consistency defect, not a transient PostgreSQL failure.

Because the Runtime capture failed, Migrator, Owner, and Verifier captures were skipped. Artifact upload was skipped. No raw object inventory was produced.

## Evidence boundary

- Migration bootstrap succeeded in a disposable CI database.
- Runtime/Migrator/Owner/Verifier inventory queries did not execute.
- No exact 49-sequence names, ownership, defaults, consumers, or privilege rows were extracted.
- No exact 171-FK constraint names/columns were extracted from this run.
- No new post-0050 object counts are asserted.
- No production/staging/developer database was accessed.
- No application code, migration, database grant, role, trigger, verifier, signing key, or deployment was changed.
- No separate test suite was run; the schema-inventory workflow failed overall.
- Local Working Tree was not inspected.

## Required next work

1. Design and add the missing strictly read-only `inspect_actual_schema.sql` query, with scoped Catalog/Measurement objects separated from whole-public-schema totals.
2. Include exact FK names/columns/deferrability/actions; exact sequence names/owners/owning columns/default expressions/privileges; unique and partial index predicates; trigger attachments/functions/security metadata; and table/schema/routine/sequence privilege, ownership, membership and ACL details.
3. Review SQL for read-only behavior and identity visibility; do not add grants or mutate schema.
4. Re-run the isolated workflow on a new disposable branch after the query is committed.
5. Download and parse the artifact only after all four identity captures and artifact upload succeed.
6. Update C8.1 exact maps from that verified artifact.

Do not repair this by weakening assertions, omitting identities, or substituting legacy-repository output. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked; DQ-10 remains unresolved.