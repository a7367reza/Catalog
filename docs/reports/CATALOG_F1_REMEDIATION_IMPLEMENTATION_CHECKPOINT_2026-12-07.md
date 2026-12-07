# F1 Remediation Implementation Checkpoint — 2026-12-07

**Repository:** `a7367reza/Catalog`  
**Base main SHA:** `50d4cebb5ca1940c7db912ce6f8dea4bac09de5d`  
**Commerce implementation branch:** `catalog-test-run/commerce-index-names`  
**Latest Commerce CI-tested SHA:** `4d3e56bcb5c69e37bb0aff1594f80925ddf6d1f7`  
**Scope:** Commerce index-name correction and authorization/status of the separate Installer v6 implementation.

## 1. Owner authorization

The owner explicitly authorized implementation of two isolated work packages:
1. Installer v6 with immutable v5 predecessor compatibility under `docs/design/F1_INSTALLER_V6_PREUPGRADE_COMPATIBILITY_CONTRACT.md`.
2. A separate reversible Commerce migration renaming the five overlength indexes, without editing `commerce/migrations/0001_initial.py`.

This authorization does not permit target database installation, deployment, feature-flag enablement, or changes outside the two scoped work packages.

## 2. Commerce implementation submitted

Draft PR [#19](https://github.com/a7367reza/Catalog/pull/19) is on a branch separate from `main`.

Changes:
- `commerce/models.py`: changed all five overlength index names to names no longer than 30 characters.
- `commerce/migrations/0004_rename_overlength_indexes.py`: added five reversible Django `RenameIndex` operations, dependent on `0003_remove_saleunit`.
- `commerce/tests.py`: added focused model ownership and index-name metadata tests.
- `.github/workflows/catalog-postgres-tests.yml`: removed the five temporary `models.E034` exceptions and added explicit disposable-PostgreSQL reverse/forward migration verification.
- `.github/catalog-test-trigger.txt`: selects `commerce.tests.CommerceModelContractTests` for push-triggered focused PostgreSQL runs.
- This checkpoint and the project status/roadmap/handoff documents were updated with exact CI evidence.

The original `commerce/migrations/0001_initial.py` is unchanged. The first exploratory PR #18 was closed as a duplicate after its complete change set was consolidated into PR #19.

## 3. Validation evidence

### Initial manual dispatch — wrong test selection

Run [47785855874](https://github.com/a7367reza/Catalog/actions/runs/47785855874) completed successfully on SHA `11b51c09e5f89fd16114f4e84a24a29e309d0634`, but its workflow_dispatch default selected three Catalog review concurrency tests rather than the Commerce test label. This run is retained as evidence of successful system/migration checks only; it is **not** counted as Commerce-specific test evidence.

### Focused Commerce run

Run [47786600086](https://github.com/a7367reza/Catalog/actions/runs/47786600086):
- Event: push on `catalog-test-run/commerce-index-names`.
- Tested SHA: `24c914042411667e3eb37a9f22d1cef5e344ba41`.
- Job and workflow conclusion: **SUCCESS**.
- Django system checks: passed.
- `makemigrations --check --dry-run`: passed.
- Fresh PostgreSQL 18 / PostGIS 3.6 disposable database: all migrations applied, including Catalog `0050` and Commerce `0004_rename_overlength_indexes`.
- The exact `commerce.tests.CommerceModelContractTests` label ran; **2 tests passed**.
- Artifact `catalog-measurement-test-logs` (ID `16044282384`) was downloaded and inspected.

### Reversible migration run

Run [47786977943](https://github.com/a7367reza/Catalog/actions/runs/47786977943):
- Event: push on `catalog-test-run/commerce-index-names`.
- Tested SHA: `4d3e56bcb5c69e37bb0aff1594f80925ddf6d1f7`.
- Job and workflow conclusion: **SUCCESS**.
- Django system checks and `makemigrations --check --dry-run`: passed.
- The dedicated reverse/forward migration step successfully migrated Commerce back from `0004_rename_overlength_indexes` to `0003_remove_saleunit`, verified all five original index names existed, reapplied Commerce 0004, and verified all five shortened names existed.
- The focused Commerce contract suite ran again; **2 tests passed**.
- Artifact `catalog-measurement-test-logs` (ID `16044068314`) and full job logs were inspected.
- GDAL 3.8.4 emitted a non-fatal `gis.W001` warning because file/network blocking protection is available in GDAL 3.9+; the job remained successful.

**Commerce CI status: PASS for the scoped model checks, migration-state check, fresh-schema migration application, explicit reverse/forward index rename verification, and two focused tests.** This is disposable-CI evidence only. It is not a full Catalog/Measurement regression, a production database migration, or a deployment. The PR remains Draft pending review and merge.

No target database was accessed. No local Working Tree was inspected or local test command run. No production or shared database was changed.

## 4. Installer v6 status

Installer v6 implementation has **not yet been committed**. The current package remains v5, including its existing manifest and SQL. No v5 artifact was modified, and no installer SQL, role, grant, trigger, key, database, or feature flag was changed.

The v6 implementation must continue to satisfy the immutable-v5 and exact one-function migration-0050 compatibility contract. It must not be represented as complete without the required static, synthetic PostgreSQL, real migrated-schema, rollback, signed-command, and Runtime adapter evidence.

## 5. Current project gate and next actions

- Commerce index remediation: CI-verified in Draft PR #19; pending review/merge.
- Installer v6: explicitly authorized, implementation pending; v5 artifacts remain immutable.
- C8.1 remains OPEN / BLOCKING — NO-GO.
- C8.2 remains blocked.
- DQ-10 remains unresolved.
- `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`.
- No deployment or target-environment operation is authorized.

**Next action:** proceed with Installer v6 implementation on a separate branch under the approved compatibility contract, preserving v5 byte-for-byte. Do not treat the Commerce CI result as F1 Installer acceptance or as closure of C8.1.
