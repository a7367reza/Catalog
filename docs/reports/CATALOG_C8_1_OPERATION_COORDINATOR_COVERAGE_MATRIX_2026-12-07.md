# C8.1 Operation-to-Coordinator Coverage Matrix — 2026-12-07

## Disposition

**The 73 ORM lock callsites have been grouped into 12 operation families and reconciled against the approved DQ-10-B contract. The matrix is a design/coverage inventory, not an implementation plan authorized for automatic execution. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.**

The core result is that the current Installer exposes one Runtime operation entrypoint, `catalog_security.consume_signed_command(bytea,bytea)`, and one narrowly proven Product Create flow. The current ordinary Django services still contain 73 direct `select_for_update()` callsites. They are not automatically protected by the Product Create verifier. No per-operation fixed coordinator coverage for these 12 families was evidenced in the reviewed source.

DQ-10-B is owner-approved and normative: typed operation/table-specific SECURITY DEFINER lock coordinators and signed write operations, fixed safe search_path, non-login verifier ownership, locks held in the caller's transaction, post-lock revalidation, exact Runtime EXECUTE grants, and verifier-owned trigger-maintained writes. No broad Runtime table UPDATE grants are an acceptable substitute.

## 1. Source and evidence boundary

- Repository: `a7367reza/Catalog`
- Branch reviewed: `f1/installer-v6-implementation`
- PR #21 HEAD at inspection: `bf85ac2a188d74dd9baf78906539f2cbdbf4ec1e`
- Main base: `5a6ccd019de8115b7799a325c15b81fc1606a818`
- Base callsite inventory: `docs/reports/data/CATALOG_C8_1_ORM_SELECT_FOR_UPDATE_CALLSITE_MAP_2026-12-07.csv` (73 rows, 12 service modules)
- Lock/trigger expansion: `CATALOG_C8_1_LOCK_TARGET_EXPANSION_CHECKPOINT_2026-12-07.md`
- FK graph: `CATALOG_C8_1_POST_0050_LOCK_GRAPH_INVENTORY_2026-12-06.md`
- Approved architecture: `docs/decisions/CATALOG_COMMERCE_DECISION_REGISTER.md`, DQ-10-B.
- No local Working Tree or target database was accessed. No generated SQL was captured in this pass.

The 73 count is the number of explicit ORM callsites, not the number of distinct physical relations or complete SQL lock targets. Default Django `select_for_update()` can lock joined rows; the full generated SQL/query graph remains unproven for paths without explicit `of=("self",)`.

## 2. Operation-family coverage matrix

The coordinator labels below are **descriptive coverage IDs only**, not proposed PostgreSQL function names and not evidence that those functions exist. A coordinator must be a fixed typed operation contract that acquires the required locks and executes/revalidates the associated signed mutation within the same outer transaction. Do not implement generic table/column/SQL/lock-mode arguments.

| Coverage ID (descriptive) | Current service operations / ORM calls | Source-observed lock targets | DQ-10-B implementation disposition |
|---|---|---|---|
| AUTH — Scope / role / target authorization | `require_catalog_permissions`, `_catalog_scope_authority`, `_lock_scope_target_identity`, `get_or_create_catalog_scope`, `grant_catalog_role`, `_lock_authority_and_target_assignments`, `revoke_catalog_role` (12 callsites) | CatalogRoleAssignment, CatalogScope, Category, VariantPackage, bounded dynamic targets: AttributeDefinition, AttributeChoice, Brand, ProductRelationship; authority reads include Actor/User | **Not covered by Product Create.** Needs separate typed Scope/Role/authorization operations with fixed target-kind allowlist, actor binding, deterministic Scope/Assignment/identity lock order, and revocation revalidation. |
| CATEGORY — Category/revision and product identity creation | `create_category_revision`, `create_product`, `create_product_model`, `create_product_variant`, `create_product_revision`, `create_product_model_revision`, `create_product_variant_revision` (10 callsites) | Category, Product, ProductModel, ProductVariant, BrandRevision, MeasurementUnit; Product → Model → Variant identity chain | **Partial overlap only.** Signed Product Create covers one narrow Category/Actor/RoleAssignment prefix and Product insertion. Other creation/revision operations lack evidenced fixed signed operation contracts. |
| ATTRIBUTE-DEF — Definition/choice/category-attribute revisions | `create_attribute_definition_revision`, `create_attribute_choice`, `create_attribute_choice_revision`, `create_category_attribute` (6 callsites) | AttributeDefinition, MeasurementUnit, AttributeChoice, CategoryRevision | **Not covered by Product Create.** Requires typed definition/choice/configuration write contracts; include MeasurementUnit validation and revision ownership rechecks. |
| PUBLICATION — Publication group create/publish | `_validate_dependencies`, `create_catalog_publication_group`, `publish_catalog_publication_group` (9 callsites) | Dynamic revision classes and owner identities; CatalogReviewRequest, Category, CatalogPublicationGroup, CatalogPublicationGroupMember | **Not covered.** Must close exact revision registry and owner-type allowlist, review/group lock order, dependency revalidation, and atomic publication/Audit/Outbox effects. |
| REVIEW — Submit/start/decide/withdraw | `submit_catalog_revision`, `start_catalog_review`, `decide_catalog_review`, `withdraw_catalog_review` (5 callsites) | Dynamic revision class; CatalogReviewRequest | **Not covered.** Needs fixed review-state transition operations, actor/assignment revalidation, and atomic Audit/Outbox. Preserve already passing independent-connection schedules. |
| MEDIA — Attach/remove Catalog media | `add_catalog_media_usage`, `remove_catalog_media_usage` (5 callsites) | Dynamic Catalog revision owner, MediaAsset, MediaDerivative, CatalogMediaUsage | **Not covered; cross-app boundary.** Requires coordinated media rights/derivative state and Catalog Usage writes. Existing independent-connection lock-order evidence is service-level only, not proof under Runtime's intended DB identity. |
| LIFECYCLE — Product-family identity status | `lock_identity_set` (3 callsites) | Product, ProductModel, ProductVariant in Product → Model → Variant order | **Not covered as a standalone write contract.** Must be composed into the exact operations that change lifecycle state; do not expose a generic identity-lock API without typed operation semantics. |
| MEASUREMENT — Unit revision and activation | `create_measurement_unit_revision`, `publish_measurement_unit_revision`, `activate_measurement_unit`, `deactivate_measurement_unit` (5 callsites) | MeasurementUnitRevision, MeasurementUnit; MeasurementUnit AFTER-trigger updates revision counter/current pointer | **Not covered.** Requires verifier-owned revision/counter/pointer mutation and post-lock revalidation; trigger writes cannot depend on caller-settable GUC state. |
| ATTRIBUTE-VALUE — Typed values/choices | `_lock_attribute_owner_revision_chain`, `set_attribute_value`, `set_attribute_value_choices` (5 callsites) | CategoryRevision, ProductRevision, ProductModelRevision, ProductVariantRevision, Product/ProductModel/ProductVariantAttributeValue typed tables | **Not covered.** Must bind scope to a closed typed value table, validate pinned Definition/Choice revisions after locks, and protect cardinality/integrity trigger side effects. |
| RELATIONSHIP — Relationship revision | `create_product_relationship_revision` (2 callsites) | Product/ProductModel/ProductVariant revision family, Product/ProductModel/ProductVariant identity chain, ProductRelationship | **Not covered.** Must accept two typed endpoint descriptors from a closed enum, lock endpoint revisions in the established typed order, then identity chain and existing relationship, followed by final authorization. |
| VARIANT-PACKAGE — Package identity/revision | `create_variant_package`, `create_variant_package_revision` (4 callsites) | ProductVariant, VariantPackage, PackageType; pinned ProductVariantRevision read/revalidation | **Not covered.** Requires package-specific typed create/revision operations and stable Product → Model → Variant → VariantPackage order. |
| CATEGORY-TRANSFER — Transfer workflow | `lock_category_transfer_endpoints` (1 ORM callsite) plus trigger/guard SQL | Category endpoints, Product, ProductCategoryTransfer, RoleAssignment, Actor | **No Django submit/decide/apply operation exists.** Trigger foundations and lock helpers are not a completed signed workflow. This is the C8.2 dependency and remains blocked until C8.1 closes. |

**Count reconciliation:** the rows above account for all 73 callsites in the 12 source modules. The operation groupings are logical families; the number of independent fixed coordinator contracts may be larger where transaction, authorization, or write semantics differ. Do not assume one generic coordinator per family is automatically safe.

## 3. Existing fixed verifier coverage

The current Installer's `020_objects.sql` establishes a distinct Product Create slice:

- Runtime's single domain entrypoint: `catalog_security.consume_signed_command(bytea,bytea)`.
- The entrypoint is SECURITY DEFINER, owned by the NOLOGIN verifier, revoked from PUBLIC and granted EXECUTE to Runtime.
- The helper `catalog_security.lock_and_select_authority(bigint,bigint)` locks Category → Actor/User → candidate RoleAssignment rows in deterministic order.
- Command/nonce advisory locks precede that authority lock prefix.
- A separate NOLOGIN `pinmarket_initial_history_writer` owns the initial-history trigger path and has narrowly scoped assignment INSERT / sequence USAGE privileges.
- Integrated real-schema Product Create E2E passed on tested source SHA `31435d741c205c68a2c12af369c26033e4314220` in workflow `47805569218`.

This is one accepted operation slice only. It does not supply coordinator coverage for the other 12 operation families, nor prove the current PR HEAD itself has a fresh CI run.

## 4. Trigger and implicit-wait overlay

The operation matrix must be supplemented by these non-ORM dependencies:

| Database path | Lock/write effect | Required DQ-10-B treatment |
|---|---|---|
| Catalog 0038 Product INSERT history | Product row lock; INITIAL ProductCategoryAssignment insert | Preserve the separate verifier-owned history writer; ensure no caller can invoke TRANSFER behavior through this role |
| Catalog 0039/0041 Category Transfer guards | Category endpoints → Product → Transfer aggregate; authority Assignment/Actor reads | Trigger-invoker path is not a replacement for a signed fixed transfer operation; no completed Django transfer workflow exists |
| Catalog 0042 GTIN approval guard | VariantPackageRevision, GTINIdentifier, current/prior assignments | Move protected transition semantics behind the corresponding fixed verifier operation; prove trigger execution identity |
| Catalog 0048/0049 typed AttributeValue guards | Category/Product/Model/Variant revisions and typed value rows | Ensure verifier-owned write path and direct-DML denial; retain cardinality/integrity enforcement |
| Catalog 0050 transfer assignment guard | Category endpoints → Product → ProductCategoryTransfer | Same transfer operation contract; retain sorted lock order and post-lock identity revalidation |
| Measurement 0002 revision triggers | MeasurementUnit lock plus counter/current-pointer UPDATE | Verifier-owned trigger/write path; no caller-settable GUC bypass |
| Commerce → Catalog deferred FKs | StoreProduct → ProductVariant; CommercialPackage → VariantPackage | Not an ORM lock callsite. Trace child insert/update transaction boundaries and commit-time key-share waits; do not invent a coordinator unless a concrete protected mutation requires one |
| Media → Catalog cross-app rows | MediaAsset and MediaDerivative direct row locks in Catalog media service | Must be included in the same principal/transaction proof as CatalogMediaUsage and media rights review |

The post-0050 inventory has 171 initially deferred Catalog/Measurement FKs, 11 non-trivial referential SCCs, 45 partial unique indexes, 49 sequences and 93 routines effectively executable under synthetic Runtime via PUBLIC EXECUTE. These are dependency/evidence counts, not deadlock proof or deployable grant policy.

## 5. Runtime and role mapping

| Caller class | Permitted pattern under approved architecture | Current evidence |
|---|---|---|
| Runtime LOGIN | Exact EXECUTE on each fixed signed operation entrypoint; no direct domain-table DML merely to acquire row locks | Product Create entrypoint only |
| NOLOGIN verifier | Own fixed SECURITY DEFINER coordinator/mutation routines; exact SELECT/column DML needed for that operation; safe search_path; no caller-selected SQL | Product Create verifier path only |
| Dedicated trigger writer | Own one narrow trigger-maintained operation, e.g. INITIAL history; no broader table access or alternate business branch | Initial-history writer exists |
| Owner/Migrator | DDL, migrations, bootstrap and controlled reconciliation only | Existing Installer role boundary |
| Ordinary Django services | Must be adapted to call typed signed operations, or remain disabled until their operation contracts are implemented | 73 direct ORM lock callsites remain in source |

No table/column UPDATE grant matrix is emitted here. The approved approach is fixed operations and exact EXECUTE, not a conversion of 73 row-lock calls into 73 UPDATE grants.

## 6. Existing concurrency schedule status — preserve, do not duplicate

- Passing independent-connection schedules include relationship/publication, VariantPackage/publication, scope/authority, media rights review/attach, and five partial-unique-index cases, as recorded in the existing lock schedule coverage report.
- Schedule 6 (Scope creation vs Category Transfer) remains blocked because no signed Django SUBMIT/DECIDE/APPLY transfer adapter exists.
- Schedule 12 (all schedules under the actual least-privilege Runtime identity) remains blocked by C8.1 verifier/privilege acceptance.
- Do not rerun already passing schedules without a relevant code/contract change. Do not fabricate a transfer service test before its approved typed verifier adapter exists.

## 7. Bounded implementation/acceptance sequence

1. **Freeze operation contracts:** for each row above, specify typed inputs, caller Actor binding, authorization scope, fixed lock order, post-lock revalidation, exact mutation, Audit/Outbox atomicity, verifier owner and EXECUTE grant. No generic coordinator parameters.
2. **Resolve trigger ownership:** enumerate every DML entrypoint that fires trigger writes and move protected side effects to the appropriate verifier-owned fixed path while preserving database integrity constraints.
3. **Close SQL lock target evidence:** capture generated SQL for all default (non-`of=("self",)`) ORM querysets and verify joined-row lock targets. Do not infer from source alone.
4. **Close implicit waits:** add only missing schedules for deferred FK/key-share and unique-index edges, including Commerce inbound writes and commit-time waits.
5. **Implement per-operation signed adapters:** only after each operation contract is explicit; preserve transaction boundaries and existing lock order.
6. **Positive/negative acceptance:** positive Django workflow tests under the exact non-owner Runtime login; negative direct DML/sequence/routine/role escalation tests; rollback/replay and Audit/Outbox atomicity tests.
7. **Formal C8.1 gate:** close all required object ACL, PUBLIC EXECUTE, sequence, verifier, trigger, wait-graph and Runtime tests. Only then unblock C8.2.

## 8. Merge and verification disposition

- PR #21 is OPEN / DRAFT / NOT MERGED. The current head at this audit was `bf85ac2a188d74dd9baf78906539f2cbdbf4ec1e`; base `main` is `5a6ccd019de8115b7799a325c15b81fc1606a818`.
- Compared with tested F1 source SHA `31435d741c205c68a2c12af369c26033e4314220`, current PR HEAD is 56 commits ahead / 0 behind; only documentation and the F1 workflow trigger/comment file differ. No application source, migration, Installer SQL, manifest or test source changed after that tested snapshot.
- Current exact HEAD has no push or pull_request workflow runs, no combined status contexts, and no PR review records. Do not merge until exact-head relevant CI and final review gates are satisfied.
- This report is read-only source/documentation analysis. **No tests/workflows were run.**
- No application code, migrations, Installer SQL, role, grant, revoke, ACL, key, feature flag, target database or deployment changed.
- `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`.
- C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.


## 9. Subsequent PostgreSQL execution evidence — 2026-12-07

The dedicated cross-Scope Grant/Revoke correctness schedules identified as a remaining operation-contract test in this matrix have now been implemented and passed:
- Revoke-first: a Category-scope Grant waits on the grantor's Global Admin authority Assignment and is denied after the second Global Admin commits the revoke.
- Grant-first: the Revoke waits on the authority Assignment; the Grant commits first, then the Revoke commits.

Both tests assert actual PostgreSQL lock waiting, resulting Assignment state, and transactional Audit/Outbox effects. They passed in full F1 workflow [47832412144](https://github.com/a7367reza/Catalog/actions/runs/47832412144), tested SHA 3775c29f9b233e8d871c54f8b9b8688e1e4491e6, containing test source commit 63e4c123bb6dfbe8db6ed58d81aaa2cffef36f10. The selected Django/PostgreSQL suite reports 48 tests OK; the real-schema adapter E2E reports 2 tests OK. The real-schema Installer job passed with 318 tests and the synthetic-schema Installer job passed with 368 tests. All three workflow jobs concluded SUCCESS.

This closes the dedicated cross-Scope Grant/Revoke execution gap in the AUTH family. It does not create any signed operation/coordinator for AUTH, nor does it close the other 11 operation families, trigger-owned writes, global deferred-FK/unique/sequence wait graph, per-object privilege matrix, or actual non-owner Runtime positive/negative acceptance. The current Installer's Product Create operation remains the only integrated fixed Runtime signed domain operation evidenced by the source matrix. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked. No runtime/Installer SQL/role/grant/ACL/key/feature-flag/target DB/deployment change was made.
