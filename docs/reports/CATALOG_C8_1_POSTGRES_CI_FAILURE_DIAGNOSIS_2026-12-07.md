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
