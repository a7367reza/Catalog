# F1 Installer v6 — v5 Pre-upgrade Compatibility Contract

**Status:** DESIGN REVIEW COMPLETE — IMPLEMENTATION NOT AUTHORIZED BY THIS DOCUMENT  
**Date:** 2026-12-07  
**Applies to:** `ops/catalog_security_installer`, PostgreSQL >= 16  
**Predecessor:** immutable Catalog Security Installer v5 package  
**Scope:** one-time v5 → v6 transition after Catalog migration 0050

## 1. Decision and safety boundary

The owner has approved the conservative forward-versioning direction because it is unknown whether Installer v5 has been installed in Development, Staging, or Production. Therefore:

- Installer v5 is an immutable historical package identity. Do not edit its manifest, SQL, checksums, or frozen fixture.
- Installer v6 may upgrade only the exact pinned v5 package. It must reject other predecessor versions and checksum mismatches.
- The only compatibility exception permitted during v5 predecessor verification is the exact replacement of `public.catalog_product_category_assignment_insert_guard_fn()` performed by Catalog migration `0050_product_category_assignment_lock_order`.
- No generic hash bypass, normalizer, wildcard, owner exception, ACL exception, or automatic repair is permitted.
- The v5 → v6 object transition must remain atomic. Any failed precondition, pre-verification, DDL, state append, or final verification must roll back all object-phase changes and leave the latest installer state at v5.
- This contract does not authorize installation against any actual target database, deployment, feature-flag change, or key/role/grant change.

## 2. Repository facts inspected on current main

At the inspected main commit `758c22b17c2bd325face18e5e16d22a560b6b821`:

1. `installer.py` validates the current manifest and SQL file hashes, loads `manifest_v<N-1>.json`, verifies its canonical JSON SHA-256 against `previous_manifest_sha256`, and passes both manifests/checksums to psql.
2. Each psql invocation uses `--single-transaction`. However, Python `install(phase="all")` invokes the roles phase and objects phase as separate psql transactions.
3. `010_roles.sql` creates missing roles and required memberships, and refuses to alter drifted existing attributes/memberships. It is not coupled transactionally to the objects phase.
4. `020_objects.sql` checks the latest append-only `catalog_security.installer_state` row, requires an exact previous-version checksum for a one-version upgrade, runs pre-upgrade verification, applies versioned object blocks, appends the new state row, then invokes final verification. The objects invocation is a single transaction.
5. `900_verify.sql` verifies function owner, SECURITY DEFINER, search_path/config, ACL, signature, language, volatility/strictness, and source body hash; it also verifies roles, memberships, schema objects, tables, constraints, indexes, triggers, extension ACLs, crypto and installer state.
6. The v5 manifest pins body SHA-256 `58145e0b8e58a106473751573f3fda655ab22b2d877d60d2186f42d76bea539f` for `catalog_product_category_assignment_insert_guard_fn`. Migration 0050 defines the current body with SHA-256 `d0ca0f3863c9ddfb66f896b6491b343278300fcab350188a101ce2983156e514`.
7. The F1 workflow run `47775733191` failed both static manifest/source reconciliation and real-schema Installer verification because of this mismatch. It also independently failed Django system checks on five Commerce index names exceeding 30 characters.

This design is based on GitHub API source inspection. No local Working Tree, target database, or deployed environment was inspected.

## 3. Immutable v5 predecessor package

The v6 package must carry and test a frozen v5 predecessor:

- Copy the exact v5 `manifest.json` bytes to `manifest_v5.json`.
- Preserve the exact v5 `sql/010_roles.sql`, `sql/020_objects.sql`, and `sql/900_verify.sql` bytes in a frozen v5 fixture (and any other package input needed to reproduce a v5 install).
- Assert byte-for-byte equality between the predecessor manifest and the frozen fixture.
- Assert the canonical SHA-256 of `manifest_v5.json` equals the v6 `previous_manifest_sha256`.
- Assert every SQL fixture file matches the hashes recorded in the frozen v5 manifest.
- Change the v6 builder's predecessor source to `manifest_v5.json`; do not regenerate or rewrite v5 artifacts.
- Keep existing v4 and earlier fixtures intact.
- The v6 current manifest must be version 6, and its SQL file hashes must cover the complete current v6 SQL package.

The v5 manifest's canonical checksum is the identity stored in a deployed v5 `installer_state` row. The compatibility overlay described below is an ephemeral verification input only; it must never be written as the v5 manifest or used as the v5 package checksum.

## 4. Exact v5 predecessor preflight

Before applying any v6 object DDL, the objects phase must establish all of the following:

### 4.1 Installer state and history

- The latest `catalog_security.installer_state` row must be version 5.
- Its `manifest_sha256` must exactly equal the canonical SHA-256 of the immutable v5 manifest.
- The version history must be append-only and consistent with supported paths: a fresh v5 estate may have `[5]`; an estate upgraded from v4 may have `[4, 5]`. Reject missing, duplicate, out-of-order, unknown, or otherwise unsupported version histories rather than guessing.
- Reject a database whose latest version is greater than 5, lower than 5, or whose v5 checksum differs.
- The v6 package must not claim a v5 predecessor merely because the database has a v5-looking row; the checksum is mandatory.

### 4.2 Migration 0050 and exact function identity

- Require `django_migrations` to contain the exact Catalog migration row `catalog.0050_product_category_assignment_lock_order`.
- Resolve exactly one function by schema, name, and zero-argument identity: `public.catalog_product_category_assignment_insert_guard_fn()`.
- Require the live `pg_proc.prosrc` SHA-256 to equal exactly `d0ca0f3863c9ddfb66f896b6491b343278300fcab350188a101ce2983156e514`.
- Require the function metadata to match the v5 contract except for that body hash: owner `pinmarket_owner`, SECURITY INVOKER, expected language/signature/return type, no unexpected function configuration, and the exact v5 ACL.
- Require the expected trigger attachment(s) to remain exact through the normal v5 verifier.
- If migration 0050 is absent, or the live body has any other hash, fail closed before DDL. Do not silently apply or fake a Django migration.

### 4.3 Narrow compatibility verification

The v5 manifest itself remains unchanged. For predecessor verification only:

1. Load the exact `manifest_v5.json` and validate its canonical checksum against the installed state and v6 pin.
2. After the exact migration-0050 preflight above passes, create an in-memory/transaction-local JSONB verification copy of the v5 manifest.
3. In that copy, change exactly one JSON path: the `body_sha256` of the unique function entry `public.catalog_product_category_assignment_insert_guard_fn()`, from the v5-pinned value to the exact migration-0050 value `d0ca0f...`.
4. Keep every other field byte/semantically identical to the immutable v5 manifest.
5. Run the full v5 verifier against this compatibility copy, while passing the original canonical v5 manifest checksum as the expected installer-state checksum.
6. Do not persist the overlay, recompute a new v5 identity, or weaken any other check.

The verification overlay is not a new release artifact and must be constructed only after the exact migration/function checks succeed. Tests must prove the JSON difference is exactly one body-hash leaf and no other path.

### 4.4 Verifier manifest-source correctness

Current `900_verify.sql` selects the restore-equivalent CHECK allow-list from `current_setting('pm.manifest')` rather than the selected verifier manifest variable `m`. During a predecessor check, this can accidentally consult v6's allow-list while verifying v5.

The v6 implementation must make every verification rule consume the selected verification manifest consistently. In particular, the restore-equivalent constraint allow-list must be read from `m`, not implicitly from the current package manifest. Add a regression test proving that pre-verifying v5 uses only the v5 allow-list, while final v6 verification uses only the v6 allow-list. Do not introduce a broad or shared allow-list that silently relaxes either version.

## 5. Transaction boundary and roles phase

The existing Python runner executes `010_roles.sql` and `020_objects.sql` in separate transactions. Therefore a failed object-phase predecessor check cannot roll back role changes made by an earlier roles phase.

To retain a fail-closed v6 upgrade without redesigning the runner:

- The v6 roles and memberships declarations must be identical to v5; no new role, role attribute, membership, role-level setting, or grant may be introduced as part of v6.
- On an existing v5 estate, the roles phase must be a no-op (or fail on drift) and must not create or mutate anything.
- Add a test that snapshots roles, memberships, and role settings before the v6 roles phase and proves they are unchanged.
- If implementation requires any role/membership delta, stop and submit a separate transaction-boundary design. Do not proceed with the current two-transaction runner while claiming the whole upgrade is atomic.

For the object phase, preserve the current single-transaction boundary: predecessor checks, compatibility verification, v6 DDL, installer-state append, and final v6 verification all occur inside one `psql --single-transaction` invocation. A forced failure after each mutation boundary must roll back the complete object phase.

## 6. Supported upgrade and fresh-install paths

- Fresh install: no `installer_state` exists; install v6 directly using the v6 manifest, then final-verify v6. No predecessor overlay is used.
- Existing v5: require exact v5 state/checksum, applied migration 0050, and exact current function body; run the narrow compatibility pre-verification; apply only v6 deltas; append version 6; final-verify v6.
- Existing v4 or earlier: reject v6 directly. The operator must first use the supported v5 upgrade path, then apply migration 0050 as required, then run v6. Do not skip versions.
- Existing v6: same version + same checksum is verify-only/idempotent. Same version + different checksum must be refused.
- Existing version greater than 6: refuse downgrade.
- A v5 database whose migration 0050 is not applied must not be auto-migrated by the Installer; fail closed and require the normal, separately controlled Django migration process.

## 7. Required test matrix before acceptance

All database tests must run only on disposable PostgreSQL databases. No target environment is in scope.

### Static/package tests
- v5 manifest and SQL fixture byte-for-byte immutability.
- v5 canonical checksum and v6 predecessor pin.
- v6 builder references the immutable v5 manifest.
- Exact one-leaf compatibility-overlay diff; no additional changes.
- Current v6 manifest is reproducible from the builder and all packaged SQL checksums match.
- Predecessor verification uses the selected manifest's restore-equivalent list, not the current package manifest.
- v6 roles/memberships are identical to v5.

### PostgreSQL integration tests
- Fresh v6 install and full v6 verify.
- Genuine v5 install → apply Catalog migration 0050 → v6 upgrade.
- Both supported v5 state histories: `[5]` and `[4,5]`.
- Wrong v5 checksum, unsupported history, missing migration 0050, missing/duplicate target function, wrong body hash, changed owner, SECURITY mode, search_path/config, ACL, trigger attachment, or unrelated v5 drift all fail closed.
- Altered/tampered frozen v5 manifest or SQL fixture fails before database mutation.
- A failure during each v6 object mutation / state append / final verification rolls back all object-phase changes and preserves the original v5 state and snapshot.
- No v5 key registry, key audit, command ledger, nonce ledger, command outcome, pgsodium extension ACL, or domain data is modified.
- Successful upgrade appends version 6 without changing earlier installer_state rows.
- v6 rerun is idempotent and verify-only; same-version checksum drift is refused.
- Direct v4→v6 and downgrade from a newer version are refused.
- Existing v5 roles phase changes no role, membership, or role setting.

### End-to-end acceptance
The first implementation acceptance run [47798720189](https://github.com/a7367reza/Catalog/actions/runs/47798720189), on code SHA `75b36710c6d0619a706407591e0222e065892f23`, passed static checks, synthetic PostgreSQL Installer tests, and the real Django-migrated-schema install/verify/re-install/verify plus Phase 4 integration suite. Its Django job failed at `manage.py check` on the five independent Commerce `models.E034` index-name violations; signer, signed-command and Runtime adapter E2E steps were therefore not reached. After the Commerce migration is reviewed and integrated, rerun the full F1 workflow on the exact combined SHA and require success of static checks, synthetic PostgreSQL tests, Django checks, targeted lock-order/Signed Product Create tests, real-schema install/verify, signed-command SQL tests, and Runtime adapter E2E. Capture exact SHA, logs, artifacts, PostgreSQL version, and skipped/not-reached tests. A workflow pass is not permission to deploy to target environments or enable the feature flag.

## 8. Independent Commerce blocker

The five overlength Commerce index names remain a separate acceptance blocker:

- `commerce_inventory_movement_inventory_time_idx`
- `commerce_inventory_movement_source_idx`
- `commerce_offer_product_avail_idx`
- `commerce_store_product_active_idx`
- `commerce_store_product_variant_idx`

Draft PR [#19](https://github.com/a7367reza/Catalog/pull/19) implements the five renames in a new reversible forward migration and aligns Django model state without editing `commerce/migrations/0001_initial.py`. Its two scoped PostgreSQL workflow runs [47786600086](https://github.com/a7367reza/Catalog/actions/runs/47786600086) and [47786977943](https://github.com/a7367reza/Catalog/actions/runs/47786977943) both passed. The scoped evidence covers Django checks, `makemigrations --check --dry-run`, Commerce model tests (2/2), and forward/reverse rename verification. PR #19 remains Draft and unmerged, so these changes are not yet integrated with Installer v6. Complete normal review/integration, then verify the combined branch's migration and actual PostgreSQL index state and rerun the full F1 workflow. Do not edit `0001_initial.py` or waive `models.E034`.

## 9. Acceptance and authorization status

This document closes the design analysis for the v5 predecessor compatibility gate. The owner authorized implementation on 2026-12-07. Implementation is present on isolated branch `f1/installer-v6-implementation` and is under review in Draft PR #21; partial CI evidence does not establish full operational acceptance or deployment authorization.

- C8.1 remains OPEN / BLOCKING — NO-GO.
- C8.2 remains blocked.
- DQ-10 remains unresolved.
- `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`.
- The branch preserves v5 as the immutable predecessor and adds v6 compatibility/verification logic. Run [47793461385](https://github.com/a7367reza/Catalog/actions/runs/47793461385) failed on initial fixture/harness defects; the follow-up [47798720189](https://github.com/a7367reza/Catalog/actions/runs/47798720189) passed static, synthetic PostgreSQL, and real migrated-schema Installer suites, but failed the overall workflow at the separate Commerce Django system-check gate.
- PR #19's independent Commerce migration passed its two scoped runs but remains Draft/unmerged; therefore the signer, signed-command and Runtime adapter E2E acceptance steps have not yet passed on an integrated SHA.
- No target database, role/grant, key, feature flag, staging/production environment, or deployment was changed.
- See [F1 Installer v6 implementation checkpoint](../reports/CATALOG_F1_INSTALLER_V6_IMPLEMENTATION_CHECKPOINT_2026-12-07.md) for exact commit and test evidence.

**Next:** complete normal review/integration of Commerce PR #19, then run the full F1 workflow on the exact combined SHA and verify Django, signer, signed-command and Runtime adapter E2E along with the already-passing Installer suites. Obtain normal review before any merge.


## Commerce PR #19 merged and integrated into Installer branch — 2026-12-07

The repository owner explicitly authorized the merge. Commerce PR [#19](https://github.com/a7367reza/Catalog/pull/19) was successfully squash-merged into `main` as commit `5a6ccd019de8115b7799a325c15b81fc1606a818`. It is CLOSED / MERGED. The five-index reversible migration, model state, focused tests, and PostgreSQL workflow correction have now also been integrated into `f1/installer-v6-implementation` as a separate sequence of commits; no direct changes were made to `main` after the PR merge.

Integrated files:
- `.github/catalog-test-trigger.txt`
- `.github/workflows/catalog-postgres-tests.yml`
- `commerce/models.py`
- `commerce/migrations/0004_rename_overlength_indexes.py`
- `commerce/tests.py`

The transfer preserves the PR implementation: five shortened index names, reversible Commerce 0004 RenameIndex operations, model metadata assertions, and CI verification of reverse-to-0003 / forward-to-0004. `commerce/migrations/0001_initial.py` remains unchanged. The workflow no longer suppresses the five `models.E034` errors and verifies old/new index names in disposable PostgreSQL.

The Commerce evidence remains scoped to runs [47786600086](https://github.com/a7367reza/Catalog/actions/runs/47786600086) and [47786977943](https://github.com/a7367reza/Catalog/actions/runs/47786977943), both successful on their recorded PR commits; the full Catalog/Measurement regression was skipped. **No new tests have yet been run on the combined Installer branch.** The next mandatory step is a full F1 workflow on the exact combined branch SHA, including static, synthetic PostgreSQL, real migrated-schema, Django, signer, signed-command and Runtime adapter coverage, with logs/artifacts reviewed.

Installer PR [#21](https://github.com/a7367reza/Catalog/pull/21) remains OPEN / DRAFT / NOT MERGED. Do not merge it until exact-SHA integrated acceptance passes. `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`; no target database, staging/production environment, role/grant, key or deployment was touched. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved.
