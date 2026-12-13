# C8.1 Signed Product Create — Verifier / Trigger Boundary Trace — 2026-12-07

## 1. Scope and evidence boundary

Read-only source reconciliation against current `main` base `d6c770491f1d392146767b58f3458835ddf9f6a0`, using GitHub API reads. The objective was to trace the signed Product-create application adapter, the Installer-managed verifier and trigger-function identities, the exact dependent ProductCategoryAssignment write, and the current source-level test/CI coverage.

No application code, SQL, migration, Installer manifest, role/grant, trigger, key, feature flag, deployment, or database was changed. No tests or workflows were run in this pass. Local Working Tree was not inspected.

## 2. Source files and blob identities reviewed

| Source | Blob SHA |
|---|---|
| `catalog/services/revisions.py` | source reviewed at base `d6c770491f1d392146767b58f3458835ddf9f6a0` |
| `catalog/services/signed_product_create.py` | `9f703102714243cc3a9b4cf60a7cba8f3c283d7f` |
| `catalog/migrations/0038_product_category_assignment_history.py` | `f636e95d9d4c89540360990cafe0d5c35c05e2ab` |
| `catalog/migrations/0050_product_category_assignment_lock_order.py` | `bf371090de503d15ef301797f42841facbd29365` |
| `ops/catalog_security_installer/sql/020_objects.sql` | `b5afcbf5d91819a1fc0c3074ac6712970d14e362` |
| `ops/catalog_security_installer/build_manifest.py` | `5da314261afdea596ed268086c7776cfba11c139` |
| `ops/catalog_security_installer/manifest.json` | `6e791977c88cf5a90f6d30850ec95bf2321c8521` |
| `ops/catalog_security_installer/tests/test_installer.py` | `8ee4f7fdad14647ef3234a664e523967af1ed5da` |
| `ops/catalog_security_installer/tests/test_real_schema_signed_command.py` | `c231417e387dc3d9287a65c2e2d2787e3615db61` |
| `ops/catalog_security_installer/tests/test_real_schema_django_adapter.py` | `e3765ab1356acd7e39df3ff5a97cb0c796df0e95` |
| `ops/catalog_security_installer/tests/django_adapter_probe.py` | `56055b3435fba7399bf3d143c79060a20737941f` |
| `ops/catalog_security_installer/staging/provision_runtime_v1.sql` | `975e2784f0d93c79038598bb23aa678a25b5cd38` |
| `docs/design/F1_STAGE5_SIGNED_COMMAND_EXECUTION_CONTRACT.md` | `a935c1dd2a63425a38449752c2339323428f158c` |
| `.github/workflows/f1-provisioning-installer.yml` | `a1f5424bccc2575b66c0fa501f01015aa8ece503` |

The frozen F1 production-path design and its numbered amendment were also consulted. They remain frozen/authoritative within their stated scope; this pass does not edit or supersede them.

## 3. Application adapter: what it does and does not do

When `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED` is true, `catalog/services/revisions.py::create_product()` routes to `create_product_signed()`. The outer service is transaction-atomic. The adapter requires that outer transaction, an authenticated active actor, and a caller-supplied non-zero `command_id`.

The adapter:
1. calls `resolve_product_create_authority()` only to obtain a read-only Scope hint for the signed claim; the database re-decides authority;
2. builds the fixed `PRODUCT_CREATE` operation-code-9 envelope;
3. asks the isolated Unix-socket signer for a detached signature;
4. makes one SQL call to `catalog_security.consume_signed_command(message, signature)`;
5. validates the typed outcome and reads the resulting Product by ID.

The adapter explicitly takes **no database locks**, calls no lock-coordinator function, and performs no automatic retry. Stable `command_id` is caller-supplied; the same semantic request replays the recorded result. The ordinary fallback in `create_product()` still uses Django `select_for_update()` and `Product.objects.create()`; it is not equivalent to the signed Runtime path and is not usable under the final no-Product-INSERT Runtime grant.

## 4. Verifier SQL operation and lock/write sequence

Installer SQL defines `catalog_security.consume_signed_command(bytea,bytea)` as:
- `SECURITY DEFINER`;
- owner `pinmarket_verifier`;
- fixed `search_path = pg_catalog, pg_temp`;
- PUBLIC EXECUTE revoked;
- EXECUTE granted to the Runtime role as the single entry point.

The verifier rejects any request outside the fixed Product-create command shape (operation 9, USER actor, CATEGORY target, payload schema 1 and the expected non-zero payload size). For a new command, the source sequence is:

1. Lock-free signature/key/window verification, before any lock.
2. L1: transaction-scoped advisory locks for command ID and nonce, acquired in ascending numeric-key order.
3. L2: re-read/re-verify the key under the key-row lock.
4. Compute semantic digest and inspect the command ledger; replay checks identity, digest, nonce, outcome and current authorization, then returns without writes.
5. For a new command, reject nonce reuse and call `lock_and_select_authority()`.
6. The verifier-owned authority helper locks Category `FOR UPDATE`, Actor `FOR SHARE`, then eligible CatalogRoleAssignment rows `FOR UPDATE` in ascending assignment ID order. It re-computes the narrowest applicable authority and compares it with the signed Scope claim.
7. Append command and nonce ledger records.
8. Insert Product. The Product AFTER INSERT trigger creates the INITIAL Category history row.
9. Read back that exact history ID, append the command outcome, and return the typed Product/history result.

The verifier SQL and the Product/history/ledger writes execute in the caller's transaction. The database function, not the Django adapter, owns the lock protocol and authorization re-check. This operation-specific verifier lock path does not solve the broader Runtime row-lock privilege problem for unrelated Django services.

## 5. The installed history-trigger boundary (important distinction)

Migration 0038 creates `catalog_product_category_initial_assignment_fn()` as a normal SECURITY INVOKER trigger function. That is the raw Django-migrated schema before the security Installer is applied.

The F1 Installer deliberately manages this exact legacy trigger function without changing its body:
- role: `pinmarket_initial_history_writer` (NOLOGIN, non-superuser);
- function owner: `pinmarket_initial_history_writer`;
- function security: `SECURITY DEFINER`;
- fixed function search path: `pg_catalog, public, pg_temp`;
- function ACL: EXECUTE only for its owner role; not PUBLIC and not Runtime;
- exact function body hash pinned in `manifest.json`.

The dedicated writer role receives only:
- USAGE on schema `public`;
- USAGE on `catalog_productcategoryassignment_id_seq`;
- SELECT on `catalog_product`;
- INSERT on `catalog_productcategoryassignment`.

It is denied Product INSERT/UPDATE/DELETE/TRUNCATE and denied history SELECT/UPDATE/DELETE/TRUNCATE. It is not the table owner and cannot perform the TRANSFER assignment path: the TRANSFER branch of the assignment insert guard requires the invoking user to be the assignment table owner. The INITIAL branch instead checks trigger depth and that the Product Category/creator match.

When the signed verifier inserts Product, PostgreSQL invokes the Installer-managed SECURITY DEFINER history trigger under the dedicated writer identity. That trigger performs the one allowed history INSERT. The separate BEFORE INSERT guard remains SECURITY INVOKER and runs in the writer function's effective context. This is why the installed trigger path does **not** require Runtime or `pinmarket_verifier` to receive direct history-table INSERT, and why the migration's raw SECURITY INVOKER declaration must not be mistaken for the installed Installer state.

The writer function's `search_path` includes `public` because its existing migration body uses unqualified public relation names. The Installer pins that path, verifies its exact value, and the manifest constrains the role/schema privileges. Do not change the function's security mode, owner, body or search path independently of the Installer manifest and its drift tests.

## 6. Positive/negative evidence present in source (not executed here)

The repository contains focused tests for the intended boundaries:

- `FreshInstallTests::test_fresh_install_applies_exact_state_and_verifies` checks the installed history trigger's owner, SECURITY DEFINER flag, exact search_path and ACL, plus the writer's narrow table/sequence privileges.
- `RealSchemaLegacyProductTests::test_legacy_product_creation_before_and_after_installation` exercises the real Django-migrated schema: the raw invoker trigger fails when Runtime lacks history INSERT; after Installer installation the dedicated writer trigger allows the Product path while direct history INSERT and direct function invocation remain denied. Its test fixture deliberately grants ordinary Product DML and is not the final signed Runtime grant.
- `RealSchemaSignedCommandTests::test_runtime_creates_a_real_product_with_real_history_and_ledger_rows_atomically` exercises the signed SQL operation on real migrated tables and checks Product, INITIAL history, command ledger, nonce ledger and outcome rows.
- `RealSchemaSignedCommandTests::test_the_real_trigger_set_and_guards_still_apply_to_the_verifier_path` checks direct history INSERT denial for Runtime, Migrator and Verifier and verifies the Product trigger set.
- Additional real-schema tests cover replay, rollback injection, same-command concurrency and concurrent authority/key revocation.
- `RealDjangoAdapterTests::test_adapter_end_to_end_as_runtime` tests the real Django adapter as `pinmarket_runtime`, including no direct Product INSERT, replay, distinct command IDs, authorization, scope mismatch, and the browser-facing form/session route.

The manual-dispatch workflow `.github/workflows/f1-provisioning-installer.yml` contains both the real-schema signed-command suite and the Django adapter end-to-end job. This pass inspected the workflow and test source but did **not** dispatch it or retrieve a successful run for the current main snapshot. These are test definitions/acceptance coverage, not a PASS claim.

## 7. Matrix corrections and remaining limits

The previous Runtime Write Matrix §8.1 contained two inaccurate statements:
1. it described the Django adapter as acquiring the typed lock coordinator; the adapter takes no locks, and the verifier SQL owns the advisory/key/Category/Actor/Assignment lock sequence;
2. it said the real migration must replace the trigger with a verifier-owned SECURITY DEFINER function; the actual Installer-managed design is a separate `pinmarket_initial_history_writer` role owning a SECURITY DEFINER trigger function, while `pinmarket_verifier` owns the consume API.

The matrix has been corrected to match the Installer manifest, test contracts and source code.

Remaining boundaries:
- No current Actions PASS for the real-schema signed-command + Django adapter tests was established in this source-only pass.
- The real-schema test sources are present, but the workflow is manual-dispatch and was not run here.
- The target Development/Staging/Production database's installed Installer state, grants, key provisioning and feature-flag state were not inspected.
- The signed adapter remains behind a disabled-by-default feature flag; no enablement or deployment is authorized by this source reconciliation.
- The broader C8.1 Runtime per-object capability/row-lock/global wait graph is still incomplete. This one signed Product-create path does not close it.
- Category Transfer remains separate and incomplete; this report does not authorize its lifecycle implementation.

## 8. Execution statement and gate

- Source review: GitHub API-only at base `d6c770491f1d392146767b58f3458835ddf9f6a0`.
- Tests run: **none**.
- Workflows run: **none**.
- Database access: **none**.
- Local Working Tree: **not inspected**.
- Application code, migration, SQL, Installer manifest, role/grant, trigger, keys, deployment and feature flag: **unchanged**.

C8.1 remains **OPEN / BLOCKING — NO-GO**. C8.2 remains blocked. DQ-10 remains unresolved.

Next: obtain a current-repository run of the focused real-schema signed-command and Django adapter acceptance tests, review its logs and exact tested commit, then continue the remaining per-object Runtime capability/global wait graph. Do not enable the flag or begin Category Transfer implementation as part of this step.


## Addendum — integrated F1 acceptance result, 2026-12-07

The source-only limitation recorded in §6–§8 is superseded for the tested source snapshot by the later current-repository integrated workflow [47805569218](https://github.com/a7367reza/Catalog/actions/runs/47805569218), tested code SHA `31435d741c205c68a2c12af369c26033e4314220`. The workflow completed SUCCESS, and the current GitHub job listing confirms:
- Synthetic Installer job `146582525921`: PASS.
- Django/PostgreSQL job `146582526398`: PASS, including independent Ed25519 signer comparison, signed Product-create adapter coverage, two-connection P3 lock-order tests, and Django adapter E2E against the real installed schema as Runtime.
- Real migrated-schema Installer job `146582526479`: PASS.

The branch head reviewed after this tested SHA was `395c3c2036745c6c8a8977394f536ee854774205`. GitHub compare shows eight commits ahead / zero behind; the changed paths after the tested SHA are limited to the F1 workflow trigger/comment and documentation. No application source, migration, Installer SQL, manifest or test source changed after the tested snapshot.

This supersedes the earlier statement that no current Actions PASS had been established for the signed Product-create and Django adapter tests, but only at the exact tested source scope. It does not establish target database state, staging/production qualification, general Runtime privileges for other Catalog/Measurement operations, or C8.1 closure. `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0` remains unchanged. No target DB, grant, role, key or deployment operation is implied.
