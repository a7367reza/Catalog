# C8.1 Signed Product Create — F1 Acceptance Run Failure Analysis — 2026-12-07

## 1. Run identity

- Repository: `a7367reza/Catalog`
- Branch: `main`
- Tested commit: `1178f1268056ecb0d3a86c235e7fc185f3711c91`
- Workflow: `F1 Provisioning Installer (PostgreSQL 18)` (`f1-provisioning-installer.yml`, workflow ID `443090495`)
- Run: [47775733191](https://github.com/a7367reza/Catalog/actions/runs/47775733191)
- Event: `workflow_dispatch`
- Conclusion: **failure**
- Run attempt: 1
- PostgreSQL runner: 18.7

The tested SHA exactly matches the official `main` commit at dispatch. Three jobs ran and all concluded failure.

## 2. Job results

| Job | Result | First failing gate |
|---|---|---|
| Installer tests on a synthetic schema | failure | static manifest tests |
| Django tests | failure | `python manage.py check` |
| Installer against the REAL Django-migrated schema | failure | Installer verify during install CLI |

### 2.1 Synthetic Installer job — stale manifest

The static suite ran 8 tests: 6 passed and 2 failed.

- `StaticTests.test_manifest_function_hashes_match_migration_source`
- `StaticTests.test_manifest_is_up_to_date`

Both identify `catalog_product_category_assignment_insert_guard_fn`:

- Manifest expected body SHA-256: `58145e0b8e58a106473751573f3fda655ab22b2d877d60d2186f42d76bea539f`
- Current migration-source body SHA-256: `d0ca0f3863c9ddfb66f896b6491b343278300fcab350188a101ce2983156e514`

Source reconciliation explains the mismatch: migration `catalog/migrations/0050_product_category_assignment_lock_order.py` replaces this trigger function with the Category endpoints → Product → Transfer lock order. `ops/catalog_security_installer/migration_bodies.py` intentionally selects the last forward migration definition, and `build_manifest.py` derives the public-function body hash from that source. The committed current `manifest.json` still contains the earlier hash. The static suite therefore correctly rejects the stale manifest.

The synthetic Installer database tests were skipped after the static step failed. No synthetic Installer DB acceptance is established.

### 2.2 Django job — five model index names violate Django's 30-character rule

The job stopped at `python manage.py check` before the targeted test command. Django 6.1.3 reported five `models.E034` errors:

- `commerce_inventory_movement_inventory_time_idx`
- `commerce_inventory_movement_source_idx`
- `commerce_offer_product_avail_idx`
- `commerce_store_product_active_idx`
- `commerce_store_product_variant_idx`

All are declared in `commerce/models.py` and were introduced in `commerce/migrations/0001_initial.py`. Django's `Index.max_name_length` is 30 for cross-database compatibility (including Oracle compatibility), even though PostgreSQL itself supports longer identifiers. The issue is therefore a Django model validation failure, not a PostgreSQL identifier-limit failure.

Because `manage.py check` failed, the lock-order and signed Product-create Django tests did not run. The subsequent real-schema Django adapter E2E step was skipped. The `django-tests.log` and `django-adapter-e2e.log` files were not uploaded; the run's artifact list is empty.

### 2.3 Real migrated-schema Installer job — the same manifest drift

The job successfully:
- started PostgreSQL 18.7 with pgsodium preloaded and the event trigger disabled;
- created the role/bootstrap environment;
- completed Django migrations, including Catalog migrations through `0050_product_category_assignment_lock_order`, Measurement through `0004`, and the dependent Commerce/Orders migrations.

The Installer CLI then failed its verification with exactly the same mismatch:

`function public.catalog_product_category_assignment_insert_guard_fn: body hash expected 58145... got d0ca0...`

The failure occurred in `ops/catalog_security_installer/sql/900_verify.sql` while installing against a copy of the real migrated schema. Phase 4 (the real-schema Installer test suite, including the signed-command acceptance tests) was skipped. The `installer-real-log` artifact was not uploaded; the run reports zero artifacts.

## 3. Acceptance conclusion

**No signed Product-create acceptance result was obtained.** The SQL-level real-schema signed-command tests and the Django adapter end-to-end test were not reached. The run is a genuine failure on the current-main snapshot, not a pass and not an infrastructure-only failure.

The two blockers are independent:
1. Installer manifest/source drift for the migration-0050 trigger function.
2. Django's model-level 30-character Index name validation for five Commerce indexes.

## 4. Required remediation sequence — no changes made in this report

### A. Resolve Installer manifest versioning before changing the security contract

Do **not** simply regenerate and replace the v5 `manifest.json` without reviewing versioning. The manifest checksum is recorded in `catalog_security.installer_state`; an already-installed v5 database with the previous checksum would reject a same-version package with a different checksum. The Stage 7 contract freezes v4 and identifies v5 as the current version, but this run does not establish whether any v5 estate has been installed.

Required decision/evidence:
- Establish whether any Development/Staging/Production database has v5 installed; no target database was accessed in this investigation.
- If v5 may already exist, preserve its exact manifest/package as an immutable baseline and design an explicit forward version (likely v6) with a pinned v5 predecessor, migration/upgrade path, and tests. Do not rewrite historical v5 evidence.
- If the owner establishes that v5 has never been installed anywhere, assess whether a controlled v5 package correction is still valid under the release policy before proceeding.
- Rebuild the manifest only after the chosen versioning path and function body are reviewed. Never change the expected hash merely to silence Verify; it must match the reviewed migration source and installed function.

### B. Resolve Commerce index names with a forward migration

Choose five unique names no longer than 30 characters, update the current model state, and add a new forward Commerce migration that renames the existing indexes. Do not edit the already-applied `0001_initial.py`. Verify migration state and actual index names remain aligned.

### C. Re-run acceptance

After A and B are implemented and reviewed, rerun the F1 workflow on the new current `main` SHA. Require:
- all synthetic Installer static and DB tests to complete;
- Django `manage.py check` and targeted lock-order / signed Product-create tests to complete;
- real migrated-schema Installer install/verify and real-schema signed-command tests to complete;
- Django adapter E2E as `pinmarket_runtime` to complete;
- inspect exact tested SHA, job conclusions and logs/artifacts.

## 5. Safety boundary and current gate

This is a source/log analysis and documentation checkpoint only. No tests were run by this analysis session; the CI results above are read from run `47775733191`. No database was accessed outside the disposable GitHub Actions run. No application code, migration, Installer SQL, manifest, role/grant, trigger, signing key, feature flag or deployment was changed. GitHub API-only; local Working Tree not inspected.

**C8.1 remains OPEN / BLOCKING — NO-GO. C8.2 remains blocked. DQ-10 remains unresolved.** Keep the feature flag disabled. Do not broaden Runtime privileges or begin Category Transfer.
