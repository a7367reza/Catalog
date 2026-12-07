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


## Final execution outcome — 2026-12-07

The previously pending execution gap described above is now closed for the cross-Scope Grant/Revoke schedules. Full workflow [47832412144](https://github.com/a7367reza/Catalog/actions/runs/47832412144) completed SUCCESS on tested SHA 3775c29f9b233e8d871c54f8b9b8688e1e4491e6, which includes the two new test methods from source/test commit 63e4c123bb6dfbe8db6ed58d81aaa2cffef36f10.

- Django/PostgreSQL selected suite: 48 tests, OK. Both cross-Scope Grant/Revoke lock-linearization tests passed, along with generated SQL lock-target assertions and the selected signed Product Create suites.
- Real-schema Django adapter E2E: 2 tests, OK.
- Installer against the real Django-migrated schema: 318 tests; job SUCCESS.
- Installer against synthetic schema: 368 tests; job SUCCESS.
- All three workflow jobs concluded SUCCESS.

This closes only the dedicated test execution gap. It does not close C8.1's global deferred-FK/key-share/trigger/unique/sequence wait graph, per-object Runtime privilege dispositions, signed verifier/Actor binding, or actual non-owner Runtime positive/negative proof. Grant grantee is_active lifecycle semantics remain OPEN. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked. No runtime, migration, Installer SQL/manifest, role/grant/ACL, key, target DB, feature flag or deployment change.
