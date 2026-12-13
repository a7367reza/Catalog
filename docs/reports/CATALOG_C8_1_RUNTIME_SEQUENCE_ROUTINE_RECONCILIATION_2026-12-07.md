# C8.1 Runtime Sequence and Routine Reconciliation — 2026-12-07

## Disposition

**Bounded source reconciliation completed; C8.1 remains OPEN / BLOCKING — NO-GO. C8.2 remains blocked.** This report advances the prior checkpoint by mapping all 49 captured identity sequences to their owning tables and source-observed insert paths, reviewing all five routines outside the captured non-internal trigger set, and reconciling the current F1 verifier's actual narrow privileges. It does not approve a Runtime grant model or a change to database security.

## Provenance

- Repository: `a7367reza/Catalog`
- Reviewed branch: `f1/installer-v6-implementation`
- Reviewed head before this report: `09453901ba7930326064b384654aee3c471c4b48`
- Base: `main` at `5a6ccd019de8115b7799a325c15b81fc1606a818`
- Post-0050 inventory: workflow [47701464534](https://github.com/a7367reza/Catalog/actions/runs/47701464534), artifact 16009387090; PostgreSQL 18.6 / PostGIS 3.6.4; Catalog migrations 0001–0050 and Measurement 0001–0004.
- Source-only review. No local Working Tree, live database, SQL session, migration, or target environment was accessed.

## 1. Exact sequence consumer reconciliation

The inventory establishes 49 sequences, all identity-owned by the listed primary-key columns and owned by `pinmarket_owner`. The table below maps each sequence to the source-observed insert operation. This is a writer/callsite map, **not** a grant list: a Django service call does not imply that Runtime should receive direct sequence USAGE, and the identity default's actual privilege behavior must be tested under the intended caller.

| Sequence | Owning table | Source-observed insert consumer |
|---|---|---|
| `catalog_attributechoice_id_seq` | `catalog_attributechoice` | create_attribute_choice() — catalog/services/revisions.py |
| `catalog_attributechoicerevision_id_seq` | `catalog_attributechoicerevision` | create_attribute_choice_revision() — catalog/services/revisions.py |
| `catalog_attributedefinition_id_seq` | `catalog_attributedefinition` | create_attribute_definition() — catalog/services/revisions.py |
| `catalog_attributedefinitionrevision_id_seq` | `catalog_attributedefinitionrevision` | create_attribute_definition_revision() — catalog/services/revisions.py |
| `catalog_attributevaluechoice_id_seq` | `catalog_attributevaluechoice` | set_attribute_value_choices() — catalog/services/attribute_values.py |
| `catalog_brand_id_seq` | `catalog_brand` | create_brand() — catalog/services/brands.py |
| `catalog_brandalias_id_seq` | `catalog_brandalias` | create_brand_alias() — catalog/services/brands.py |
| `catalog_brandrevision_id_seq` | `catalog_brandrevision` | create_brand_revision() — catalog/services/brands.py |
| `catalog_catalogauditevent_id_seq` | `catalog_catalogauditevent` | record_catalog_event() — catalog/services/audit.py |
| `catalog_catalogmediausage_id_seq` | `catalog_catalogmediausage` | add_catalog_media_usage() — catalog/services/media.py (remove path deletes) |
| `catalog_catalogoutboxevent_id_seq` | `catalog_catalogoutboxevent` | record_catalog_event() — catalog/services/audit.py |
| `catalog_catalogpermission_id_seq` | `catalog_catalogpermission` | Versioned migrations/fixtures; no ordinary service writer identified |
| `catalog_catalogpublicationgroup_id_seq` | `catalog_catalogpublicationgroup` | create_catalog_publication_group() — catalog/services/publication.py |
| `catalog_catalogpublicationgroupmember_id_seq` | `catalog_catalogpublicationgroupmember` | create_catalog_publication_group() — catalog/services/publication.py |
| `catalog_catalogreviewdecision_id_seq` | `catalog_catalogreviewdecision` | decide_catalog_review() — catalog/services/review.py |
| `catalog_catalogreviewrequest_id_seq` | `catalog_catalogreviewrequest` | submit_catalog_revision()/submit_catalog_identity_lifecycle() — catalog/services/review.py |
| `catalog_catalogroleassignment_id_seq` | `catalog_catalogroleassignment` | grant_catalog_role()/bootstrap — catalog/services/authorization.py and management command |
| `catalog_catalogrolepermission_id_seq` | `catalog_catalogrolepermission` | Versioned migrations/fixtures; no ordinary service writer identified |
| `catalog_catalogscope_id_seq` | `catalog_catalogscope` | get_or_create_catalog_scope() — catalog/services/authorization.py |
| `catalog_category_id_seq` | `catalog_category` | create_category() — catalog/services/revisions.py |
| `catalog_categoryattribute_id_seq` | `catalog_categoryattribute` | create_category_attribute() — catalog/services/revisions.py |
| `catalog_categoryattributechoice_id_seq` | `catalog_categoryattributechoice` | create_category_attribute() — catalog/services/revisions.py |
| `catalog_categoryrevision_id_seq` | `catalog_categoryrevision` | create_category_revision() — catalog/services/revisions.py |
| `catalog_gtinassignment_id_seq` | `catalog_gtinassignment` | approve_gtin_change_request() — catalog/services/gtin.py |
| `catalog_gtinchangeevent_id_seq` | `catalog_gtinchangeevent` | _event() from GTIN request/approve/reject/cancel paths — catalog/services/gtin.py |
| `catalog_gtinchangerequest_id_seq` | `catalog_gtinchangerequest` | request_gtin_*() — catalog/services/gtin.py |
| `catalog_gtincurrentassignment_id_seq` | `catalog_gtincurrentassignment` | approve_gtin_change_request() — catalog/services/gtin.py (create/delete pointer) |
| `catalog_gtinidentifier_id_seq` | `catalog_gtinidentifier` | _identifier() get_or_create — catalog/services/gtin.py |
| `catalog_packagetype_id_seq` | `catalog_packagetype` | create_package_type() — catalog/services/variant_packages.py |
| `catalog_product_id_seq` | `catalog_product` | create_product() — catalog/services/revisions.py; signed path via catalog_security.consume_signed_command |
| `catalog_productattributevalue_id_seq` | `catalog_productattributevalue` | set_attribute_value() — catalog/services/attribute_values.py |
| `catalog_productcategoryassignment_id_seq` | `catalog_productcategoryassignment` | INITIAL: Product AFTER INSERT trigger; TRANSFER: no production writer found. F1 writer role has explicit sequence USAGE. |
| `catalog_productcategorytransfer_id_seq` | `catalog_productcategorytransfer` | No production SUBMIT service found; DB guard/test fixtures only |
| `catalog_productcategorytransferdecision_id_seq` | `catalog_productcategorytransferdecision` | No production DECIDE service found; DB guard/test fixtures only |
| `catalog_productmodel_id_seq` | `catalog_productmodel` | create_product_model() — catalog/services/revisions.py |
| `catalog_productmodelattributevalue_id_seq` | `catalog_productmodelattributevalue` | set_attribute_value() — catalog/services/attribute_values.py |
| `catalog_productmodelrevision_id_seq` | `catalog_productmodelrevision` | create_product_model_revision() — catalog/services/revisions.py |
| `catalog_productrelationship_id_seq` | `catalog_productrelationship` | create_product_relationship_revision() — catalog/services/relationships.py |
| `catalog_productrelationshiprevision_id_seq` | `catalog_productrelationshiprevision` | create_product_relationship_revision() — catalog/services/relationships.py |
| `catalog_productrevision_id_seq` | `catalog_productrevision` | create_product_revision() — catalog/services/revisions.py |
| `catalog_productvariant_id_seq` | `catalog_productvariant` | create_product_variant() — catalog/services/revisions.py |
| `catalog_productvariantattributevalue_id_seq` | `catalog_productvariantattributevalue` | set_attribute_value() — catalog/services/attribute_values.py |
| `catalog_productvariantrevision_id_seq` | `catalog_productvariantrevision` | create_product_variant_revision() — catalog/services/revisions.py |
| `catalog_saleunit_id_seq` | `catalog_saleunit` | Migration 0046 data-copy/sequence reset; generic SaleUnitAdmin add/change surface; no dedicated service |
| `catalog_variantpackage_id_seq` | `catalog_variantpackage` | create_variant_package() — catalog/services/variant_packages.py |
| `catalog_variantpackagerevision_id_seq` | `catalog_variantpackagerevision` | create_variant_package_revision() — catalog/services/variant_packages.py |
| `measurement_measurementdimension_id_seq` | `measurement_measurementdimension` | Versioned seed/migration reference data; no production service writer found |
| `measurement_measurementunit_id_seq` | `measurement_measurementunit` | create_measurement_unit() — measurement/services.py |
| `measurement_measurementunitrevision_id_seq` | `measurement_measurementunitrevision` | create_measurement_unit_revision() — measurement/services.py |

Machine-readable row set: [49-sequence consumer CSV](data/CATALOG_C8_1_SEQUENCE_CONSUMER_RECONCILIATION_2026-12-07.csv).

### Privilege evidence and implications

The disposable post-0050 inventory reports:
- Runtime: 0/49 effective USAGE, SELECT and UPDATE.
- Migrator: 0/49 effective USAGE, SELECT and UPDATE.
- Verifier: 0/49 effective USAGE, SELECT and UPDATE.
- Owner: 49/49 for each sequence privilege.
- No default-privilege rows were captured.
- The Installer separately grants explicit USAGE on `catalog_productcategoryassignment_id_seq` to `pinmarket_initial_history_writer`, the NOLOGIN SECURITY DEFINER trigger owner.

The F1 manifest's current Product-create path is narrower than a blanket sequence grant: Runtime receives EXECUTE only on `catalog_security.consume_signed_command(bytea,bytea)`; the NOLOGIN verifier has the required Product/authority column privileges and no Catalog sequence grant in the manifest; the dedicated history writer has explicit USAGE on the INITIAL-assignment sequence. The integrated real-schema Django adapter E2E passed in workflow [47805569218](https://github.com/a7367reza/Catalog/actions/runs/47805569218) on tested source SHA `31435d741c205c68a2c12af369c26033e4314220`.

This is positive evidence for that one signed Product-create path only. It does not establish sequence privileges for ordinary Django writers on the other 48 sequences, nor prove that all identity insert paths behave identically. Do not grant `USAGE ON ALL SEQUENCES` or infer direct Runtime sequence access from the table inventory.

### Sequence-specific unresolved items

1. Verify each ordinary insert path under its intended non-owner principal, including identity generation and rollback behavior; sequence advancement is not rolled back like ordinary row changes.
2. Separate direct Runtime service writes from fixed verifier writes, trigger-owner writes, worker writes, and owner/migration seeds.
3. Keep the ProductCategoryAssignment initial-history sequence as the only explicit domain-sequence grant currently present in the Installer writer role; do not broaden it.
4. Treat Category Transfer tables as no-production-writer gaps until C8.1 and the separate C8.2 authorization gates are closed.
5. Treat Catalog SaleUnit as a special migration/admin surface: migration 0046 preserves source IDs and explicitly resets the sequence; `catalog/admin.py` registers generic ModelAdmin add/change, but there is no dedicated domain service. Its operational authorization is not established.

## 2. Five non-trigger-attached routines — source disposition

The inventory reports 93 Catalog/Measurement functions, all SECURITY INVOKER, owned by `pinmarket_owner`, with NULL `proacl`; effective EXECUTE therefore comes from PostgreSQL's default PUBLIC EXECUTE. 88 are attached to the captured non-internal triggers. The remaining five were source-reviewed:

| Routine | Source finding | Current classification | Open control question |
|---|---|---|---|
| `catalog_category_is_valid_published_leaf_fn(bigint)` | Defined in Catalog 0039; called by the Product Category Transfer aggregate and decision guard functions, which are trigger-attached and replaced/serialized by 0041 | Internal helper for trigger execution; no ordinary Django direct call identified | Preserve exact invocation from trigger functions while removing unnecessary PUBLIC direct-call exposure; prove helper EXECUTE for the effective invoker |
| `catalog_effective_category_attribute(bigint,bigint)` | Defined in Catalog 0009; called from the attribute-value integrity trigger function, with later guard replacements in 0043/0048 | Internal read helper for trigger validation; no ordinary Django direct call identified | Determine exact role/function EXECUTE needed by the trigger invoker and test after any ACL tightening |
| `catalog_gtin_event_immutable_fn()` | Defined and attached in Catalog 0015; Catalog 0016 replaces the event trigger to call `catalog_gtin_event_guard_fn()` but does not drop the old function | Orphaned legacy trigger function; no active trigger attachment or ordinary application call identified in the captured source | Candidate for PUBLIC EXECUTE revocation and eventual removal only after exact-schema verification and reverse-migration compatibility review |
| `catalog_normalize_brand_alias_fn(text)` | Defined in Catalog 0026 and called by the attached `catalog_brand_alias_normalization_guard_fn()` | Internal helper for trigger normalization; no ordinary Django direct call identified | Preserve trigger invocation while narrowing unnecessary PUBLIC direct-call exposure |
| `measurement_sale_unit_identity_guard_fn()` | Defined and attached to `measurement_saleunit` in Measurement 0002; Measurement 0004 deletes that model/table after Catalog 0046 takes ownership | Orphaned legacy trigger function after table removal; no current trigger attachment or ordinary application call identified | Candidate for PUBLIC EXECUTE revocation and eventual removal only after confirming no restored legacy schema/reverse migration depends on it |

**Important:** “not attached to a trigger” does not automatically mean “safe to drop.” The three helpers are called by attached trigger routines; their EXECUTE behavior must continue to work for the effective invoker. The two orphan trigger functions are residual migration objects, but cleanup must account for reverse migrations and restore-equivalent verifier behavior. No ACL or function was changed in this pass.

## 3. Actual F1 role boundary — current Installer manifest

The current v6 manifest and `020_objects.sql` show a specific implemented boundary for Product Create:

- Runtime is LOGIN but receives only `USAGE` on `catalog_security` and EXECUTE on `catalog_security.consume_signed_command(bytea,bytea)` for this domain operation. It is not granted direct Catalog table/sequence DML.
- Verifier is NOLOGIN. It owns the fixed verifier routines and receives a narrow set of SELECT/column INSERT/column UPDATE privileges needed by that operation. In particular, UPDATE on selected identity columns is used to satisfy row-lock privilege requirements for the verifier's lock protocol; it is not a blanket table UPDATE grant.
- The verifier has narrowly scoped authority reads and uses the verifier-owned SECURITY DEFINER command function; Runtime cannot SET ROLE to the verifier.
- The initial-history trigger is SECURITY DEFINER owned by separate NOLOGIN `pinmarket_initial_history_writer`, with fixed `pg_catalog, public, pg_temp` search_path, owner-only function EXECUTE, Product SELECT, assignment INSERT, and explicit assignment-sequence USAGE. It is denied Product INSERT and assignment SELECT/UPDATE/DELETE.
- The integrated F1 run above proves this signed Product-create path at the tested source snapshot. It does not prove ordinary Runtime ORM writes for other Catalog/Measurement operations.

This is evidence that a narrow fixed-verifier boundary is already implemented for one operation. The later consolidated decision register records DQ-10-B as APPROVED: typed operation/table-specific SECURITY DEFINER lock coordinators and signed writes, exact Runtime EXECUTE grants, and verifier-owned trigger writes. Product Create is still only one implemented operation; the approved architecture does not imply coverage for other service families. F-01 remains a distinct identifier and is now a contract-to-implementation reconciliation task where it conflicts with DQ-10-B.

## 4. Row-lock decision space — evidence, not approval

Current Django service source has `select_for_update()` in at least:
- `catalog/services/authorization.py`
- `catalog/services/category_transfer.py`
- `catalog/services/gtin.py`
- `catalog/services/revisions.py`
- `catalog/services/publication.py`
- `catalog/services/review.py`
- `catalog/services/media.py`
- `measurement/services.py`

PostgreSQL requires UPDATE privilege on a relation targeted by `SELECT FOR UPDATE`, in addition to SELECT. The disposable SELECT-only Runtime proof returns SQLSTATE 42501. The current F1 verifier avoids broad UPDATE through selected column-level grants under a NOLOGIN fixed verifier; ordinary Runtime does not inherit those privileges.

Historical alternatives below are superseded where they conflict with the approved DQ-10-B architecture. They are retained as provenance, not current options for a new owner decision:
1. **Typed fixed SECURITY DEFINER lock/write operations:** preserve Runtime's EXECUTE-only interface, but define operation-specific SQL routines, lock order, and Audit/Outbox atomicity. This extends the current Product-create pattern and requires signer/verifier/authorization review.
2. **Narrow Runtime lock-only column privileges:** grant UPDATE on a non-business column (often a key column) only if the schema has a proven immutable-key guard that rejects any actual value change, and prove the principal cannot modify any other column. No such complete guard/test matrix has been demonstrated across all lock targets; this option is not approved.
3. **Separate Governance executor:** keep ordinary web Runtime distinct from a trusted write executor. This is the alternate F-01 trust boundary; transaction propagation, actor identity, signer isolation and atomicity need explicit design before selection.
4. **Advisory-lock redesign:** replace row-lock dependencies only where stable lock keys and a complete cross-service/trigger lock graph can be proven. This is not a shortcut around existing database constraints and would require broad source/test changes.

DQ-10-B selects the typed fixed SECURITY DEFINER coordinator and signed-operation direction. This does not authorize implementation or rollout by itself; no additional column UPDATE grants, role memberships, target ACL changes, or executor process are authorized by this evidence checkpoint.

## 5. Open-decision/document reconciliation

**Superseded status correction (2026-12-07):** `docs/decisions/CATALOG_COMMERCE_DECISION_REGISTER.md` contains the canonical DQ-10-B — APPROVED (2026-11-22) decision. It selects typed SECURITY DEFINER lock coordinators and signed write operations. DQ-10-B and F-01 are distinct identifiers; where older F-01 alternatives conflict, DQ-10-B governs. The residual task is implementation-contract reconciliation, not a pending choice between architectures. See `CATALOG_C8_1_DQ10_B_AUTHORITY_RECONCILIATION_2026-12-07.md` and `CATALOG_C8_1_OPERATION_COORDINATOR_COVERAGE_MATRIX_2026-12-07.md`.

## 6. Remaining C8.1 evidence gates

1. Complete the per-operation, per-table/column direct privilege matrix for all Catalog/Measurement services, including the row-lock target and no-op/PK-update abuse tests.
2. Verify all 49 sequence consumers against actual PostgreSQL identity behavior for each intended caller. The attached CSV records source entrypoints but deliberately leaves privilege disposition open.
3. Reconcile the 88 trigger-attached functions, their nested helper EXECUTE requirements, and the two orphan trigger functions against actual trigger attachments and reverse migrations.
4. Map all 45 partial unique predicates to exact writer, savepoint/error handling, concurrency test, exact tested SHA and run. Existing five concurrent tests do not constitute all-45 acceptance.
5. Complete concrete transaction-prefix and deferred COMMIT/ROLLBACK analysis for the 171 FKs and two inbound Commerce edges; 11 referential SCCs are not deadlock proof.
6. Freeze typed per-operation contracts under approved DQ-10-B, including signer/Actor binding, authorization scope, lock order, exact mutation and Audit/Outbox atomicity.
7. Prove positive ordinary workflows and negative direct DML under the actual candidate Runtime/Verifier identities on the real migrated disposable schema.

## 7. Explicit boundaries

- No tests/workflows were run for this read-only source/document reconciliation.
- The existing F1 workflow [47805569218](https://github.com/a7367reza/Catalog/actions/runs/47805569218) was reviewed; all three jobs passed on tested source SHA `31435d741c205c68a2c12af369c26033e4314220`.
- No application code, migration, SQL, Installer manifest, role, grant, revoke, default ACL, trigger, function, key, feature flag, database or deployment was changed.
- `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`.
- PR #21 remains OPEN / DRAFT / NOT MERGED. No merge to `main` is authorized.
- C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked; C8.3 and C9 remain incomplete.

## Next action

The operation-to-coordinator coverage matrix is now recorded in `CATALOG_C8_1_OPERATION_COORDINATOR_COVERAGE_MATRIX_2026-12-07.md`. Next, freeze typed contracts for each uncovered operation under DQ-10-B, then implement and prove exact non-owner Runtime workflows and denied direct DML. Do not reopen the superseded architecture choice.


## 8. Exact F1 Product-create capability slice from the v6 manifest

This section records the current manifest's operation-specific privilege contract; it is not a general Catalog Runtime grant matrix.

### Runtime principal
Required privileges in manifest:
- `schema catalog_security:USAGE`
- `function catalog_security.consume_signed_command(p_envelope bytea, p_signature bytea):EXECUTE`

The manifest explicitly denies Runtime access to verifier internals, the managed trigger function, domain table DML, and public schema CREATE. Runtime has no direct Catalog/Measurement table or sequence grant in this operation slice.

### Verifier principal — exact domain column privileges

The manifest's current `pinmarket_verifier` domain privileges are:
- `column public.accounts_user.id:SELECT`
- `column public.accounts_user.id:UPDATE`
- `column public.accounts_user.is_active:SELECT`
- `column public.catalog_catalogpermission.code:SELECT`
- `column public.catalog_catalogpermission.id:SELECT`
- `column public.catalog_catalogroleassignment.id:SELECT`
- `column public.catalog_catalogroleassignment.id:UPDATE`
- `column public.catalog_catalogroleassignment.is_active:SELECT`
- `column public.catalog_catalogroleassignment.role:SELECT`
- `column public.catalog_catalogroleassignment.scope_id:SELECT`
- `column public.catalog_catalogroleassignment.user_id:SELECT`
- `column public.catalog_catalogrolepermission.permission_id:SELECT`
- `column public.catalog_catalogrolepermission.role:SELECT`
- `column public.catalog_catalogscope.category_id:SELECT`
- `column public.catalog_catalogscope.id:SELECT`
- `column public.catalog_catalogscope.scope_type:SELECT`
- `column public.catalog_category.id:SELECT`
- `column public.catalog_category.id:UPDATE`
- `column public.catalog_product.category_id:INSERT`
- `column public.catalog_product.created_at:INSERT`
- `column public.catalog_product.created_by_id:INSERT`
- `column public.catalog_product.id:SELECT`
- `column public.catalog_product.lifecycle_status:INSERT`
- `column public.catalog_productcategoryassignment.assignment_type:SELECT`
- `column public.catalog_productcategoryassignment.id:SELECT`
- `column public.catalog_productcategoryassignment.product_id:SELECT`
- `schema public:USAGE`

The UPDATE column grants used for row-lock compatibility are exactly:
- `catalog_category.id:UPDATE` — `SELECT ... FOR UPDATE` on the requested Category.
- `accounts_user.id:UPDATE` — `SELECT ... FOR SHARE` on the Actor row.
- `catalog_catalogroleassignment.id:UPDATE` — `SELECT ... FOR UPDATE` on candidate authority Assignment rows.

The verifier's authority lock helper in `020_objects.sql` acquires Category → Actor → candidate RoleAssignment rows (ordered by Assignment ID). Command and nonce advisory locks precede this row-lock prefix. This is a narrow, NOLOGIN, SECURITY DEFINER operation; Runtime cannot assume this role and cannot call the lock helper directly. The Product row is inserted by the verifier but is not part of this authority lock prefix.

### Initial-history writer principal

Manifest privileges:
- `schema public:USAGE`
- `sequence public.catalog_productcategoryassignment_id_seq:USAGE`
- `table public.catalog_product:SELECT`
- `table public.catalog_productcategoryassignment:INSERT`

This separate NOLOGIN role is the only domain role with explicit USAGE on `catalog_productcategoryassignment_id_seq`. It reads Product and inserts the INITIAL history row; it cannot insert Product or read/update/delete assignment history.

### Acceptance boundary

Workflow [47805569218](https://github.com/a7367reza/Catalog/actions/runs/47805569218) passed all three jobs on tested code SHA `31435d741c205c68a2c12af369c26033e4314220`, including the real-schema Django adapter E2E under Runtime. This supports the exact Product-create slice above. It does not prove the same pattern for ordinary ORM services, GTIN, Media, Publication, Review, Measurement, Audit/Outbox, or Category Transfer.
