# C8.1 Authorization / Scope PostgreSQL CI Coverage Checkpoint — 2026-12-07

## Purpose

Make the existing PostgreSQL authorization and Scope concurrency regressions part of the active F1 CI command. This is a test-selection change only; it does not change authorization runtime behavior, database privileges, migrations, Installer SQL, or deployment state.

## Repository baseline

- Repository: `a7367reza/Catalog`
- Base branch `main`: `5a6ccd019de8115b7799a325c15b81fc1606a818`
- Working branch: `f1/installer-v6-implementation`
- PR: [#21](https://github.com/a7367reza/Catalog/pull/21), OPEN / DRAFT / NOT MERGED
- Commit for this checkpoint: `aa895b0b4c8800d2e71a280606e8250cc8cdd46c`
- At the pre-change live compare, the branch was 196 commits ahead / 0 behind `main`.

## Change

The Django/PostgreSQL workflow command in `.github/workflows/f1-provisioning-installer.yml` now selects:

- `CatalogAuthorizationGeneratedSqlTests`
- `CatalogBatchPermissionAssignmentLockOrderTests`
- `CatalogScopeAssignmentLockOrderTests`
- `CatalogAttributeScopeLockOrderTests`
- `RevokeCatalogRoleLockOrderTests`
- Existing signed Product-create service, crypto, signer-boundary and view suites.

This activates previously unselected existing Scope identity/authority, batch Assignment ordering, Attribute/Scope identity serialization, Revoke ordering, and generated SQL lock-target assertions in the same PostgreSQL-backed Django job.

## CI execution

The workflow is active and the push trigger created run [47826406190](https://github.com/a7367reza/Catalog/actions/runs/47826406190) on the exact commit above. At the time this report was authored, all three jobs were still in progress during PostgreSQL 18 / pgsodium runner provisioning. No PASS or FAIL is claimed here. Final job conclusions and the Django test log must be inspected before this checkpoint is marked accepted.

## Remaining C8.1 gaps — not closed by this change

1. A dedicated two-connection cross-Scope Grant-versus-authority-Revoke test is still needed to prove post-wait authority revalidation in both lock-linearization orders.
2. Grant's grantee `is_active` precondition is read before Scope/Assignment locks. Whether that precheck is the intended operation boundary or must be revalidated under a coordinated User lifecycle lock remains an explicit contract question; no User row lock or behavior change is introduced here.
3. Runtime least-privilege positive/negative operation coverage, trigger-maintained writes, deferred-FK/unique wait graph, sequence/routine ACL reconciliation, and verifier acceptance remain open under DQ-10-B.
4. C8.2 Category Transfer remains blocked until C8.1 is formally closed.

## Safety boundaries

- No application runtime source or migrations changed.
- No Installer SQL, manifest, role, grant, revoke, ACL, key, target database, feature flag, or deployment changed.
- `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0` remains unchanged.
- No test result is inferred from source presence or a running workflow.
