# F1 Installer v6 — Versioning and Upgrade Compatibility Design Review — 2026-12-07

## 1. Purpose and evidence boundary

This review follows the owner-approved conservative direction: because the existence of any installed v5 estate is unknown, treat v5 as potentially installed and preserve it as immutable. The review is based on the current official `main` at `770a8eb2ab2a40261e1ce5793232bc4cedc236b1`, using GitHub API source inspection only.

No target Development, Staging, or Production database was accessed. No code, SQL, migration, manifest, role, grant, trigger, key, feature flag, deployment, or database was changed. No tests or workflow were run. The local Working Tree was not inspected.

## 2. Confirmed v5 package mechanics

Current source establishes:

- `installer.py` loads the current manifest, verifies every packaged SQL file against `manifest.json`, computes the canonical manifest SHA-256, and loads `manifest_v<N-1>.json` for every version greater than 1.
- `load_previous()` rejects a missing or altered previous manifest when its canonical SHA does not match `previous_manifest_sha256`.
- The SQL runner passes both current and previous manifests and checksums into the SQL package.
- The current builder's `previous_sha()` is hard-coded to read `manifest_v4.json`; v6 must explicitly change this to the immutable v5 predecessor.
- Current v5 tests pin `manifest_v4.json` and the frozen v4 fixture, and verify v4→v5 upgrade behavior. A v6 implementation therefore needs the analogous v5 immutable manifest/package fixture and v5→v6 tests.
- The README states that same-version/same-checksum is verification-only, same-version/different-checksum is refused, and newer versions are forward-applied. The append-only `catalog_security.installer_state` records version and manifest checksum.

These mechanics support a forward version, but do not by themselves prove that the v5→v6 predecessor verification is compatible with the current Catalog schema.

## 3. Critical predecessor-verification incompatibility

The F1 run `47775733191` established that the current v5 manifest expects body SHA-256 `58145e0b8e58a106473751573f3fda655ab22b2d877d60d2186f42d76bea539f` for `catalog_product_category_assignment_insert_guard_fn`, while the current forward migration `catalog/migrations/0050_product_category_assignment_lock_order.py` defines the body whose SHA-256 is `d0ca0f3863c9ddfb66f896b6491b343278300fcab350188a101ce2983156e514`.

This creates a specific v6 upgrade hazard:

1. A database may have had a healthy v5 Installer state recorded before Catalog migration 0050.
2. Applying migration 0050 replaces the trigger function body, but does not update the already-recorded Installer v5 state checksum.
3. A normal v5 verification against the frozen v5 manifest will then report drift for this one function.
4. A naïve v6 upgrade that first verifies the predecessor strictly against `manifest_v5.json` will fail before it can record v6.
5. Rewriting v5's manifest or checksum is not acceptable: it would mutate the historical package identity and would cause same-version checksum rejection on genuine v5 estates.

Therefore v6 cannot merely copy the existing v4→v5 pattern and substitute the version number. Its predecessor gate needs an explicitly reviewed, narrowly scoped compatibility rule.

## 4. Required v5→v6 compatibility contract

Before implementation, the v6 design must specify and test all of the following:

- Preserve the exact current v5 `manifest.json`, all three v5 SQL files, and required predecessor manifests as an immutable package fixture. Do not edit or regenerate them in place.
- Add `manifest_v5.json` as the exact immutable v5 predecessor, with a test that its bytes match the frozen v5 fixture.
- Verify the persisted latest Installer state is exactly version 5 and its checksum is exactly the canonical SHA-256 of the frozen v5 manifest before considering any compatibility exception.
- Permit only the known migration-0050 replacement of `public.catalog_product_category_assignment_insert_guard_fn` during predecessor verification. The accepted current body must equal the exact reviewed migration-0050 body hash `d0ca0f...`; no general body-hash bypass, regex normalization, or other manifest relaxation is acceptable.
- All other v5 manifest objects, function bodies, owners, SECURITY attributes, search paths, ACLs, memberships, role configuration, event triggers, schema/table/index/constraint definitions, and package preconditions must remain fully verified against the immutable v5 contract.
- Require Catalog migration 0050 to be present and require the function body to be the exact current migration-defined body. A database that has not applied migration 0050 must fail closed rather than being silently upgraded against an older lock protocol.
- Keep the compatibility exception confined to the one-time v5 predecessor check. The final verification must use the new v6 manifest with the exact current body hash and no legacy exception.
- Keep the entire v5→v6 transition in the Installer's existing single-transaction boundary. Any failure must leave the v5 state row and all database objects unchanged.
- Prove fresh install, healthy v5→v6 upgrade, migration-0050 compatibility upgrade, wrong-body rejection, unrelated-drift rejection, checksum tampering rejection, rollback at each mutation boundary, and v6 idempotent verify-only rerun on disposable PostgreSQL.
- Update operator documentation to distinguish an already-installed v5 estate from a fresh v6 installation. No target deployment is authorized by these tests.

Implementation choices for the compatibility verifier (for example, a dedicated SQL preflight path versus a narrowly parameterized expected-manifest overlay) remain an open technical design item. Whichever mechanism is selected must preserve the above exact-state and fail-closed properties and must not alter the frozen v5 package.

## 5. Independent Commerce blocker

The same F1 run also failed `python manage.py check` on five Commerce index names longer than Django's 30-character `Index.max_name_length`:

- `commerce_inventory_movement_inventory_time_idx`
- `commerce_inventory_movement_source_idx`
- `commerce_offer_product_avail_idx`
- `commerce_store_product_active_idx`
- `commerce_store_product_variant_idx`

Current `commerce/models.py` and the already-applied `commerce/migrations/0001_initial.py` both declare these names. The correction must be a new forward Commerce migration that renames the five existing PostgreSQL indexes and updates Django model state. Do not edit `0001_initial.py`. Candidate names must be ≤30 characters and checked for collisions before implementation. The migration must be reversible and tested against both migration state and actual PostgreSQL index names.

This blocker is independent of Installer versioning and should be implemented/tested as a separate, narrowly scoped change.

## 6. Sequencing and acceptance gates

1. Complete and review the v5 predecessor compatibility design described in §4.
2. Implement the v5 immutable fixture and v6 manifest/version transition on an isolated branch; do not touch target databases.
3. Implement the five Commerce index renames in a separate forward migration and update model state.
4. Run focused static tests first, then disposable PostgreSQL v5→v6 upgrade/rollback tests and Commerce migration tests.
5. Rerun F1 workflow on the exact current-main SHA. Require synthetic Installer tests, Django checks and targeted tests, real migrated-schema Installer verification, real-schema signed-command tests, and Runtime adapter E2E to complete. Inspect exact SHA and preserve logs/artifacts.
6. Keep C8.1 OPEN / BLOCKING — NO-GO, C8.2 blocked, DQ-10 unresolved, and the signed Product Create feature flag disabled until its own acceptance and authorization gates are satisfied.

## 7. Current disposition

**v6 is the approved conservative versioning direction, but v6 implementation is not yet ready to start.** The v5 predecessor compatibility rule in §4 is a mandatory design gate because migration 0050 invalidates strict v5 function-body verification on a previously installed v5 estate. The Commerce index migration is separately actionable after exact candidate-name collision checks.

No tests were run in this review. No code or security/database behavior was changed. GitHub API-only; local Working Tree not inspected.
