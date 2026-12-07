# F1 Remediation Implementation Checkpoint — 2026-12-07

**Repository:** `a7367reza/Catalog`  
**Base main SHA:** `50d4cebb5ca1940c7db912ce6f8dea4bac09de5d`  
**Commerce PR head before CI-trigger refresh:** `11b51c09e5f89fd16114f4e84a24a29e309d0634`  
**Scope:** Commerce index-name correction and authorization/status of the separate Installer v6 implementation.

## 1. Owner authorization

The owner explicitly authorized implementation of two isolated work packages:
1. Installer v6 with immutable v5 predecessor compatibility under `docs/design/F1_INSTALLER_V6_PREUPGRADE_COMPATIBILITY_CONTRACT.md`.
2. A separate reversible Commerce migration renaming the five overlength indexes, without editing `commerce/migrations/0001_initial.py`.

This authorization does not permit target database installation, deployment, feature-flag enablement, or changes outside the two scoped work packages.

## 2. Commerce implementation submitted

Draft PR [#19](https://github.com/a7367reza/Catalog/pull/19) is on branch `catalog-test-run/commerce-index-names`, based on the main SHA above.

Changes:
- `commerce/models.py`: changed the five overlength index names to names no longer than 30 characters.
- `commerce/migrations/0004_rename_overlength_indexes.py`: added five reversible Django `RenameIndex` operations, dependent on `0003_remove_saleunit`.
- `commerce/tests.py`: added a focused model metadata/length test.
- `.github/workflows/catalog-postgres-tests.yml`: removed the five temporary `models.E034` exceptions; any such check is now a hard failure.
- `.github/catalog-test-trigger.txt`: selects `commerce.tests.CommerceModelContractTests` for the push-triggered focused PostgreSQL workflow.

The original `commerce/migrations/0001_initial.py` is unchanged. The first exploratory PR #18 was closed as a duplicate after its complete change set was consolidated into PR #19.

## 3. Validation evidence and limits

Manual workflow run [47785855874](https://github.com/a7367reza/Catalog/actions/runs/47785855874):
- Tested branch: `catalog-test-run/commerce-index-names`.
- Tested SHA: `11b51c09e5f89fd16114f4e84a24a29e309d0634`.
- Overall run and `django-postgres-tests` job: **SUCCESS**.
- Django system checks: passed.
- `makemigrations --check --dry-run`: passed.
- Fresh PostgreSQL/PostGIS test database: all migrations applied successfully, including Catalog `0050`, Commerce `0004_rename_overlength_indexes`, and subsequent Orders migrations.
- Artifact `catalog-measurement-test-logs` (ID `16044866932`) was downloaded and inspected.
- The run executed **3 tests**, but they were `catalog.test_review_workflow.CatalogReviewPublicationRaceConcurrencyTests`, not the requested `commerce.tests.CommerceModelContractTests`. The dispatch input's workflow default selected the Catalog review tests. Therefore this run is not acceptance evidence for the new Commerce-specific test.
- The run emitted one non-fatal environment warning: GDAL 3.8.4 does not provide the file/network blocking protection available in GDAL 3.9+.
- The migration was applied successfully on a fresh disposable CI database. Reverse migration behavior has not been exercised.
- No target database was accessed; no local Working Tree or local test environment was used.

**Current Commerce acceptance status: PARTIAL — system checks and migration-state checks passed; fresh-schema forward migration passed; the dedicated Commerce test and reverse-migration validation remain pending.** A push-triggered run is being requested by refreshing the test-trigger file so the workflow reads its committed Commerce test label rather than the manual-dispatch default.

## 4. Installer v6 status

Installer v6 implementation has **not yet been committed**. The current package remains v5, including its existing manifest and SQL. No v5 artifact was modified, and no installer SQL, role, grant, trigger, key, database, or feature flag was changed.

The v6 implementation must continue to satisfy the immutable-v5 and exact one-function migration-0050 compatibility contract. It must not be represented as complete without the required static, synthetic PostgreSQL, real migrated-schema, rollback, signed-command, and Runtime adapter evidence.

## 5. Current project gate and next actions

- PR #19 remains Draft pending the dedicated Commerce test, reverse-migration validation, and review.
- Installer v6: authorized, implementation pending.
- C8.1 remains OPEN / BLOCKING — NO-GO.
- C8.2 remains blocked.
- DQ-10 remains unresolved.
- `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`.
- No deployment or target-environment operation is authorized.

**Next action:** inspect the push-triggered workflow run on the updated PR #19 head. If the Commerce-specific test passes, separately validate reverse migration before marking the Commerce package accepted. Then continue the separately authorized Installer v6 implementation on its own branch, preserving v5 byte-for-byte.
