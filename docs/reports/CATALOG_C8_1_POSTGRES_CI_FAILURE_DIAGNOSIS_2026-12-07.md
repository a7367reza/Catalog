# C8.1 PostgreSQL CI failure diagnosis and corrective rerun — 2026-12-07

## Live baseline and CI evidence

- Repository: `a7367reza/Catalog`
- Base `main`: `5a6ccd019de8115b7799a325c15b81fc1606a818`
- Working branch: `f1/installer-v6-implementation`
- PR #21: OPEN / DRAFT / NOT MERGED
- Original workflow run: [47826406190](https://github.com/a7367reza/Catalog/actions/runs/47826406190), tested SHA `aa895b0b4c8800d2e71a280606e8250cc8cdd46c`

The first attempt completed with overall FAILURE. The synthetic-schema Installer job passed, and the real Django-migrated-schema Installer job passed. The Django job failed during `CatalogAuthorizationGeneratedSqlTests.setUpTestData`: the new fixture referenced `CatalogScopeType.GLOBAL` although that symbol was not imported in `catalog/test_governance.py`. This is a test fixture NameError, not evidence of a production authorization failure. The other 44 selected Django tests completed successfully, including the selected Batch Permission, Scope Assignment, Attribute Scope, Revoke and signed Product-create suites; the class setup error caused the job to fail and prevented the subsequent signer and adapter E2E steps from running.

## Corrective changes

1. Replaced the undefined fixture symbol with the existing model's established literal scope value `"GLOBAL"` in `catalog/test_governance.py`.
2. Added `catalog/test_governance.py` and `catalog/services/authorization.py` to the workflow's push path filter. Previously, a change limited to these source files would not automatically trigger F1 because the workflow watched only its own YAML path.
3. Requested a rerun of the failed Django job on run 47826406190. Attempt 2 job ID: `146667949477`. At this report's creation it was still running; no result is claimed.
4. The trigger-path correction created a new full workflow run [47830617995](https://github.com/a7367reza/Catalog/actions/runs/47830617995) on exact HEAD `96ae974643954feb6d53085c72604d16f336fc6d`. It was queued/pending when this report was authored; no result is claimed.

## Scope and safety

- Test fixture and CI workflow only. No runtime authorization code, migrations, Installer SQL, manifest, roles, grants, ACLs, keys, target database, feature flag or deployment changed.
- `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0` remains unchanged.
- The cross-Scope Grant-versus-authority-Revoke two-connection test remains unimplemented.
- Grant grantee active-state precheck semantics remain unresolved; no User row lock or runtime behavior change is introduced.
- C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked. PR #21 must not be merged before exact-head CI and review evidence.


## Follow-up: exact rerun diagnosis and second fixture correction

The rerun of the failed Django job completed and failed again. Run [47826406190](https://github.com/a7367reza/Catalog/actions/runs/47826406190), attempt 2, job 146667949477, shows the same class setup error at catalog/test_governance.py:1712, but on the remaining CatalogScopeType.CATEGORY reference. The previous correction had replaced only the GLOBAL reference; the CATEGORY reference was also undefined because CatalogScopeType is not imported in this test module. The 44 selected Django tests again passed; CatalogAuthorizationGeneratedSqlTests failed in setup. Both Installer jobs passed. The signer comparison and real-schema Django adapter E2E steps were skipped because the Django test step failed.

Corrected the complete new SQL-capture fixture to use the established string values "GLOBAL" and "CATEGORY"; a source scan now confirms no CatalogScopeType.* references remain in catalog/test_governance.py.

## Cross-Scope authority-revocation linearization tests added

Added two PostgreSQL TransactionTestCase schedules to CatalogScopeAssignmentLockOrderTests:

1. **Revoke locks first:** a second Global Admin locks and revokes the grantor's Global Admin Assignment; the grantor's Category-scope Grant is shown waiting on that Assignment row and is denied after the revoke commits. The test checks the resulting Assignment state and confirms no Grant Audit/Outbox event was emitted while the Revoke Audit/Outbox pair was emitted.
2. **Grant locks first:** the grantor pauses after resolving/locking its Global Admin authority Assignment; the second Global Admin's revoke is shown waiting on that Assignment. The Grant commits first, then the Revoke commits. The test checks that the grantee's Category Assignment remains active, the grantor's Global Admin Assignment is inactive, and both Audit/Outbox pairs exist.

The tests use separate worker-thread database connections, synchronization Events, and PostgreSQL pg_stat_activity lock-wait observation; they do not infer blocking from sleeps alone. The revoker is a second Global Admin so the last-Global-Admin invariant is preserved. These tests validate authorization linearization/revalidation, not a claim that the paths form a deadlock cycle.

## Latest source commit and exact-head CI

- Branch commit containing the complete fixture correction and both new tests: 63e4c123bb6dfbe8db6ed58d81aaa2cffef36f10.
- Full workflow run [47832042085](https://github.com/a7367reza/Catalog/actions/runs/47832042085) was created for that exact SHA and was PENDING at the latest poll. No test PASS is claimed for the new tests.
- Older full run [47830617995](https://github.com/a7367reza/Catalog/actions/runs/47830617995) remained in progress on earlier SHA 96ae974643954feb6d53085c72604d16f336fc6d; it does not validate the current branch HEAD. The intermediate fix-only run [47831884758](https://github.com/a7367reza/Catalog/actions/runs/47831884758) was cancelled when a newer branch commit superseded it.
- Base main remains 5a6ccd019de8115b7799a325c15b81fc1606a818; PR #21 remains OPEN / DRAFT / NOT MERGED.

## Remaining boundaries

- The new two-order cross-Scope tests are implemented but require exact-HEAD PostgreSQL CI execution and log inspection.
- Grant grantee is_active remains a pre-lock check. Its linearization contract is still open pending a source review of User lifecycle writers; no User row lock or runtime behavior change has been introduced.
- No runtime authorization source, migrations, Installer SQL/manifest, roles, grants, ACLs, keys, target DB, feature flag, or deployment changed. CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0 remains unchanged.
- C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked. PR #21 must not be merged before exact-head CI and required review evidence.
