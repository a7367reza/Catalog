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


## Follow-up: older full run and User active-state writer audit

The older full workflow [47830617995](https://github.com/a7367reza/Catalog/actions/runs/47830617995) subsequently reached the Django test step and reproduced the same CATEGORY fixture NameError on its earlier tested SHA 96ae974643954feb6d53085c72604d16f336fc6d. Its Django job is failed; the two Installer jobs were still in progress at the latest poll. This run predates the complete fixture correction and the new cross-Scope tests, so it is not evidence against the current source.

A workflow-comment-only commit, 3775c29f9b233e8d871c54f8b9b8688e1e4491e6, was then pushed to trigger acceptance on the latest source and documentation ancestry. Exact workflow run [47832412144](https://github.com/a7367reza/Catalog/actions/runs/47832412144) targets that SHA and was still PENDING with no jobs listed at the latest poll. The preceding run 47832042085 was cancelled after the workflow comment commit superseded it.

A bounded User lifecycle source audit found:
- accounts.User defines is_active as a plain BooleanField; its model has no custom deactivation/reactivation lifecycle method.
- accounts.UserAdmin exposes is_active through the standard Django UserChangeForm and inherits the normal ModelAdmin save path; no explicit row-lock protocol was found in that path.
- accounts.management.commands.make_superuser explicitly reactivates a user and saves is_active together with staff/superuser flags, without a User row lock.
- accounts.UserManager has no active-state mutation method.
- catalog bootstrap_catalog_admin locks the User row before checking active/superuser state, but that command is a separate initial Catalog-admin bootstrap path, not the general account lifecycle.
- Profile and authentication views reviewed do not mutate User.is_active.

Therefore, the current source does not expose a single coordinated User active-state lifecycle or an approved User/Scope/Assignment lock order. Grant's current is_active check is a pre-lock precondition, and the correctness expectation under concurrent account deactivation remains an OPEN contract decision. No User row lock or runtime behavior change is introduced by this audit.

## Current evidence boundary

- Latest source/test implementation commit: 63e4c123bb6dfbe8db6ed58d81aaa2cffef36f10.
- Latest workflow-trigger commit: 3775c29f9b233e8d871c54f8b9b8688e1e4491e6.
- Exact workflow run: 47832412144 — PENDING at latest poll; no PASS is claimed.
- Latest branch HEAD at checkpoint: 3775c29f9b233e8d871c54f8b9b8688e1e4491e6; main remains 5a6ccd019de8115b7799a325c15b81fc1606a818.
- PR #21 remains OPEN / DRAFT / NOT MERGED with no submitted reviews observed.


## Final CI result — exact source tests validated (2026-12-07)

The full workflow [47832412144](https://github.com/a7367reza/Catalog/actions/runs/47832412144) has now completed with conclusion **SUCCESS**. Its tested commit is 3775c29f9b233e8d871c54f8b9b8688e1e4491e6, which contains the source/test commit 63e4c123bb6dfbe8db6ed58d81aaa2cffef36f10. Subsequent commits through the current branch HEAD are documentation-only.

All three jobs completed successfully:
- **Django tests (PostgreSQL 18 + pgsodium + Django + GDAL/GEOS/PROJ): SUCCESS.** The selected governance/authorization and signed Product Create command reported Ran 48 tests ... OK. Both new tests passed: test_cross_scope_grant_commits_before_waiting_authority_revoke and test_cross_scope_grant_is_denied_when_authority_revoke_locks_first. The SQL-capture tests also passed. The separate real-schema Django adapter E2E phase reported Ran 2 tests ... OK, including runtime adapter and replay-after-revocation checks.
- **Installer against the REAL Django-migrated schema: SUCCESS.** The test log reported Ran 318 tests; the job conclusion is success.
- **Installer tests on a synthetic schema using real migration function bodies: SUCCESS.** The test log reported Ran 368 tests; the job conclusion is success.

The earlier failed runs were caused by the now-corrected test-only fixture enum references; this final run confirms both fixture values and the two cross-Scope concurrency schedules. No test failure or skipped acceptance phase was reported in the successful run's selected Django job. ResourceWarning lines appeared in the E2E log, but both E2E tests completed ok and the job succeeded.

Evidence boundary:
- Run SHA: 3775c29f9b233e8d871c54f8b9b8688e1e4491e6.
- Source/test commit containing the tested implementation: 63e4c123bb6dfbe8db6ed58d81aaa2cffef36f10.
- Current branch HEAD at the subsequent documentation checkpoint: 58ab9afc91db601384bf61e88f37ba502e3787ab. No application/test/workflow source changes occurred after the tested run; only documentation and PR metadata were updated.
- main: 5a6ccd019de8115b7799a325c15b81fc1606a818.
- PR #21 remains OPEN / DRAFT / NOT MERGED and has no submitted reviews.

This successful CI closes the execution gap for the cross-Scope Grant/Revoke tests; it does not by itself close C8.1. The grantee is_active lifecycle contract remains open, as do the other C8.1 acceptance gates. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked. No runtime authorization code, migrations, Installer SQL/manifest, roles, grants, ACLs, keys, target DB, feature flag, or deployment changed; CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0.


### Installer test skip accounting

The completed Installer logs include two expected environment/fixture-scoped skips, not failures:
- Real Django-migrated-schema Installer job: test_missing_postgis_is_a_failure_by_default is skipped because PostGIS is installed in that job; the negative case requires a server without PostGIS.
- Synthetic-schema Installer job: test_legacy_product_creation_before_and_after_installation is skipped because it requires the real Django-migrated schema fixture, which is exercised by the separate real-schema job.

The selected Django/PostgreSQL authorization job reported no skipped tests: 48 tests completed; the real-schema Django adapter E2E phase completed 2 tests. All three job conclusions remain SUCCESS. This clarifies the test accounting without changing the successful acceptance result.
