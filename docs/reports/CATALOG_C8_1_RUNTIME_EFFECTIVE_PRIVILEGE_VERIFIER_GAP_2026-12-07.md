# C8.1 Runtime Effective-Privilege Closure — Manifest and Verifier Gap — 2026-12-07

## 1. Disposition

**Source reconciliation completed; effective Runtime ACL closure is NOT proven by the current Installer verifier. C8.1 remains OPEN / BLOCKING — NO-GO. C8.2 remains blocked.**

This review identifies a concrete acceptance gap between:
- exact comparison of ACLs explicitly granted to `pinmarket_runtime`; and
- proof that the Runtime has no unintended *effective* privilege inherited from PUBLIC or another role across the complete Catalog + Measurement object set.

No privilege, role, ACL, Installer SQL, manifest, migration, key, feature flag, target database or deployment was changed.

## 2. Provenance

- Repository: `a7367reza/Catalog`
- Branch: `f1/installer-v6-implementation`
- Reviewed HEAD: `122faf221e9048b8871ce4e3318c10d8357dcecc`
- Base `main`: `5a6ccd019de8115b7799a325c15b81fc1606a818`
- PR #21: OPEN / DRAFT / NOT MERGED.
- Current-source files reviewed: Installer v6 `manifest.json`, `build_manifest.py`, `sql/020_objects.sql`, `sql/900_verify.sql`, Installer v6 and real-schema signed-command tests, Runtime write matrix, operation/coordinator coverage matrix, ORM row-lock inventory, sequence/routine reconciliation, and post-0050 exact-object inventory report.
- The post-0050 object/ACL counts are from disposable PostgreSQL 18.6 / PostGIS 3.6.4 inventory workflow [47701464534](https://github.com/a7367reza/Catalog/actions/runs/47701464534), artifact 16009387090. They are not a live Development/Staging/Production query.

## 3. What the current Installer proves

### 3.1 Explicit Runtime ACLs

The v6 manifest `role_state` entry for `pinmarket_runtime` contains:
- `privileges: []`, compared against the Runtime role's explicit non-owner ACL grants across tables, columns, sequences, schemas, functions and database objects;
- a closed membership check for every membership row involving any `pinmarket_*` role;
- a small `denied` list of selected catalog_security schemas, tables and functions;
- required effective access to `catalog_security` USAGE and the one domain entrypoint `catalog_security.consume_signed_command(bytea,bytea)` EXECUTE.

This is meaningful protection against unexpected direct grants to Runtime and unexpected PinMarket-role memberships.

### 3.2 Managed domain-table scope

The v6 manifest `domain_tables` array contains only eight relations:
- `catalog_product`
- `catalog_productcategoryassignment`
- `catalog_category`
- `accounts_user`
- `catalog_catalogroleassignment`
- `catalog_catalogscope`
- `catalog_catalogrolepermission`
- `catalog_catalogpermission`

These entries verify table existence, owner (with two explicit no-owner-check exceptions), and selected column presence. They are not the complete Catalog + Measurement domain inventory.

The manifest's `schema.table_acls` is scoped to the six Installer-managed `catalog_security` tables. It does not provide an exact ACL manifest for all 49 Catalog/Measurement domain tables.

### 3.3 Effective negative checks are object-specific

The verifier's `role_state.denied` supports effective schema, table and function checks using `has_schema_privilege`, `has_table_privilege`, and `has_function_privilege`. It does not currently have a `sequence` denied-kind branch using `has_sequence_privilege`.

The negative list is explicit and finite; it does not dynamically enumerate every Catalog/Measurement table, sequence or routine. The current `role_state.privileges: []` check compares direct ACL entries assigned to Runtime, but it does not by itself detect a privilege inherited from PUBLIC.

The v6 verifier also does not establish a complete PUBLIC/default-ACL closure for the public Catalog/Measurement schema. Its special dynamic PUBLIC/default-ACL hardening is scoped to the `pgsodium` extension schema.

## 4. Disposable inventory demonstrates why this distinction matters

The post-0050 PostgreSQL inventory reports:

| Object class | Captured Catalog + Measurement scope | Effective Runtime result |
|---|---:|---:|
| Tables | 49 | 0/49 for each SELECT, INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES and TRIGGER privilege |
| Identity sequences | 49 | 0/49 for each USAGE, SELECT and UPDATE privilege |
| Routines | 93 | 93/93 EXECUTE |

The 93 routines had NULL `proacl`; their effective EXECUTE came from PostgreSQL's default PUBLIC EXECUTE behavior. This is a captured disposable-schema observation, not proof of the current target database state.

The inventory therefore shows:
- the zero-table/zero-sequence Runtime candidate did not have effective table or sequence privileges in that disposable snapshot;
- the same Runtime identity did have effective EXECUTE on all 93 Catalog/Measurement routines through PUBLIC;
- the current Installer does not encode a complete effective Runtime deny/allow list for those 49 + 49 + 93 objects.

This is a verifier coverage gap, not evidence that an unapproved broad table grant currently exists in the captured disposable schema.

## 5. Routine classification constraint — do not revoke PUBLIC blindly

The existing sequence/routine reconciliation identifies five routines outside the 88 captured non-internal trigger-attached functions:
- `catalog_category_is_valid_published_leaf_fn(bigint)`: nested trigger helper;
- `catalog_effective_category_attribute(bigint,bigint)`: nested trigger helper;
- `catalog_normalize_brand_alias_fn(text)`: nested trigger helper;
- `catalog_gtin_event_immutable_fn()`: orphaned legacy trigger function;
- `measurement_sale_unit_identity_guard_fn()`: orphaned after Measurement 0004 removed the legacy table.

The first three are called by attached invoker-security trigger functions. Their effective EXECUTE dependency must be preserved or deliberately moved behind a fixed owner boundary. The two orphan routines require reverse-migration/restore compatibility review before removal. Trigger-returning functions must not be conflated with ordinary callable application APIs: firing a trigger is not the same operation as a Runtime user directly invoking its trigger function.

Consequently, a blanket `REVOKE EXECUTE ON ALL FUNCTIONS IN SCHEMA public FROM PUBLIC` would be unsafe without a complete nested-call and trigger-identity map plus real-schema regression. The desired Runtime policy needs an explicit, reviewed allowlist for any helper EXECUTE genuinely required by invoker trigger code, while the single fixed signed command remains the only Runtime domain mutation entrypoint currently evidenced.

## 6. Existing tests — narrow positive and negative proof only

The real-schema signed Product Create test verifies:
- Runtime can execute the fixed consume function;
- Runtime cannot execute selected internal catalog_security routines;
- Runtime cannot directly INSERT ProductCategoryAssignment;
- selected direct Product / RoleAssignment / User writes and ledger/key table reads are denied;
- signed Product creation, history trigger, ledger writes, replay and revocation behavior work atomically.

The test is valuable but intentionally operation-specific. It does not assert effective SELECT/INSERT/UPDATE/DELETE/TRUNCATE/REFERENCES/TRIGGER denial for all 49 Catalog/Measurement tables, effective USAGE/SELECT/UPDATE denial for all 49 sequences, or exact EXECUTE allow/deny for all 93 routines. The Installer v6 tests do not currently close those global negative checks.

## 7. Required exact acceptance design (proposal, not applied)

Extend the manifest and read-only verifier with a versioned, closed Catalog/Measurement capability inventory, sourced from the post-0050 migration/schema contract and reconciled with current source. For each of the 49 tables, 49 sequences and 93 routines, record object identity and expected effective Runtime capability.

Required checks:
1. **Tables:** enumerate the complete domain table set and use effective privilege checks for SELECT, INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES and TRIGGER. Default Runtime disposition is deny unless an exact fixed operation contract requires otherwise.
2. **Sequences:** add an explicit sequence verifier branch using `has_sequence_privilege` for USAGE, SELECT and UPDATE on every in-scope identity sequence. No blanket sequence grants.
3. **Routines:** enumerate all in-scope routines and compare effective Runtime EXECUTE against an explicit allowlist. Reconcile nested trigger helper dependencies first; distinguish trigger invocation from direct SQL function invocation.
4. **PUBLIC and memberships:** prove the effective result after PUBLIC ACLs, role memberships and default privileges, not only direct Runtime ACL rows. Preserve the existing exact direct-grant census.
5. **Drift behavior:** inject PUBLIC table/sequence/function grants and default-ACL grants in disposable tests; `verify` must fail closed without repairing them.
6. **Positive path:** rerun the real-schema Product Create adapter and trigger paths after any ACL tightening; then prove each subsequently implemented fixed operation separately.
7. **No mutation in verify:** retain read-only transaction semantics; all detection belongs in `verify`, not automatic privilege repair.

Do not apply a blanket PUBLIC revoke, add table/sequence grants, or change Runtime role membership as part of this proposal. The exact helper allowlist and any ACL changes require source tracing, tests, and review of the DQ-10-B operation contracts.

## 8. Implementation sequencing and remaining dependencies

This ACL verifier closure is a necessary acceptance improvement, but it does not solve the broader DQ-10-B implementation backlog:
- Product Create is the only integrated fixed Runtime signed domain operation evidenced in current Installer v6.
- AUTH, Category/Revision, Attribute Definition, Publication, Review, Media, Lifecycle, Measurement, Attribute Value, Relationship and Variant Package operations remain uncovered by Product Create and require their own fixed typed operation contracts/adapters.
- The 73 ORM `select_for_update()` callsites, joined/dynamic lock targets, trigger-induced writes, 49 sequence consumers, deferred FK/partial-unique-index wait graph and actual non-owner Runtime workflow tests remain separate gates.
- Category Transfer has no complete submit/decide/apply service and remains a later C8.2 dependency.

## 9. Workflow and test evidence

The branch HEAD `122faf221e9048b8871ce4e3318c10d8357dcecc` has no workflow run attached directly to that SHA. The latest relevant PostgreSQL 18 run [47832412144](https://github.com/a7367reza/Catalog/actions/runs/47832412144) passed all three jobs on tested code SHA `3775c29f9b233e8d871c54f8b9b8688e1e4491e6`. Compare from that tested SHA to reviewed HEAD is 38 commits ahead / 0 behind and contains documentation-only changes. This supports the unchanged tested source, but does not make the current docs-only HEAD a CI-tested SHA.

Tests run in this review: **none**. This was source and verifier-logic inspection only.

## 10. Boundaries and next action

- No SQL, manifest, test, application code, role, grant, revoke, ACL, key, feature flag, database or deployment changed.
- `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0` remains unchanged.
- DQ-10-B remains approved; this report implements no privilege or architecture change.
- C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.

**Next bounded implementation task:** design and implement the complete manifest-driven effective-privilege verifier for all 49 tables, 49 sequences and 93 routines, with an explicit trigger-helper allowlist and PUBLIC/default-ACL drift tests. Do not revoke PUBLIC or grant any new privilege until the exact trigger-helper dependencies and real-schema regression are proven.

## 11. Implementation update — 2026-12-08 (local PostgreSQL 18.6 evidence; not pushed, no CI run)

**Status: C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.** Installer v6 is extended in place (v5 frozen; no v7). This change adds verification only: no role, grant, revoke, ACL, key, feature flag or deployment changed, and `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`.

### 11.1 Owner decision implemented (final, 2026-12-08)

The normal verifier is **fail-closed**. Any effective Runtime access that is not yet compatible with the approved policy keeps the security result at `OPEN / BLOCKING — NO-GO`, for direct grants, PUBLIC, role membership / inherited privileges and column-level grants, on tables, sequences and routines:

- `python -m ops.catalog_security_installer verify` prints `VERIFY OK (integrity)` and then `SECURITY STATUS: OPEN / BLOCKING - NO-GO; findings=N (tables=…, sequences=…, routines=…) … this is not a security pass` and **exits 4** (`EXIT_SECURITY_OPEN`). No GUC is involved. `--detail` lists every finding.
- `verify --integrity-only` prints `SECURITY STATUS: NOT EVALUATED … not a security pass` (exit 0). `install` prints the same status and exits 0 (the installation succeeded; the gate is `verify`).
- Only zero findings prints `SECURITY STATUS: CLOSED`. A closed claim is itself verified (a routine ACL that no longer matches the closed state fails integrity).
- Access through PUBLIC, role membership or column-level PUBLIC grants is additionally an **integrity failure** (VERIFY FAILED). `pm.runtime_closure_strict` remains only a secondary in-SQL enforcement for raw-verifier callers.
- `installer.verify()` keeps raising only on integrity drift and exposes `proc.security`; this is why no existing test had to change.
- The table/sequence DML policy (`table_policy`, `sequence_policy`), the routine EXECUTE policy (`routine_policy`) and `default_acl_policy` are separate manifest sections.

### 11.2 What was implemented

`runtime_inventory.json` (49 tables, 49 identity sequences, 93 routines; schema, owner, identity arguments, result, language, class); `build_manifest.py` / `manifest.json` (`runtime_effective`, contract 2); `sql/900_verify.sql` (read-only): closed inventory with missing / unexpected / overloaded / wrong-kind objects failing closed; `has_table_privilege`, `has_any_column_privilege`, `has_sequence_privilege`, `has_function_privilege`; owner and SECURITY DEFINER attributes; routine ACL baseline (`default`, `managed`, `closed`); `pg_default_acl` drift; `installer.py`; synthetic-fixture stubs in `tests/harness.py`; `tests/test_runtime_effective.py` (53 tests); the workflow runs the new module, its `paths` filter includes `ops/catalog_security_installer/**` and `.github/actions/**`, and its Phase 3 CLI step now requires exit 4 plus the NO-GO banner (never a silent pass).

### 11.3 The 93 routines (final state)

See [routine reconciliation](CATALOG_C8_1_ROUTINE_RECONCILIATION_2026-12-08.md) (asserted against the live database by a test). **88 attached trigger functions = 1 closed by the Installer + 87 open; plus 3 nested helpers and 2 orphans: 92 open findings, 1 closed, 93 total.** Direct Runtime grants add findings: after the approved `provision_runtime_v1.sql` the measured result is **98 findings (6 tables + 92 routines), exit 4**.

### 11.4 Routine safety — proven on PostgreSQL 18.6

- **EV-TRIGGER-DIRECT** — a trigger function cannot be invoked directly, even by a role holding EXECUTE.
- **EV-TRIGGER-FIRING** — a trigger fires for a DML role with no EXECUTE on the trigger function (also on the real `catalog_brandalias` trigger).
- **EV-NESTED-HELPER** — a nested helper needs EXECUTE for the role that fires the invoker trigger.
- **EV-NO-DML** — a role without DML (the Runtime, before and after the Installer objects phase) never reaches a trigger or helper.
- **EV-HELPER-CALLERS** — the three helpers are called only from attached SECURITY INVOKER trigger functions (2, 4, 1 callers).
- **EV-ORPHAN-LEGACY-MIGRATIONS** — `catalog_gtin_event_immutable_fn()` (Catalog 0015, dropped by its reverse; 0016 replaced only the trigger) and `measurement_sale_unit_identity_guard_fn()` (Measurement 0002, orphaned by 0004). **Neither was removed or revoked**; removal needs reverse-migration and restore evidence that does not exist.
- **Helper architecture (EV-LEGACY-RUNTIME-DML-HELPER-DEPENDENCY, EV-HELPER-COORDINATOR-DESIGN)** — see [the design](../design/CATALOG_C8_1_HELPER_EXECUTE_ARCHITECTURE_v1.md): target = no PUBLIC / Runtime EXECUTE, explicit EXECUTE for SECURITY DEFINER coordinator owners; proven on the real schema, **not applicable until the coordinators exist** because the legacy Runtime DML path would break. Nothing was granted to make tests pass.
- The Installer-managed `catalog_product_category_initial_assignment_fn()` is SECURITY DEFINER, owned by the writer, ACL `{pinmarket_initial_history_writer=X/…}`, Runtime EXECUTE denied (closed).
- Closing a routine is safe for firing triggers (trigger functions, orphans) but needs an owner-approved Installer-managed ACL change; six trigger functions are also pinned by the existing function-ACL census (`functions[].acl = []`) and must change together with it (shown by `ClosedPathTests`).

### 11.5 Corrections to earlier sections

- Section 3's "Runtime `privileges: []` census" is inaccurate: the manifest `role_state` entry for the Runtime has no `privileges` key, and the Installer contract tolerates direct Runtime grants (`RealSchemaLegacyProductTests`, design P8). They are **no longer tolerated as a pass**: they are open security findings.
- The pre-Installer count of effective Runtime EXECUTE is 93; after the objects phase it is 92 of 93.
- An earlier local draft (`3c6234f`) treated the 92 routines as a reviewed ledger that passed in normal mode and failed only in strict mode; that is superseded by 11.1.

### 11.6 DQ-10-B reconciliation

DQ-10-B is **APPROVED (2026-11-22)** in `docs/decisions/CATALOG_COMMERCE_DECISION_REGISTER.md` ([authority reconciliation](CATALOG_C8_1_DQ10_B_AUTHORITY_RECONCILIATION_2026-12-07.md)). Earlier "DQ-10 unresolved" wording is superseded for the architecture selection only. It does **not** close C8.1: coordinators, per-operation EXECUTE surface, signed-operation and ordinary-workflow proof, and the blockers below remain open.

### 11.7 Test evidence (local; PostgreSQL 18.6, PostGIS 3.6.4, pgsodium `a8b8a27`; PG/PostGIS built from source — not the CI runner)

Final code; base `0281c3f74cfff866c3a35316c6baa30151e195c4` plus the local commit chain. **No GitHub Actions run exists for it.**

| Suite | Fixture | Result |
|---|---|---|
| `test_runtime_effective` (new) | real migrated schema | 53 passed |
| new module + v6 + stage6 census/hardening/preflight/drills | synthetic | 93 passed, 9 skipped |
| `test_installer`, `test_key_registry` | synthetic | 155 passed, 1 skipped |
| `test_command_ledgers` | synthetic | 65 passed |
| `test_signed_command`, `test_installer_v5` | synthetic | 108 passed |
| `test_real_schema_contract`, `_signed_command`, v6, census, preflight, v5 | real | 98 passed, 1 skipped |
| `test_installer` | real | 87 passed, 15 skipped |
| `test_key_registry`, `test_command_ledgers` | real | 133 passed |
| `test_real_schema_django_adapter` (unprivileged runner, real `sudo`) | real | 2 passed |
| Django lock-order + signed Product Create | PG 18.6 + PostGIS | 48 passed |
| Django `test_attribute_trigger_lock_order`, `test_category_transfer` (0050), `test_review_workflow` | PG 18.6 + PostGIS | 36 passed |

The workflow's Phase 3 CLI block (install, verify → rc 4 + NO-GO banner, verify --integrity-only, re-install, verify → rc 4) was executed locally on the final text and passed. The Installer static tests run inside `test_installer`. `python manage.py check` still reports the pre-existing `models.E034` note.

### 11.8 Remaining C8.1 blockers

ORM `SELECT … FOR UPDATE` needs UPDATE privilege; invoker triggers with dependent writes; the 92 open routine findings (87 + 3 + 2) need an owner-approved Installer-managed ACL change, the helpers additionally need the DQ-10-B coordinators; direct Runtime grants (the approved `provision_runtime_v1.sql` adds 6 `SELECT` findings); orphan removal; 11 FK SCC transaction-path closure; 45 partial-unique-index writer/test mapping; rows 6/12; coordinator inventory under DQ-10-B.

## 12. Addendum 2026-12-09 — PostgreSQL 17+ `MAINTAIN` table privilege (independent-audit finding closed)

**Finding.** `RUNTIME_TABLE_PRIVILEGES` checked SELECT, INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES and TRIGGER but not `MAINTAIN` (VACUUM, ANALYZE, CLUSTER, REFRESH MATERIALIZED VIEW, REINDEX, LOCK TABLE).
Reproduced on PostgreSQL 18.6 before the fix: after `GRANT MAINTAIN ON public.catalog_category TO pinmarket_runtime`, `has_table_privilege(...,'MAINTAIN')` was `true` while the verifier still reported `tables=0` (the NO-GO banner was visible only because of the 92 routine findings, which hid the gap); `GRANT pg_maintain TO pinmarket_runtime` was caught only by the closed-membership census, not by the effective check.

**Fix (verification only; nothing is revoked).** `MAINTAIN` is added to the single central definition `build_manifest.RUNTIME_TABLE_PRIVILEGES` (now eight privileges); `900_verify.sql` reads the list from `table_policy.privileges` and holds no list of its own, so no SQL change was needed. The sequence privileges (USAGE, SELECT, UPDATE), the routine EXECUTE policy, DQ-10-B and provisioning are untouched.

**Coverage.** `MAINTAIN` is checked with `has_table_privilege` on all **49** in-scope tables, so every effective path is covered: a direct grant to the Runtime (an open security finding, exit 4), PUBLIC and role membership / inheritance including the predefined role `pg_maintain` (integrity failure, `VERIFY FAILED`, exit 1). Strict mode lists each table. A grant on one table, several, or all 49 is reported table by table.

**Tests** (`tests/test_runtime_effective.py::MaintainPrivilegeTests` and static tests; real PostgreSQL 18.6 and synthetic fixture): baseline produces no new finding; direct, PUBLIC, intermediate-role and `pg_maintain` grants are detected; all 49 tables covered; revoking in the disposable database clears each finding; `verify` (default, `--detail`, `--integrity-only`, strict, also while failing) changes no ACL, membership or data; `--integrity-only` is never a security pass; a static test enforces one central list and no stale seven-privilege list in code, SQL or tests. **Negative control:** the same tests fail (9 failures) against the pre-fix manifest builder.

**Scope note.** Installer-managed tables such as `catalog_security.*` already have an exact ACL census; a `MAINTAIN` grant there is reported as `ACL drift` (measured), so they needed no change. C8.1 remains **OPEN / BLOCKING — NO-GO**; C8.2 remains blocked.
