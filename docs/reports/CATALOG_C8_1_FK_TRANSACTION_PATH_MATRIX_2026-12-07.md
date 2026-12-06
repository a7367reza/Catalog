# C8.1 FK / Transaction-Path Reconciliation — 2026-12-07

## Disposition

**PARTIAL SOURCE-LEVEL TRANSACTION-PATH MATRIX COMPLETE. C8.1 remains OPEN / BLOCKING — NO-GO. C8.2 remains blocked.**

This read-only analysis is based on official repository `a7367reza/Catalog`, branch `main`, reviewed HEAD `2949c93bd1d90b16623a3de9ba949e3dad8e42a7`. It cross-checks the post-0050 PostgreSQL inventory artifact, the 880-line lock-order source plan, current Django model relationships, service modules, relevant migration trigger definitions, and existing schedule/test records.

No local Working Tree was inspected. No test, workflow, database, SQL, migration, application code, role/grant, signing key, or deployment operation was executed or changed. This is not a PostgreSQL wait-for graph captured from a live connection; the source identifies transaction paths and candidate implicit waits, not proven deadlocks.

## 1. Evidence baseline and interpretation

The post-0050 disposable PostgreSQL artifact records a filtered Catalog + Measurement schema with 49 tables, 171 validated `DEFERRABLE INITIALLY DEFERRED` FKs (all `NO ACTION` on UPDATE/DELETE), 45 partial unique indexes, 123 enabled non-internal triggers, 88 attached trigger functions, 49 sequences, and 93 routines with effective EXECUTE in the synthetic capture. The artifact was produced from Catalog migrations 0001–0050 and Measurement 0001–0004 at migration snapshot `697fba3b74f327975cf08e0a636302e10a5e3ece`; it is historical disposable-CI evidence, not a fresh query against a deployed database.

The 11 non-trivial FK strongly connected components are referential dependency cycles. **SCC membership is not proof of a lock cycle or deadlock.** The key transaction question is whether the actual service/trigger path has already acquired incompatible row locks when a deferred FK check, constraint trigger, unique-index conflict, or trigger-invoked write runs later in the transaction.

The report treats these as separate mechanisms:
- explicit application `SELECT ... FOR UPDATE` locks;
- explicit trigger `FOR UPDATE` / `FOR SHARE` locks;
- FK referential-integrity checks, including deferred checks and possible referenced-row key-share conflicts;
- unique / partial-unique index waits;
- sequence advancement (not a row-lock edge, but a separate transactional/privilege concern);
- trigger-induced dependent writes and their own FK/index/row-lock behavior.

## 2. SCC-by-SCC transaction-path matrix

| # | FK SCC and cyclic core | Current write paths / transaction prefixes | Deferred / implicit wait questions to close | Existing scoped evidence / disposition |
|---:|---|---|---|---|
| 1 | **AttributeDefinition ↔ AttributeDefinitionRevision**: `AttributeDefinition.current_published_revision_id → AttributeDefinitionRevision`; revision `attribute_definition_id → AttributeDefinition`. | `create_attribute_definition()` / `create_attribute_definition_revision()` in `catalog/services/revisions.py`; publication in `catalog/services/publication.py`. AttributeDefinitionRevision also pins MeasurementUnit and MeasurementUnitRevision (cross-SCC edge). | Revision insert references identity; publication updates identity's current-revision pointer. Determine whether commit-time deferred checks wait on an identity/revision tuple already held by another publisher or by a Measurement pinning transaction. Include unique `(attribute_definition, revision_number)` and any concurrent current-pointer transitions. | Service lock prefixes are documented; no SCC-specific commit/rollback wait schedule is recorded. **OPEN at database level.** |
| 2 | **AttributeChoice ↔ AttributeChoiceRevision**: `AttributeChoice.current_published_revision_id → AttributeChoiceRevision`; revision `attribute_choice_id → AttributeChoice`. Choice identity also references AttributeDefinition. | `create_attribute_choice()` / `create_attribute_choice_revision()` and publication. Value-choice writes use `set_attribute_value_choices()`; migrations 0048/0049 define parent-first guards for typed values and AttributeValueChoice. | At commit, test identity↔revision references together with AttributeDefinition ownership and CategoryAttributeChoice references. Separately preserve the corrected AttributeValueChoice trigger order; its direct INSERT can touch AttributeValue and owner revision rows. Partial-unique/cardinality conflicts must not be mistaken for the identity/revision FK cycle. | Migration 0049's MODEL-scope direct-choice INSERT lock-order test passed in historical isolated Actions run #33. PRODUCT, VARIANT and DELETE branches were source-reviewed only. **SCC commit/rollback graph OPEN.** |
| 3 | **Category ↔ CategoryRevision**, plus CategoryRevision self-reference `parent_revision_id → CategoryRevision`; identity pointer references its current revision. | `create_category()` / `create_category_revision()`, category hierarchy revision service, publication and Product revision creation. Parent-edge migration 0035 locks Category identities in sorted PK order; Category Transfer helpers lock sorted source/target Category identities. | Parent-edge updates combine self-FK, Category identity locks, CategoryRevision inserts/updates and current-pointer changes. Include ProductRevision.category_revision FK and CategoryAttribute/Scope target references as cross-domain consumers. Verify commit/rollback after two transactions edit related parent/child categories. | Existing category-parent service schedules and Category identity/Scope schedules are scoped PASS/structural evidence. They do not exercise all deferred-FK commit-time combinations. **OPEN at database level.** |
| 4 | **Brand ↔ BrandRevision**: `Brand.current_published_revision_id → BrandRevision`; revision `brand_id → Brand`. | `create_brand()` / `create_brand_revision()` in `catalog/services/brands.py`; ProductRevision.brand_revision references BrandRevision; publication locks owner identities before final permission Assignment. | Test Brand revision insert and pointer update with ProductRevision creation/publication and alias uniqueness writes. Distinguish unique alias/index waits from the cyclic FK references. | Historical schedule coverage records Brand alias/publication and Product revision/Brand publication concurrency tests. No dedicated deferred-FK COMMIT/ROLLBACK schedule is recorded. **OPEN at database level.** |
| 5 | **Product ↔ ProductRevision**: `Product.current_published_revision_id → ProductRevision`; revision `product_id → Product`. | `create_product()`, `create_product_revision()`, lifecycle and publication services. Product INSERT emits initial ProductCategoryAssignment history through migration 0038 trigger. Product also references Category; ProductRevision references CategoryRevision and optional BrandRevision. | Include the Product initial-history AFTER INSERT dependent write, deferred Category/Brand/Product FKs, unique revision-number index, current pointer transition, and Product-family lifecycle / parent-child operations. Determine whether commit-time FK work conflicts with held Category/Product/revision locks. | Migration 0050's Category Transfer assignment-trigger lock schedule passed in historical isolated Actions run. Product initial assignment history and direct DML denial still require actual Runtime disposition. **OPEN at database level.** |
| 6 | **ProductModel ↔ ProductModelRevision**: `ProductModel.current_published_revision_id → ProductModelRevision`; revision `product_model_id → ProductModel`. | `create_product_model()` / `create_product_model_revision()`; publication. ProductModel references Product; ProductModelRevision references ProductRevision. Product-family identity lock chain is Product → Model → Variant. | Cross-check Product and ProductRevision locks against ModelRevision creation/publication; include deferred parent FK and revision-number uniqueness at COMMIT. A child Model revision can hold Model/revision rows while deferred references validate Product revision. | Existing service-level identity-chain schedules and publication tests are preserved. No dedicated FK commit-time schedule for this SCC. **OPEN at database level.** |
| 7 | **ProductVariant ↔ ProductVariantRevision**: `ProductVariant.current_published_revision_id → ProductVariantRevision`; revision `product_variant_id → ProductVariant`. | `create_product_variant()` / `create_product_variant_revision()`; publication and lifecycle. Variant identity references Product and optional ProductModel; VariantRevision references ProductRevision, optional ProductModelRevision, SaleUnit and MeasurementUnitRevision. Migration 0018 guards Measurement pins. | Include the Product → Model → Variant lock prefix, deferred revision-parent references, SaleUnit/MeasurementUnit identity pin locks, and Commerce StoreProduct inbound references. Check commit ordering where a transaction writes a VariantRevision and another writes Commerce StoreProduct or Product lifecycle state. | Existing Product-family/package publication service schedules and measurement-pin integrity tests exist. Commerce-side transaction schedule and full deferred-FK closure are not evidenced. **OPEN at database level.** |
| 8 | **VariantPackage ↔ VariantPackageRevision**: `VariantPackage.current_published_revision_id → VariantPackageRevision`; revision `variant_package_id → VariantPackage`. | `create_variant_package()` / `create_variant_package_revision()`; GTIN request/approval references VariantPackageRevision. VariantPackage references ProductVariant. Commerce CommercialPackage also references VariantPackage. | Include Package revision insert/pointer publication, GTIN request/approval and current assignment writes, and Commerce CommercialPackage insert/update/delete. Determine exact writer prefix on Commerce side and whether its FK check waits while Catalog publication holds VariantPackage/VariantRevision locks. | VariantPackage creation-vs-publication schedule passed; package-revision service lock prefix has structural proof. No Commerce→VariantPackage transaction schedule or deferred-FK commit proof is recorded. **OPEN at database level.** |
| 9 | **ProductRelationship ↔ ProductRelationshipRevision**: `ProductRelationship.current_published_revision_id → ProductRelationshipRevision`; revision `relationship_id → ProductRelationship`. | `create_product_relationship_revision()` and publication. Relationship revision references source/target Product, ProductModel and ProductVariant identities and their pinned revisions. Entity Scope creation references ProductRelationship identity. | Include multi-endpoint revision pins, endpoint identity ordering, relationship current pointer, replacement/cycle constraints, and deferred FK checks across both endpoint ancestry chains. Distinguish the domain graph-cycle guard from PostgreSQL lock cycles. | Opposite endpoint/member ordering and relationship-edit/Scope schedules have scoped structural/PASS evidence. No full deferred-FK commit-time proof. **OPEN at database level.** |
| 10 | **MeasurementUnit ↔ MeasurementUnitRevision**: `MeasurementUnit.current_published_revision_id → MeasurementUnitRevision`; revision `measurement_unit_id → MeasurementUnit`. | `create_measurement_unit_revision()` / `publish_measurement_unit_revision()` in `measurement/services.py`. Migration 0002's invoker-security triggers update `last_revision_number` after revision INSERT and `current_published_revision_id` on publication. Catalog SaleUnit and ProductVariantRevision / AttributeDefinitionRevision pin Measurement identities/revisions. | Treat the trigger's dependent UPDATE as a write in the same transaction. Analyze sequence/revision-number advancement separately from row locks. Include base-unit partial unique index on MeasurementDimension, Catalog SaleUnit references, and Catalog revision pin checks at COMMIT. | Measurement revision pin tests and a historical base-unit partial-unique race test exist. They do not prove the complete Catalog+Measurement deferred-FK graph or Runtime trigger privileges. **OPEN at database level.** |
| 11 | **GTINAssignment ↔ GTINChangeRequest**: Assignment `request_id → GTINChangeRequest`; request `prior_assignment_id → GTINAssignment`; Assignment also has self-reference `supersedes_id → GTINAssignment`. GTINCurrentAssignment references Identifier, PackageRevision and Assignment. | `request_gtin_assignment/revocation/reassignment/correction()`, `approve_gtin_change_request()`, `reject_gtin_change_request()`; migration 0042 trigger approval path. Service order: request → sorted package revisions → Product-family identities → permission Assignments → sorted current assignment rows; trigger direct-approval order is separately guarded. | Include deferred request↔assignment and supersedes references, GTINCurrentAssignment one-to-one references, three pending-request partial unique indexes, identifier/current-assignment transition, and package revision references. Test both service path and denied direct DML under the final Runtime identity. | Existing GTIN request/approval lock-order and pending-identifier partial-unique tests are present; the source schedule report records scoped service tests. Full deferred-FK and actual Runtime direct-DML proof remains **OPEN**. |

### Interpretation of the matrix

For each identity↔revision pair, the structural cycle exists because the identity points to its current revision while each revision points back to its owning identity. That structural cycle is expected in the domain model and is not itself a defect. The unresolved part is the **transaction schedule**: which rows are already locked when each deferred constraint is checked, what other FKs/indexes/triggers run, and whether two valid concurrent operations can wait on one another.

The table therefore does not label any SCC a deadlock. It records where a concrete COMMIT/ROLLBACK schedule must be either demonstrated safe or rigorously excluded.

## 3. Cross-domain inbound Commerce paths

The post-0050 inventory identifies two inbound, initially deferred, NO ACTION FK edges from Commerce into Catalog:

| Commerce writer-side row | FK target | Catalog-side transaction interaction | Evidence gap |
|---|---|---|---|
| `commerce_storeproduct.product_variant_id → catalog_productvariant.id` | ProductVariant identity (SCC 7) | Commerce insert/update references a Variant identity while Catalog may be publishing a Variant revision, changing lifecycle state, or creating a VariantPackage. | Current `commerce/models.py` confirms the FK, but this review did not establish every production writer callsite or its row-lock prefix. No dedicated two-connection Commerce-vs-Catalog commit-time schedule is recorded. |
| `commerce_commercialpackage.variant_package_id → catalog_variantpackage.id` | VariantPackage identity (SCC 8) | Commerce insert/update references a VariantPackage while Catalog may create/publish a VariantPackageRevision or approve GTIN operations for a package revision. | Current model confirms the FK; exact Commerce writer transaction prefix and a dedicated COMMIT/ROLLBACK schedule remain unverified. |

The Commerce models are confirmed in current source. This pass did not find a dedicated `commerce/services/` module in the application directory, and it does not assume that model-level saves are the only writers. A repository-wide writer-callsite trace is still needed before scheduling a realistic cross-domain race.

## 4. Partial unique-index wait-family reconciliation

The post-0050 inventory groups 45 partial unique indexes as follows:

| Table family | Count | Current transaction family | Coverage interpretation |
|---|---:|---|---|
| AttributeValueChoice | 3 | Concurrent choice attachment/cardinality on a value | Migration 0049 fixes parent-first trigger lock order for the tested MODEL direct-INSERT scope; other scopes/DELETE and unique-index interaction remain distinct. |
| CatalogMediaUsage | 12 | Attach/remove/reorder/primary on owner revision, asset, role and position | Rights-review/attach and removal/publication service schedules passed; not all 12 index predicates/interleavings are thereby proven. |
| CatalogReviewRequest | 12 | Concurrent active review-request creation and decision lifecycle | One exact duplicate-request partial-unique wait test is present in current source; row-10 decision/group schedules are a separate aggregate-lock concern. |
| CatalogRoleAssignment | 1 | Concurrent grant/revoke and duplicate active user/role/scope assignment | Existing service authority-order tests are not automatically proof of every index wait. |
| CatalogScope | 10 | Concurrent GLOBAL/CATEGORY/ENTITY target scope creation | Existing target-identity and scope-creation schedules passed; preserve their exact scope. |
| GTINChangeRequest | 3 | Pending requests sharing identifier, target revision or prior assignment | Pending-identifier index wait test exists; the three predicate families require separate mapping to executed evidence. |
| ProductCategoryAssignment / ProductCategoryTransfer | 3 | Initial assignment vs transfer creation/finalization | Migration 0050 trigger lock-order schedule passed; this is not proof of all unique-index and deferred-FK combinations. |
| MeasurementUnit | 1 | One base unit per MeasurementDimension | A historical independent-connection base-unit unique-index wait test exists. |

A prior inventory note records five partial-unique concurrency tests as PASS in isolated Actions run `47568363254`. The current repository record does not provide a complete, independently verified mapping from each of those five tests to every index predicate/family above. Therefore this report preserves the aggregate five-test evidence but does **not** infer that all 45 partial indexes or all eight families have been covered.

Test-method presence in current source is not a PASS. The exact executed commit, workflow run, test identifier, and final result must be tied together before a family is marked closed.

## 5. Preserved schedule evidence — do not duplicate

The source schedule checkpoint records:
- Rows 2, 4, 5, 7, 8 and 11: focused PostgreSQL PASS evidence.
- Rows 1, 3 and 9: scoped service-level structural closure.
- Row 10: three same-ReviewRequest PostgreSQL schedules PASS.
- Rows 6 and 12: blocked by Category Transfer / verifier / Runtime prerequisites.
- Migrations 0048 and 0049: MODEL-scope direct INSERT lock-order tests PASS in their recorded isolated runs.
- Migration 0050: Product Category assignment trigger lock-order test PASS in its recorded isolated run.
- Five partial-unique concurrency tests: aggregate PASS claim in isolated run 47568363254; exact per-family mapping is incomplete in the current repository evidence.

These results remain valid only within their recorded tested scope. Do not rerun or broaden them solely to refresh this document. Any new schedule must be justified by a concrete missing wait edge identified above.

## 6. Required next proof design

Before new concurrency tests are selected, the next read-only/source-artifact pass must complete:

1. **Writer callsite map:** identify all application/service/test/raw-SQL writers for the two Commerce inbound FK columns and all Catalog/Measurement identity↔revision pointer updates.
2. **Deferred-constraint map:** for each of the 171 FKs, record constraint name, source table/column, target table/column, deferrability, initial mode, action, owning migration/model, and whether the writing operation can hold either endpoint before COMMIT.
3. **Trigger chain map:** record trigger name, timing, event, affected table, function, security mode, all explicit row locks, dependent writes, and nested FK/index effects. Include AFTER INSERT Product → initial Category history, TransferDecision → transfer aggregate, and MeasurementUnitRevision → MeasurementUnit counter/pointer.
4. **Unique-index map:** map all 45 partial unique indexes to exact predicates, owning service, any savepoint/IntegrityError handling, and the test/run evidence that covers each predicate.
5. **Transaction schedule proposals:** only after 1–4, define independent-connection COMMIT-first, ROLLBACK-first, and competing-writer schedules for concrete candidate cycles. Capture `pg_stat_activity`, `pg_locks`, final rows/events, and worker termination. A candidate edge is not a deadlock until reproduced or excluded by a complete lock-prefix proof.
6. **Sequence map:** classify all 49 sequences by owning identity/revision, consumer, `nextval`/identity usage, transaction semantics, and Runtime privilege requirement. Do not treat sequence advancement as a row-lock edge.

The eventual executable proof must use the real migrated schema in disposable PostgreSQL and the exact intended non-owner identities. It must include positive ordinary workflows and negative direct-DML assertions. The synthetic SELECT-only Runtime candidate remains a negative candidate test, not an acceptable grant model.

## 7. Explicit boundaries and decisions

- C8.1 remains **OPEN / BLOCKING — NO-GO**.
- C8.2 remains blocked; no Category Transfer Django lifecycle implementation is authorized.
- DQ-10 remains unresolved; no option is inferred or approved.
- No broad Runtime UPDATE grant, SECURITY DEFINER conversion, advisory-lock protocol, database ownership/grant change, migration, or verifier design is selected.
- No test or workflow was run in this review.
- No live database or local Working Tree was accessed.
- No legacy repository Actions run is presented as a run on current `a7367reza/Catalog` main.

## 8. Reproducibility — reviewed source blob SHAs

Review base: `2949c93bd1d90b16623a3de9ba949e3dad8e42a7`.

| Path | Blob SHA |
|---|---|
| `docs/design/CATALOG_LOCK_ORDER_RECONCILIATION_PLAN_V1.md` | `21ad25958d7ae08766c6ea41aa6e75baeab55f2f` |
| `docs/reports/CATALOG_C8_1_POST_0050_LOCK_GRAPH_INVENTORY_2026-12-06.md` | `857b3a6530a873918b10218ad4388fbeedbabc2e` |
| `docs/reports/CATALOG_LOCK_ORDER_SCHEDULE_COVERAGE_2026-12-05.md` | `90fcec969bb95ff6de670a8bb97ea7bb4b3c8a85` |
| `catalog/models/identity.py` | `0e599d9da4d8c3fb45e0fc229635730802b74df1` |
| `catalog/models/revisions.py` | `e23c87ec2a2f26a30c14c06e42163690d697d124` |
| `catalog/models/gtin.py` | `f0ed63c529e33d15b918e4161d36e579972148ce` |
| `catalog/models/relationships.py` | `1a46fd361100f5ef5d7c00c9545ccf201109fee0` |
| `catalog/models/category_assignment.py` | `5bb4aa7c411c8da3c63ec6136243e906ed3256af` |
| `catalog/models/category_transfer.py` | `6c8d20400368d569dfd3532bfc254389b61478c5` |
| `measurement/models.py` | `b673bbd33a0b249a3a1e846d6cb4e5a976f5c07` |
| `commerce/models.py` | `de3688f7a065fd91866bce0b92b5b8d09998e8bf` |
| `catalog/services/revisions.py` | `3be26d016ddd7a0861244d3d141bde2754f88bfb` |
| `catalog/services/publication.py` | `5f8bdeb8249df780ba90f027cbcb68b7b89b153b` |
| `catalog/services/gtin.py` | `5fb6e206156e6fea2ccb901145fa296bf261fe03` |
| `catalog/services/relationships.py` | `d9466193e30a23bc74e42bbda1b5e6b4aa0e218a` |
| `catalog/services/variant_packages.py` | `2f6ad19f17d87883ada3a3c1c09873ae02b1acd6` |
| `catalog/services/category_transfer.py` | `b2d1fa2b9ca0bae0cf11668124def91fed50f777` |
| `measurement/services.py` | `bbde262c39dd5a2a8f0c820596e71d6e876d676f` |
| `catalog/migrations/0018_measurement_revision_pins.py` | `f2fc30d225dfacb7bc54b16c8889de246a684e3c` |
| `catalog/migrations/0038_product_category_assignment_history.py` | `f636e95d9d4c89540360990cafe0d5c35c05e2ab` |
| `catalog/migrations/0039_product_category_transfer_aggregate.py` | `aa241b7f286f33d1aa2cddc4beff5f190a7212f6` |
| `catalog/migrations/0041_serialize_category_transfer_approval_authority.py` | `bd96e97e6b13057fbf187565fd4c78c885b1e95a` |
| `catalog/migrations/0042_gtin_trigger_lock_order.py` | `e749c5f4dbd9582e5e5aef6ca669731969248950` |
| `catalog/migrations/0048_attribute_value_trigger_lock_order.py` | `a2c6e6102ed4708fceb775c56a670b3f5113de81` |
| `catalog/migrations/0049_attribute_value_choice_trigger_lock_order.py` | `256809c6c775c0377ac81cae87f8a7100ee38cdd` |
| `catalog/migrations/0050_product_category_assignment_lock_order.py` | `bf371090de503d15ef301797f42841facbd29365` |
| `measurement/migrations/0002_measurement_unit_revisions.py` | `58e86b5620cae6106836c54e876705dfebba1fec` |

## 9. Checkpoint

- Completed: source-level SCC/transaction-path matrix and Commerce inbound edge reconciliation.
- Files changed in this checkpoint: this report and canonical roadmap/state/open-decision/index/handoff documentation.
- Tests / workflows: not run.
- Database / SQL / runtime: not accessed.
- Local Working Tree: not inspected.
- Current gate: C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked.
- Next action: finish the FK constraint-name/column inventory, exact Commerce writer callsites, 45 partial-index predicate-to-test mapping, and 49-sequence consumer map. Then propose only concrete COMMIT/ROLLBACK schedules for uncovered candidate waits and present the Runtime per-object capability matrix for architecture review.
