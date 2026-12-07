# F1 Remediation Implementation Checkpoint — 2026-12-07

**Repository:** `a7367reza/Catalog`  
**Base main SHA:** `ab23380af2ce857e366838d0c663d295153ab9b6`  
**Scope:** Commerce index-name correction and authorization/status of the separate Installer v6 implementation.

## 1. Owner authorization

The owner explicitly authorized implementation of two isolated work packages:
1. Installer v6 with immutable v5 predecessor compatibility under `docs/design/F1_INSTALLER_V6_PREUPGRADE_COMPATIBILITY_CONTRACT.md`.
2. A separate reversible Commerce migration renaming the five overlength indexes, without editing `commerce/migrations/0001_initial.py`.

This authorization does not permit target database installation, deployment, feature-flag enablement, or changes outside the two scoped work packages.

## 2. Commerce implementation submitted

Draft PR [#19](https://github.com/a7367reza/Catalog/pull/19) was created from a branch separate from `main`. Its current head is `ab23380af2ce857e366838d0c663d295153ab9b6`.

Changes:
- `commerce/models.py`: changed the five overlength index names to names no longer than 30 characters.
- `commerce/migrations/0004_rename_overlength_indexes.py`: added five reversible Django `RenameIndex` operations, dependent on `0003_remove_saleunit`.
- `commerce/tests.py`: added a focused model metadata/length test.
- `.github/workflows/catalog-postgres-tests.yml`: removed the five temporary `models.E034` exceptions; any such check is now a hard failure.
- `.github/catalog-test-trigger.txt`: selected `commerce.tests.CommerceModelContractTests` for the focused PostgreSQL workflow.

The five replacement names returned no matches in repository code search. This is not a substitute for checking actual database catalog collisions in the disposable PostgreSQL CI run.

The original `commerce/migrations/0001_initial.py` was not changed. The first exploratory PR #18 was closed as a duplicate after its complete change set was consolidated into PR #19.

## 3. Validation status

- GitHub compare confirms PR #19 contains the expected five changed paths.
- The workflow was configured for the `catalog-test-run/**` branch and the required trigger file is present.
- No workflow run or commit status was returned for the PR head at the time of this checkpoint. The connected GitHub actions available in this session do not expose a workflow-dispatch operation.
- No local test command was executed; the local Working Tree was not inspected.
- No target database was accessed.

Therefore migration forward/reverse behavior, Django system checks, migration-state consistency, and the focused test remain **UNVERIFIED** pending a manually dispatched PostgreSQL workflow on PR #19's branch.

## 4. Installer v6 status

The owner authorization is recorded, but Installer v6 implementation has **not yet been committed**. The current package remains v5, including its existing manifest and SQL. No v5 artifact was modified, and no installer SQL, role, grant, trigger, key, database, or feature flag was changed.

The v6 implementation must continue to satisfy the immutable-v5 and exact one-function migration-0050 compatibility contract. Because this is security-sensitive SQL and manifest work, it must not be represented as complete without the required static, synthetic PostgreSQL, real migrated-schema, rollback, signed-command, and Runtime adapter evidence. The manual F1 workflow-dispatch capability is not available through this session's GitHub actions interface.

## 5. Current project gate and next actions

- PR #19 remains Draft pending CI evidence and review.
- Installer v6: authorized, implementation pending.
- C8.1 remains OPEN / BLOCKING — NO-GO.
- C8.2 remains blocked.
- DQ-10 remains unresolved.
- `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`.
- No deployment or target-environment operation is authorized.

**Next action:** manually dispatch `Catalog and Measurement PostgreSQL Tests` for branch `catalog-test-run/commerce-index-names` with `test_scope=targeted` and `test_modules=commerce.tests.CommerceModelContractTests`; review the exact run SHA and logs before marking Commerce accepted. Then continue the separately authorized Installer v6 implementation on its own branch, preserving v5 byte-for-byte.
