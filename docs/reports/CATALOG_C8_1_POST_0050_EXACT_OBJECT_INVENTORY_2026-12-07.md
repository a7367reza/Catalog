# C8.1 Post-0050 Exact Object Inventory — 2026-12-07

## Disposition

**CURRENT-REPOSITORY POST-0050 DISPOSABLE INVENTORY CAPTURE PASSED. Exact object counts and sequence ownership are reconciled. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.**

## Provenance

- Repository: `a7367reza/Catalog`
- Workflow: [C8.1 PostgreSQL Schema Inventory, run 47701464534](https://github.com/a7367reza/Catalog/actions/runs/47701464534)
- Run result: success; all workflow steps succeeded, including all four identity captures and artifact upload.
- Run head / tested snapshot: `662df3beab50f6ea661bd36f60e87757a1a20c1d`
- Inventory SQL was added to main in [PR #7](https://github.com/a7367reza/Catalog/pull/7), merge `05c5e83d9aaf60da3e627cc0588b4dbf7c6b58fd`.
- PostgreSQL: 18.6; PostGIS: 3.6.4.
- Applied Catalog migrations: 0001–0050; Measurement migrations: 0001–0004. The manifest also records the other installed app migrations.
- Artifact: ID `16009387090`, name `c8-1-postgresql-schema-inventory-662df3beab50f6ea661bd36f60e87757a1a20c1d`, SHA-256 `4bac217e517f630cd137e172a36a62af03f243aeb0805ec110cf47af76a0c927`, expires 2027-01-05.

Artifact link: [download the frozen five-file inventory from the Actions run](https://github.com/a7367reza/Catalog/actions/runs/47701464534#artifacts). The artifact contains the migration manifest and Runtime, Migrator, Owner, and Verifier captures. Exact per-FK constraint names and columns are in the `FOREIGN_KEY_CONSTRAINTS_PUBLIC` section of those captures.

## 1. Frozen object counts

| Object class | Catalog + Measurement scope | Whole public schema |
|---|---:|---:|
| Tables | 49 | 86 |
| Columns | 440 | 694 |
| Not-null columns (`attnotnull`) | 285 |  (whole-schema count not used here) |
| Foreign keys sourced by Catalog/Measurement | 171 | 216 total public FKs |
| Inbound FKs from other public tables to Catalog/Measurement | 2 | 2 relevant inbound edges |
| Non-FK constraints: primary / unique / check / constraint-trigger | 49 / 40 / 98 / 5 | 84 / 60 / 133 / 5 |
| Constraints total in Catalog/Measurement scope | 648 |  (whole-schema aggregate not used in this filtered count) |
| Unique indexes (includes primary indexes) | 134 | 191 unique/primary/exclusion |
| Partial unique indexes | 45 | 47 |
| Indexes of all kinds | 320 | 437 |
| Enabled non-internal triggers | 123 | 126 |
| Distinct functions attached to non-internal Catalog/Measurement triggers | 88 | 95 across all public attachments |
| Catalog/Measurement routines | 93 | 872 public routines |
| Sequences | 49 | 79 |

All 216 public-schema foreign keys in this capture are validated, DEFERRABLE INITIALLY DEFERRED, and `NO ACTION` on both UPDATE and DELETE. Of the 171 FKs whose source table is Catalog/Measurement, 120 target another Catalog/Measurement table and 51 target another public-schema table. Two additional inbound Commerce FKs target Catalog identities; 43 remaining public-schema FKs are other-public to other-public.

The 648 Catalog/Measurement constraints reconcile as 171 FK + 49 primary + 40 unique + 98 check + 5 constraint-trigger + 285 not-null columns. The last category is reported from `pg_attribute.attnotnull`; it is not included in the `pg_constraint` non-FK row query.

## 2. Commerce inbound FK edges — exact constraints

| Constraint | Source | Target |
|---|---|---|
| `commerce_commercialp_variant_package_id_a0e2a24a_fk_catalog_v` | `commerce_commercialpackage.variant_package_id` | `catalog_variantpackage.id` |
| `commerce_storeproduc_product_variant_id_07e3c051_fk_catalog_p` | `commerce_storeproduct.product_variant_id` | `catalog_productvariant.id` |

Both are validated, DEFERRABLE INITIALLY DEFERRED, and NO ACTION on UPDATE/DELETE. These are the two inbound cross-domain edges and remain in the transaction-path analysis.

## 3. Exact 49-sequence inventory

All 49 Catalog/Measurement sequences are identity-owned (`pg_depend.deptype='i'`) by the listed table primary-key column. Every sequence is owned by `pinmarket_owner`; every one is `bigint`, starts at 1, increments by 1, minimum 1, maximum 9223372036854775807, cache 1, and NO CYCLE. No serial-style default expression is present because these are identity sequences.

| Sequence | Owned by |
|---|---|
| `catalog_attributechoice_id_seq` | `catalog_attributechoice.id` |
| `catalog_attributechoicerevision_id_seq` | `catalog_attributechoicerevision.id` |
| `catalog_attributedefinition_id_seq` | `catalog_attributedefinition.id` |
| `catalog_attributedefinitionrevision_id_seq` | `catalog_attributedefinitionrevision.id` |
| `catalog_attributevaluechoice_id_seq` | `catalog_attributevaluechoice.id` |
| `catalog_brand_id_seq` | `catalog_brand.id` |
| `catalog_brandalias_id_seq` | `catalog_brandalias.id` |
| `catalog_brandrevision_id_seq` | `catalog_brandrevision.id` |
| `catalog_catalogauditevent_id_seq` | `catalog_catalogauditevent.id` |
| `catalog_catalogmediausage_id_seq` | `catalog_catalogmediausage.id` |
| `catalog_catalogoutboxevent_id_seq` | `catalog_catalogoutboxevent.id` |
| `catalog_catalogpermission_id_seq` | `catalog_catalogpermission.id` |
| `catalog_catalogpublicationgroup_id_seq` | `catalog_catalogpublicationgroup.id` |
| `catalog_catalogpublicationgroupmember_id_seq` | `catalog_catalogpublicationgroupmember.id` |
| `catalog_catalogreviewdecision_id_seq` | `catalog_catalogreviewdecision.id` |
| `catalog_catalogreviewrequest_id_seq` | `catalog_catalogreviewrequest.id` |
| `catalog_catalogroleassignment_id_seq` | `catalog_catalogroleassignment.id` |
| `catalog_catalogrolepermission_id_seq` | `catalog_catalogrolepermission.id` |
| `catalog_catalogscope_id_seq` | `catalog_catalogscope.id` |
| `catalog_category_id_seq` | `catalog_category.id` |
| `catalog_categoryattribute_id_seq` | `catalog_categoryattribute.id` |
| `catalog_categoryattributechoice_id_seq` | `catalog_categoryattributechoice.id` |
| `catalog_categoryrevision_id_seq` | `catalog_categoryrevision.id` |
| `catalog_gtinassignment_id_seq` | `catalog_gtinassignment.id` |
| `catalog_gtinchangeevent_id_seq` | `catalog_gtinchangeevent.id` |
| `catalog_gtinchangerequest_id_seq` | `catalog_gtinchangerequest.id` |
| `catalog_gtincurrentassignment_id_seq` | `catalog_gtincurrentassignment.id` |
| `catalog_gtinidentifier_id_seq` | `catalog_gtinidentifier.id` |
| `catalog_packagetype_id_seq` | `catalog_packagetype.id` |
| `catalog_product_id_seq` | `catalog_product.id` |
| `catalog_productattributevalue_id_seq` | `catalog_productattributevalue.id` |
| `catalog_productcategoryassignment_id_seq` | `catalog_productcategoryassignment.id` |
| `catalog_productcategorytransfer_id_seq` | `catalog_productcategorytransfer.id` |
| `catalog_productcategorytransferdecision_id_seq` | `catalog_productcategorytransferdecision.id` |
| `catalog_productmodel_id_seq` | `catalog_productmodel.id` |
| `catalog_productmodelattributevalue_id_seq` | `catalog_productmodelattributevalue.id` |
| `catalog_productmodelrevision_id_seq` | `catalog_productmodelrevision.id` |
| `catalog_productrelationship_id_seq` | `catalog_productrelationship.id` |
| `catalog_productrelationshiprevision_id_seq` | `catalog_productrelationshiprevision.id` |
| `catalog_productrevision_id_seq` | `catalog_productrevision.id` |
| `catalog_productvariant_id_seq` | `catalog_productvariant.id` |
| `catalog_productvariantattributevalue_id_seq` | `catalog_productvariantattributevalue.id` |
| `catalog_productvariantrevision_id_seq` | `catalog_productvariantrevision.id` |
| `catalog_saleunit_id_seq` | `catalog_saleunit.id` |
| `catalog_variantpackage_id_seq` | `catalog_variantpackage.id` |
| `catalog_variantpackagerevision_id_seq` | `catalog_variantpackagerevision.id` |
| `measurement_measurementdimension_id_seq` | `measurement_measurementdimension.id` |
| `measurement_measurementunit_id_seq` | `measurement_measurementunit.id` |
| `measurement_measurementunitrevision_id_seq` | `measurement_measurementunitrevision.id` |

Effective privileges are uniform across the 49 sequences: Runtime 0/49 USAGE, SELECT, UPDATE; Migrator 0/49; Owner 49/49 for each; Verifier 0/49. Sequence ownership is not inferred from naming; the mapping above comes from `pg_depend` ownership rows in the artifact.

## 4. Exact 45 partial unique indexes

Predicates below are normalized for readability; the artifact retains the exact `pg_get_expr` output and full `pg_get_indexdef` for each index.

| Index | Table | Predicate (normalized) |
|---|---|---|
| `catalog_model_value_choice_uniq` | `catalog_attributevaluechoice` | `product_model_value_id IS NOT NULL` |
| `catalog_product_value_choice_uniq` | `catalog_attributevaluechoice` | `product_value_id IS NOT NULL` |
| `catalog_variant_value_choice_uniq` | `catalog_attributevaluechoice` | `product_variant_value_id IS NOT NULL` |
| `catalog_media_model_asset_role_uniq` | `catalog_catalogmediausage` | `product_model_revision_id IS NOT NULL` |
| `catalog_media_model_position_uniq` | `catalog_catalogmediausage` | `product_model_revision_id IS NOT NULL` |
| `catalog_media_model_primary_uniq` | `catalog_catalogmediausage` | `is_primary AND (product_model_revision_id IS NOT NULL)` |
| `catalog_media_package_asset_role_uniq` | `catalog_catalogmediausage` | `variant_package_revision_id IS NOT NULL` |
| `catalog_media_package_position_uniq` | `catalog_catalogmediausage` | `variant_package_revision_id IS NOT NULL` |
| `catalog_media_package_primary_uniq` | `catalog_catalogmediausage` | `is_primary AND (variant_package_revision_id IS NOT NULL)` |
| `catalog_media_product_asset_role_uniq` | `catalog_catalogmediausage` | `product_revision_id IS NOT NULL` |
| `catalog_media_product_position_uniq` | `catalog_catalogmediausage` | `product_revision_id IS NOT NULL` |
| `catalog_media_product_primary_uniq` | `catalog_catalogmediausage` | `is_primary AND (product_revision_id IS NOT NULL)` |
| `catalog_media_variant_asset_role_uniq` | `catalog_catalogmediausage` | `product_variant_revision_id IS NOT NULL` |
| `catalog_media_variant_position_uniq` | `catalog_catalogmediausage` | `product_variant_revision_id IS NOT NULL` |
| `catalog_media_variant_primary_uniq` | `catalog_catalogmediausage` | `is_primary AND (product_variant_revision_id IS NOT NULL)` |
| `catalog_review_active_model_lifecycle_uniq` | `catalog_catalogreviewrequest` | `product_model_identity_id IS NOT NULL AND status IN (SUBMITTED, IN_REVIEW, APPROVED)` |
| `catalog_review_active_product_lifecycle_uniq` | `catalog_catalogreviewrequest` | `product_identity_id IS NOT NULL AND status IN (SUBMITTED, IN_REVIEW, APPROVED)` |
| `catalog_review_active_variant_lifecycle_uniq` | `catalog_catalogreviewrequest` | `product_variant_identity_id IS NOT NULL AND status IN (SUBMITTED, IN_REVIEW, APPROVED)` |
| `catalog_review_attribute_choice_uniq` | `catalog_catalogreviewrequest` | `attribute_choice_revision_id IS NOT NULL` |
| `catalog_review_attribute_definition_uniq` | `catalog_catalogreviewrequest` | `attribute_definition_revision_id IS NOT NULL` |
| `catalog_review_brand_uniq` | `catalog_catalogreviewrequest` | `brand_revision_id IS NOT NULL` |
| `catalog_review_category_uniq` | `catalog_catalogreviewrequest` | `category_revision_id IS NOT NULL` |
| `catalog_review_product_model_uniq` | `catalog_catalogreviewrequest` | `product_model_revision_id IS NOT NULL` |
| `catalog_review_product_uniq` | `catalog_catalogreviewrequest` | `product_revision_id IS NOT NULL` |
| `catalog_review_product_variant_uniq` | `catalog_catalogreviewrequest` | `product_variant_revision_id IS NOT NULL` |
| `catalog_review_relationship_uniq` | `catalog_catalogreviewrequest` | `product_relationship_revision_id IS NOT NULL` |
| `catalog_review_variant_package_uniq` | `catalog_catalogreviewrequest` | `variant_package_revision_id IS NOT NULL` |
| `catalog_user_role_scope_uniq` | `catalog_catalogroleassignment` | `is_active` |
| `catalog_attribute_choice_scope_uniq` | `catalog_catalogscope` | `attribute_choice_id IS NOT NULL` |
| `catalog_attribute_scope_uniq` | `catalog_catalogscope` | `attribute_definition_id IS NOT NULL` |
| `catalog_brand_scope_uniq` | `catalog_catalogscope` | `brand_id IS NOT NULL` |
| `catalog_category_scope_uniq` | `catalog_catalogscope` | `category_id IS NOT NULL` |
| `catalog_global_scope_uniq` | `catalog_catalogscope` | `scope_type = GLOBAL` |
| `catalog_product_model_scope_uniq` | `catalog_catalogscope` | `product_model_id IS NOT NULL` |
| `catalog_product_scope_uniq` | `catalog_catalogscope` | `product_id IS NOT NULL` |
| `catalog_product_variant_scope_uniq` | `catalog_catalogscope` | `product_variant_id IS NOT NULL` |
| `catalog_relationship_scope_uniq` | `catalog_catalogscope` | `product_relationship_id IS NOT NULL` |
| `catalog_variant_package_scope_uniq` | `catalog_catalogscope` | `variant_package_id IS NOT NULL` |
| `catalog_gtin_pending_identifier_uniq` | `catalog_gtinchangerequest` | `identifier_id IS NOT NULL AND status = PENDING` |
| `catalog_gtin_pending_prior_uniq` | `catalog_gtinchangerequest` | `prior_assignment_id IS NOT NULL AND status = PENDING` |
| `catalog_gtin_pending_target_uniq` | `catalog_gtinchangerequest` | `status = PENDING AND target_revision_id IS NOT NULL` |
| `catalog_product_cat_assignment_xfer_uniq` | `catalog_productcategoryassignment` | `transfer_id IS NOT NULL` |
| `catalog_product_category_initial_uniq` | `catalog_productcategoryassignment` | `assignment_type = INITIAL` |
| `catalog_product_category_transfer_open_uniq` | `catalog_productcategorytransfer` | `status IN (SUBMITTED, APPROVED)` |
| `measurement_one_base_unit_per_dimension` | `measurement_measurementunit` | `is_base_unit` |

Family counts: AttributeValueChoice 3; CatalogMediaUsage 12; CatalogReviewRequest 12; CatalogRoleAssignment 1; CatalogScope 10; GTINChangeRequest 3; ProductCategoryAssignment/ProductCategoryTransfer 3; MeasurementUnit 1. This confirms the previously recorded 45 partial unique indexes and their eight families. It does **not** map each predicate to a passing concurrency test; the prior five-test aggregate PASS remains bounded and does not prove coverage of all 45.

## 5. Trigger and routine inventory

- 123 non-internal trigger attachments exist on Catalog/Measurement tables; all are enabled in origin mode (`tgenabled='O'`).
- Those 123 attachments use 88 distinct functions.
- The inventory query also captured 709 total trigger attachments on Catalog/Measurement tables when PostgreSQL internal RI triggers are included; 586 are internal.
- 93 Catalog/Measurement routines were captured; all are functions, SECURITY INVOKER, owned by `pinmarket_owner`, and effectively executable by all four proof identities.
- All 93 have NULL `proacl`, so their effective EXECUTE comes from PostgreSQL's default PUBLIC EXECUTE behavior, not an explicit Runtime grant or fixed Verifier allowlist.
- 88 routines are attached to the captured non-internal trigger set. Five are not attached to those triggers and require source-level disposition: `catalog_category_is_valid_published_leaf_fn(bigint)`, `catalog_effective_category_attribute(bigint,bigint)`, `catalog_gtin_event_immutable_fn()`, `catalog_normalize_brand_alias_fn(text)`, and `measurement_sale_unit_identity_guard_fn()`.

Do not describe the five unattached functions as approved helpers or as harmless; their direct-call surface and purpose still need source review. Trigger attachment alone does not authorize ordinary direct invocation.

## 6. Disposable role and effective privilege matrix

All four captures were executed inside `transaction_read_only=on` transactions.

| Capability on 49 Catalog/Measurement tables and sequences | Runtime login | Migrator login | Owner (`SET ROLE`) | Verifier (`SET ROLE`) |
|---|---:|---:|---:|---:|
| Table SELECT | 0/49 | 0/49 | 49/49 | 0/49 |
| Table INSERT | 0/49 | 0/49 | 49/49 | 0/49 |
| Table UPDATE | 0/49 | 0/49 | 49/49 | 0/49 |
| Table DELETE | 0/49 | 0/49 | 49/49 | 0/49 |
| Table TRUNCATE / REFERENCES / TRIGGER | 0/49 each | 0/49 each | 49/49 each | 0/49 each |
| Sequence USAGE / SELECT / UPDATE | 0/49 each | 0/49 each | 49/49 each | 0/49 each |
| Routine EXECUTE | 93/93 | 93/93 | 93/93 | 93/93 |

Identity observations:
- Runtime: `session_user=current_user=pinmarket_runtime`, LOGIN, not superuser, no CREATEROLE/CREATEDB/REPLICATION/BYPASSRLS.
- Migrator: `session_user=current_user=pinmarket_migrator`, LOGIN. Membership in `pinmarket_owner` has `SET TRUE`, `INHERIT FALSE`, `ADMIN FALSE`; this explains why ordinary Migrator inventory still has no effective table/sequence privileges.
- Owner: `session_user=postgres`, `current_user=pinmarket_owner`; `pinmarket_owner` is NOLOGIN and owns all 49 tables and 49 sequences.
- Verifier: `session_user=postgres`, `current_user=pinmarket_verifier`; NOLOGIN and no direct table/sequence privileges.
- No default-privilege rows were present.
- The `public` schema is owned by `pg_database_owner`; Runtime and Migrator have USAGE but not CREATE. The disposable database is owned by `pinmarket_owner`.

## 7. C8.1 implications and remaining blockers

1. The sequence name/owner/identity ownership/privilege inventory is now complete for all 49 Catalog/Measurement sequences in the disposable artifact. Sequence advancement remains distinct from row-lock waits and is not rolled back like ordinary row changes.
2. The exact FK constraint/column inventory is present in the artifact for all 216 public FKs, including all 171 Catalog/Measurement-source constraints and the two Commerce inbound edges. The 11 referential SCCs remain dependency-graph observations, not proof of deadlocks.
3. The 45 partial unique index predicates are now confirmed from PostgreSQL definitions. Per-index owning writer, error/savepoint behavior, and exact test/run mapping remain open.
4. Runtime remains unusable as a normal Django ORM identity under this zero-table/zero-sequence grant candidate. Existing `select_for_update()` calls need UPDATE privilege on the target relation; this inventory does not authorize broad UPDATE grants.
5. All 93 routines are effectively EXECUTE by PUBLIC. This is a privilege-surface issue, not an approved Runtime or Verifier routine policy.
6. Trigger-dependent writes and the exact transaction/lock-prefix behavior remain to be reconciled. No lock wait graph or new COMMIT/ROLLBACK schedule was captured by this inventory workflow.
7. No actual development, staging, or production database state is established by this disposable CI database.

## 8. Boundaries and checkpoint

- Workflow run 47701464534: **PASS**, all steps and all four identity captures succeeded; artifact 16009387090 uploaded.
- Tests beyond the inventory workflow: none run.
- No production/staging database, credentials, or application data accessed.
- No migrations, grants, roles, triggers, verifier, keys, or deployment changed by the inventory extraction.
- No local Working Tree was inspected.
- C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked; DQ-10 remains unresolved.

**Next action:** persist the 171 FK constraint/column rows into a durable source map, then map each of the 45 partial-index predicates to its owning write path and exact existing test/run evidence. Only then propose additional concurrency schedules for concrete uncovered edges and complete the Runtime per-object capability decision.

## Durable FK source map — 2026-12-07

The exact 171 Catalog/Measurement-source FK rows have now been extracted from the four-identity inventory artifact and persisted as a compressed CSV source map: [`data/CATALOG_C8_1_FK_SOURCE_MAP_2026-12-07.csv.gz`](data/CATALOG_C8_1_FK_SOURCE_MAP_2026-12-07.csv.gz). The CSV has 171 data rows plus a header and records constraint name, source schema/table/column(s), target schema/table/column(s), deferrability, initially-deferred state, validation state, PostgreSQL UPDATE/DELETE action codes, match type, and the captured constraint definition.

Source: workflow run 47701464534, artifact 16009387090, Runtime capture section `FOREIGN_KEY_CONSTRAINTS_PUBLIC`; only rows with `source_scope=catalog_measurement` were retained. Independent extraction count: 171. CSV SHA-256: `e618a462b1fc3c40c340d3d9340daf8854f9a4d15890dffc64c1131fe3a013d9`. The artifact SHA-256 is `4bac217e517f630cd137e172a36a62af03f243aeb0805ec110cf47af76a0c927`.

PostgreSQL action code `a` means NO ACTION; all 171 rows are validated, DEFERRABLE INITIALLY DEFERRED, with NO ACTION on UPDATE and DELETE. This map is frozen disposable-CI schema evidence, not a fresh dev/staging/production schema query. It does not prove deadlocks or transaction timing.


## Partial unique index writer/test map — 2026-12-07

All 45 index predicates now have individual rows in [the writer/test evidence map](data/CATALOG_C8_1_PARTIAL_UNIQUE_INDEX_WRITER_TEST_MAP_2026-12-07.csv). Five direct predicate-specific concurrent wait/reject tests were found. The remaining predicates are explicitly classified without overclaiming. See [the source reconciliation report](CATALOG_C8_1_PARTIAL_UNIQUE_INDEX_WRITER_TEST_MAP_2026-12-07.md). This is source inspection only; no tests were executed. C8.1 remains OPEN / BLOCKING — NO-GO.
