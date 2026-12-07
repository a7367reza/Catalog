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
