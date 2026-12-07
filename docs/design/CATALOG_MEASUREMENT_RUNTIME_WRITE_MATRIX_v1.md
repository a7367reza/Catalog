# PinMarket — Catalog & Measurement Runtime Write Matrix v1

**Status:** Source-derived operation/table inventory; privilege disposition is provisional and requires architecture approval.  
**Original source branch:** `architecture/reconciliation-v3.2` (historical provenance). **Reconciled against:** `f1/installer-v6-implementation` at `09453901ba7930326064b384654aee3c471c4b48`.  
**Scope:** Catalog and Measurement synchronous Django writers, database-owned state transitions, and the least-privilege Runtime boundary.  
**Non-goals:** No changes to Stores, Orders, Cart, Accounts, deployment, production database, or credentials.

## 1. Purpose and constraints

This matrix closes the gap between a relation-level privilege inventory and the actual Django operations that must continue to work.

It is **not** a production GRANT script. It does not authorize blanket Runtime DML, verifier DDL, signing-key provisioning, or changes to an existing database. For every operation, the final decision must distinguish:
- read access needed by the service;
- direct Runtime INSERT/UPDATE/DELETE that is genuinely allowed;
- a signed verifier operation that must replace direct DML;
- migration/owner-only writes;
- worker-only state transitions.

A table can participate in more than one operation. Its privilege must therefore be decided per operation and, where necessary, per column—not inferred from a single model-level label.

## 2. Source-derived operation matrix

| Operation family | Django entry point(s) | Tables written | Observed SQL actions | Current lock / validation behavior |
|---|---|---|---|---|
| Category identity and revision | `create_category()`, `create_category_revision()` | `catalog_category`, `catalog_categoryrevision` | INSERT | Category identity lock for revision numbering/parent validation; revision guard and hierarchy locks apply. |
| Product identity creation | `create_product()` / `create_product_signed()` | `catalog_product`, `catalog_productcategoryassignment` (Installer-managed trigger-created INITIAL row), command/nonce/outcome ledgers | INSERT; AFTER INSERT trigger creates exactly one INITIAL history row | **Approved disposition: DENY direct Runtime INSERT**; use signed `PRODUCT_CREATE` operation code 9. `consume_signed_command` (SECURITY DEFINER, owner `pinmarket_verifier`) owns the advisory/key/Category → Actor → Assignment lock protocol and Product/ledger writes. The Installer manages the history trigger as SECURITY DEFINER owned by the separate NOLOGIN `pinmarket_initial_history_writer` role. Repository source includes real-schema SQL and Django adapter acceptance tests. Integrated workflow [47805569218](https://github.com/a7367reza/Catalog/actions/runs/47805569218) passed all three jobs on tested code SHA `31435d741c205c68a2c12af369c26033e4314220`; this validates only the signed Product-create path at that source scope, not ordinary Runtime workflows. The Django adapter itself takes no locks and remains behind a disabled-by-default feature flag. |
| Product family revisions and related identities | `create_product_model()`, `create_product_variant()`, `create_product_revision()`, `create_product_model_revision()`, `create_product_variant_revision()` | `catalog_productmodel`, `catalog_productvariant`, `catalog_productrevision`, `catalog_productmodelrevision`, `catalog_productvariantrevision` | INSERT; publication later UPDATEs revision and identity pointer | Product-family operations lock the owning Product chain; Product.category cannot be changed through ordinary model save/QuerySet update. Their signed-operation boundaries remain separate and unresolved. |
| Attribute identity, revision and category configuration | `create_attribute_definition()`, `create_attribute_definition_revision()`, `create_attribute_choice()`, `create_attribute_choice_revision()`, `create_category_attribute()` | `catalog_attributedefinition`, `catalog_attributedefinitionrevision`, `catalog_attributechoice`, `catalog_attributechoicerevision`, `catalog_categoryattribute`, `catalog_categoryattributechoice` | INSERT; CategoryAttribute may INSERT/UPDATE; choice configuration bulk INSERT | Identity and revision immutability checks; category/revision chain validation; configuration and cardinality guards. |
| Attribute values | `set_attribute_value()`, `set_attribute_value_choices()` | `catalog_productattributevalue`, `catalog_productmodelattributevalue`, `catalog_productvariantattributevalue`, `catalog_attributevaluechoice` | Value INSERT/UPDATE; choice DELETE then bulk INSERT | Locks owner revision chain and effective configuration; database guards enforce typed values and choice cardinality. |
| Brand and package identities | `create_brand()`, `create_brand_revision()`, `create_brand_alias()`, `create_package_type()`, `create_variant_package()`, `create_variant_package_revision()` | `catalog_brand`, `catalog_brandrevision`, `catalog_brandalias`, `catalog_packagetype`, `catalog_variantpackage`, `catalog_variantpackagerevision` | INSERT; revision publication later UPDATE | Brand/package identity locks, normalized alias uniqueness, parent-variant chain and revision validation. |
| Product relationships | `create_product_relationship_revision()` | `catalog_productrelationship`, `catalog_productrelationshiprevision` | INSERT | Endpoint identities/revisions are resolved and validated; publication has a separate dependency/lock path. |
| GTIN request lifecycle | `request_gtin_assignment()`, `request_gtin_revocation()`, `request_gtin_reassignment()`, `request_gtin_correction()`, `approve_gtin_change_request()`, `reject_gtin_change_request()`, `cancel_gtin_change_request()` | `catalog_gtinidentifier`, `catalog_gtinchangerequest`, `catalog_gtinassignment`, `catalog_gtincurrentassignment`, `catalog_gtinchangeevent` | INSERT, UPDATE, DELETE (current assignment replacement) | Package/revision/assignment lock chain; pending-request uniqueness; trigger lock-order guards; append-only event history. |
| Catalog media usage | `add_catalog_media_usage()`, `remove_catalog_media_usage()` | `catalog_catalogmediausage` plus Catalog Audit/Outbox | INSERT, DELETE | Revision/asset/usage locks, role/position/primary uniqueness, Audit/Outbox in the same transaction. Asset ingestion/rights review also touches Media Assets app tables and needs a separate cross-app inventory. |
| Review and identity lifecycle | `submit_catalog_revision()`, `start_catalog_review()`, `decide_catalog_review()`, `withdraw_catalog_review()`, `submit_catalog_identity_lifecycle()` | `catalog_catalogreviewrequest`, `catalog_catalogreviewdecision`, Product/ProductModel/ProductVariant lifecycle columns, Audit/Outbox | INSERT, UPDATE | Request/revision/identity/authority locks; exact-one-target and independent-review constraints; status-transition and reviewer guards. |
| Publication group | `create_catalog_publication_group()`, `publish_catalog_publication_group()` | `catalog_catalogpublicationgroup`, `catalog_catalogpublicationgroupmember`, revision tables, identity current-pointer columns, `catalog_catalogreviewrequest`, Audit/Outbox | INSERT, bulk INSERT, UPDATE | Group/request/member/revision/Category/dependency/identity/authority locks; publication context guard; atomic pointer, request, group, Audit and Outbox changes. |
| Scope and role governance | `get_or_create_catalog_scope()`, `grant_catalog_role()`, `revoke_catalog_role()`, bootstrap command, `record_catalog_event()` | `catalog_catalogscope`, `catalog_catalogroleassignment`, `catalog_catalogauditevent`, `catalog_catalogoutboxevent`, `catalog_catalogpermission`, `catalog_catalogrolepermission` | INSERT, UPDATE, append INSERT; Permission/RolePermission only migration/fixture restoration | Target identity → Scope → Assignment ordering; role/permission revalidation; immutable Audit/Outbox contracts. |
| Category transfer | No production submit/decide/apply service yet; `lock_category_transfer_endpoints()` and `validate_published_leaf_category()` are read/lock helpers | `catalog_productcategorytransfer`, `catalog_productcategorytransferdecision`, `catalog_productcategoryassignment`, `catalog_product.category` | No production writer; intended INSERT/UPDATE/append history | Source/target Category identities in sorted order → Product → transfer aggregate → authority; two-sided approval and atomic apply remain blocked. |
| Measurement registry | `create_measurement_unit()`, `create_measurement_unit_revision()`, `publish_measurement_unit_revision()`, `activate_measurement_unit()`, `deactivate_measurement_unit()` | `measurement_measurementunit`, `measurement_measurementunitrevision` | INSERT, UPDATE; trigger advances revision counter/current pointer | Unit identity lock for revision creation; publish locks revision then unit to match trigger order; partial unique index enforces one base unit per dimension. |
| Measurement reference data | Versioned seed migrations | `measurement_measurementdimension`, `measurement_saleunit` | Migration/seed INSERT; no current production service writer | Treat as migration/owner-only unless a separate governed administration operation is approved. |

## 3. Provisional Runtime disposition

| Table family | Direct Runtime DML disposition | Intended path / remaining work |
|---|---|---|
| Scope, RoleAssignment, AuditEvent, OutboxEvent | **DENY** | Typed signed Scope-create, grant, revoke and event-append operations. Current Django ORM services exist; signed verifier integration is still blocked. |
| Permission, RolePermission | **DENY** | Versioned migration/owner-only registry changes. |
| ReviewRequest, ReviewDecision, PublicationGroup, PublicationGroupMember | **DENY for protected state transitions** | Typed signed review, lifecycle and publication operations. The Django services exist, but verifier operations and actual Runtime tests are not complete. |
| Product.category UPDATE and Category Transfer aggregates/decisions/history (TRANSFER path) | **DENY** | Dedicated two-sided Category Transfer operation; Django submit/decision/apply service and signed verifier are not complete. The INITIAL history INSERT is a separate trigger dependency described in §8.1 and must be resolved before denying its privilege. |
| GTIN request/current-assignment state | **UNRESOLVED; do not grant broad DML** | Define typed request/approve/reject/cancel boundaries and prove trigger lock order under independent connections. |
| CatalogMediaUsage | **UNRESOLVED; do not grant broad DML** | Define signed add/remove boundary or explicitly approve a narrower direct-write model with database authorization proof. |
| Attribute value/configuration tables | **UNRESOLVED; do not grant broad DML** | Decide direct DML versus typed verifier per operation; preserve owner/revision/configuration locks and atomic replacement semantics. |
| Draft identity/revision tables and Brand/Package tables | **UNRESOLVED; do not grant broad DML** | Separate draft creation/edit privileges from publication, lifecycle and identity-pointer transitions. Column-level grants may be insufficient where Django updates whole rows. |
| MeasurementUnit/MeasurementUnitRevision | **UNRESOLVED; do not grant broad DML** | Define who may create, revise, publish, activate and deactivate units under the final Runtime model. |
| MeasurementDimension/SaleUnit | **MIGRATION/OWNER ONLY (current source inventory)** | No production Runtime writer was found. |
| Outbox delivery metadata | **WORKER ONLY; delivery disabled** | No production dispatcher was found. Define worker identity and narrow transition contract before enabling. |

The table above deliberately leaves ordinary domain writes unresolved. It is not acceptable to convert “Django currently calls save()” into “Runtime must receive unrestricted UPDATE.” The final decision must distinguish a draft write from a protected publication/lifecycle transition and identify the exact SQL columns and transaction boundary.

## 4. Privilege implications

1. **SELECT:** enumerate only the tables needed by each service's reads, permission checks, lock discovery, trigger verification and authorized diagnostics. The disposable proof's broad schema SELECT grant is proof-only.
2. **INSERT:** any direct Runtime INSERT requires explicit approval and a corresponding positive/negative PostgreSQL test. Auto-increment inserts also require narrowly enumerated sequence privileges; do not use blanket `USAGE ON ALL SEQUENCES`.
3. **UPDATE:** distinguish mutable draft fields from immutable identity, publication pointer, lifecycle, approval, assignment, and delivery columns. Where the ORM writes a full row, redesign the service or use a typed routine rather than granting more columns than the operation needs.
4. **DELETE:** current observed service deletes include AttributeValueChoice replacement, GTINCurrentAssignment replacement, and CatalogMediaUsage removal. Each must be evaluated separately; do not infer table-wide DELETE permission from these call sites.
5. **EXECUTE:** only exact verifier functions required by the approved operation schemas; no generic signing oracle, verifier key access, or owner-equivalent function execution.
6. **Never grant Runtime:** DDL/CREATE, TRUNCATE, ownership changes, role membership/escalation, trigger management, or broad schema/sequence privileges.
7. **Migrations/bootstrap:** use separate owner/migrator principals. They must not be reused as Runtime credentials.
8. **Outbox delivery:** append permission does not imply delivery-update permission.

## 5. CI acceptance matrix

For every row with a final disposition, CI must prove both:

- **Positive path:** the real Django service operation succeeds under the actual least-privilege Runtime login, including its related domain writes, Audit/Outbox, sequence use and transaction rollback behavior.
- **Negative path:** direct SQL, QuerySet.update/bulk operations, raw INSERT/UPDATE/DELETE, TRUNCATE and caller-controlled GUC spoofing cannot bypass the approved operation boundary.

Concurrency tests must use independent PostgreSQL connections and observe the actual wait edge in `pg_stat_activity`; a test that merely starts two threads and asserts one row remains is not sufficient evidence of lock ordering.

The Measurement base-unit, CatalogReviewRequest partial-unique-index, and concurrent Category Scope idempotency tests have now been added using independent PostgreSQL connections. The final combined regression is queued on commit `3b18d81b66af6b3c1cd122cc2409d92fcbb3baf0`; none of these new tests is marked Verified until that exact GitHub Actions run completes successfully.

## 6. Explicit blockers and non-claims

- The six protected-table privilege proof is synthetic; it does not prove the final Runtime grants on a deployed database.
- The pgsodium/Ed25519 compatibility proof establishes PostgreSQL 18 detached-signature and envelope-verifier compatibility in an isolated CI cluster; it does not implement the production signer or authorize verifier DDL.
- No complete positive Django regression has yet been demonstrated under the final least-privilege Runtime login.
- The earlier 78-table/74-sequence count is historical and superseded by the post-0050 Catalog/Measurement inventory of 49 tables and 49 identity sequences. Neither count alone is an operation-level privilege matrix.
- No production grant, database role, credential, key, migration, deployment, or merge is authorized by this document.

## 7. Next sequence

1. Reconcile exact physical table names and every writer against the latest source/migrations.
2. Map each trigger-sensitive table to the relevant lock-order node and the operation that acquires it.
3. Complete independent-connection race coverage for partial unique-index and deferred-FK families.
4. Decide per-operation direct DML versus signed verifier, including exact columns and sequences.
5. Freeze the operation schemas and actual Runtime grant matrix.
6. Extend the disposable PostgreSQL proof to the exact production-shaped schema and actual Runtime principal.
7. Run positive Django Catalog/Measurement regression under that principal before any grant or rollout work.

Until these steps are approved and tested, keep the existing architecture gates: no production grant changes, no verifier DDL integration, no migrations on the user's database, and no PR merge.



## 8. Trigger-induced privilege dependencies found during source verification

The operation matrix must include writes performed by triggers, not only ORM calls. Two important dependencies are now confirmed directly from migration source:

### 8.1 Product insert → initial Category assignment history

Migration `0038_product_category_assignment_history.py` creates the Product AFTER INSERT trigger and its ordinary SECURITY INVOKER function. That is the raw Django-migrated schema before the F1 security Installer is applied. The Installer then manages this exact function as a separate narrow writer boundary: owner `pinmarket_initial_history_writer` (NOLOGIN), SECURITY DEFINER, fixed `search_path=pg_catalog, public, pg_temp`, owner-only EXECUTE ACL, and an exact body hash pinned in `manifest.json`.

Consequences:
- Under the installed design, the Runtime does **not** receive Product INSERT or ProductCategoryAssignment INSERT. Runtime invokes only `catalog_security.consume_signed_command(bytea,bytea)`.
- The consume function is SECURITY DEFINER, owned by `pinmarket_verifier`, has fixed `search_path=pg_catalog, pg_temp`, revokes PUBLIC EXECUTE and grants EXECUTE to Runtime as the single entry point. It verifies the signed PRODUCT_CREATE request, takes the command/nonce advisory locks, re-verifies the key, then locks Category → Actor → candidate RoleAssignment rows and re-evaluates the narrowest current authority.
- The verifier inserts Product. The installed SECURITY DEFINER history trigger switches to `pinmarket_initial_history_writer` and inserts the INITIAL assignment. The writer role receives only public-schema USAGE, history-sequence USAGE, Product SELECT and history INSERT; it is denied Product INSERT and history SELECT/UPDATE/DELETE. The role does not own the history table and cannot perform the TRANSFER branch.
- The assignment-history BEFORE INSERT guard remains SECURITY INVOKER. Its INITIAL branch checks `pg_trigger_depth() >= 2` and Product Category/creator consistency. Its TRANSFER branch still requires `current_user` to be the assignment table owner. UPDATE/DELETE remain rejected by the append-only trigger.
- The adapter takes no locks and calls no lock helper. `resolve_product_create_authority()` is only a read-only Scope hint; the database re-decides authority inside the verifier. The outer Django service supplies the transaction and the adapter calls only the single consume API.
- The legacy invoker-trigger proof is still meaningful: before Installer, an ordinary Runtime Product INSERT without history INSERT fails. After Installer, the dedicated writer trigger allows the history side effect while direct history INSERT and direct trigger-function invocation remain denied.
- The writer function's public search path is deliberate because its pinned migration body uses unqualified public relation names. The Installer verifies the exact function owner, SECURITY DEFINER state, search_path, ACL, body hash, writer role privileges and denied privileges. Do not alter these independently of the Installer manifest.
- Repository source includes real-schema SQL signed-command tests and a real-schema Django adapter end-to-end test. Their presence is not a test PASS: no current Actions run was retrieved or executed in this source audit. The feature flag remains disabled by default; target DB state and deployment are not established.

### 8.2 MeasurementUnitRevision → MeasurementUnit counter and current pointer

Migration `measurement.0002_measurement_unit_revisions` installs two invoker-security trigger functions:
- AFTER INSERT on `measurement_measurementunitrevision` updates `measurement_measurementunit.last_revision_number`.
- AFTER UPDATE OF revision status, the publish-pointer trigger updates `measurement_measurementunit.current_published_revision_id`.

Consequences:
- Runtime INSERT on MeasurementUnitRevision also requires UPDATE capability on the affected MeasurementUnit counter column.
- Runtime UPDATE of MeasurementUnitRevision status also requires UPDATE capability on the MeasurementUnit current-pointer column.
- These trigger updates are guarded: the identity trigger requires the revision counter to equal the actual maximum revision number and the pointer guard requires a PUBLISHED revision owned by that unit and monotonically advancing.
- `activate_measurement_unit()` and `deactivate_measurement_unit()` separately update `MeasurementUnit.is_active`; this is an application-level state transition and must not be accidentally included in a broad UPDATE grant just to satisfy the two trigger updates.

The final privilege design must decide whether to use narrowly scoped column-level UPDATE grants for the trigger-maintained counter/pointer, SECURITY DEFINER trigger routines with a fixed safe search_path, or a signed typed verifier. It must separately decide the authorization boundary for `is_active`. No such choice is made by this inventory.

### 8.3 Governance model guards are not database authorization

- `CatalogScope.save()` checks a Python ContextVar. The Scope table has an immutable UPDATE/DELETE trigger, but the current migration does not provide an equivalent database INSERT authorization guard. `bulk_create` and raw SQL bypass the model save check. Runtime direct INSERT must therefore be denied unless a reviewed verifier is used.
- `CatalogRoleAssignment` INSERT uses a transaction-local GUC marker. The marker is caller-settable by SQL; it is a service-path guard, not proof of caller identity. Do not grant Runtime direct INSERT based only on this GUC. The current protected-write proof's direct DML denial remains the required boundary.
- Product category history and Measurement trigger writes demonstrate why a blanket “Runtime has no DML” model is not sufficient for ordinary workflows, while blanket table grants are also unsafe. The grant design must model trigger-invoked writes and direct-statement capabilities together.

### 8.4 Required CI tests before any grant decision

1. Under the actual candidate Runtime principal, create a Product through the real Django service; verify the Product row and exactly one INITIAL history row commit atomically.
2. Under the same principal, attempt direct INSERTs into ProductCategoryAssignment for both INITIAL and TRANSFER; both must fail unless the operation is invoked through the approved path.
3. Under the candidate Runtime principal, create and publish a MeasurementUnitRevision through the real services; verify the counter and current pointer triggers succeed.
4. Attempt direct Runtime UPDATEs to MeasurementUnit counter, current pointer and `is_active`; only the explicitly approved operation columns/paths may succeed.
5. Verify all other effective grants, inherited/PUBLIC/default privileges, and sequence/function privileges from the actual migrated schema.

These are positive/negative integration requirements. The disposable blanket-read-only proof is not a substitute.

### 8.5 Category Transfer decision trigger → transfer aggregate

Migrations `0039_product_category_transfer_aggregate.py` and `0041_serialize_category_transfer_approval_authority.py` install an AFTER INSERT trigger on `catalog_productcategorytransferdecision`. Its invoker-security trigger function updates `catalog_productcategorytransfer.status` and `decided_at` after rejection or after two valid independent approvals.

Consequences:
- The identity executing the decision INSERT also needs UPDATE on `catalog_productcategorytransfer` for the trigger side effect.
- A Runtime role denied direct transfer-decision INSERT/transfer UPDATE cannot execute this path. The intended signed verifier/owner operation must perform both writes atomically, or the trigger must be moved behind a reviewed SECURITY DEFINER boundary.
- This workflow remains blocked because Django SUBMIT/DECIDE/APPLY services and the signed operation are not implemented. The trigger is not evidence that the application workflow is ready.



### 8.6 Migration-wide trigger DML scan

A source scan of the current `catalog/migrations/*.py` and `measurement/migrations/*.py` files found these trigger-invoked table writes:
- INSERT into `catalog_productcategoryassignment` after Product INSERT (§8.1);
- UPDATE of `catalog_productcategorytransfer` after TransferDecision INSERT (§8.5);
- UPDATE of `measurement_measurementunit.last_revision_number` after MeasurementUnitRevision INSERT and UPDATE of `current_published_revision_id` after revision publication (§8.2).

The remaining scanned Catalog/Measurement trigger functions validate state, enforce append-only/identity rules, or acquire locks without performing additional table INSERT/UPDATE/DELETE statements. Re-run this scan whenever a migration adds or changes a trigger function; it is not a permanent guarantee about future schema changes.

## 9. PostgreSQL row-lock privilege dependency

A further privilege dependency must be included in the Runtime design: PostgreSQL requires UPDATE privilege on at least one column of each target relation for `SELECT ... FOR UPDATE` (in addition to the required SELECT privileges). The current Django services use row locks as part of their correctness protocol.

Examples confirmed in source:
- `_lock_scope_target_identity()` locks Category and Product-family identity rows before Scope/Assignment.
- `get_or_create_catalog_scope()`, `grant_catalog_role()`, and `revoke_catalog_role()` lock Scope and/or Assignment rows.
- GTIN request/review paths lock package/revision/assignment/request rows.
- Review/publication paths lock revision, identity, request, group and authority rows.
- Measurement revision creation locks MeasurementUnit; publication locks both MeasurementUnitRevision and MeasurementUnit.

Therefore a SELECT-only Runtime principal cannot execute the current ORM lock paths even if all reads are granted. Conversely, broad table-level UPDATE grants merely to make `select_for_update()` work would reopen direct-DML paths.

This is a first-class blocker, not a minor GRANT detail. The final design must choose and test one of:
1. Narrow column-level UPDATE privileges on lock-target tables, with database triggers/constraints that make unauthorized direct updates fail closed and with explicit tests for every granted column.
2. A fixed SECURITY DEFINER lock/coordinator API that performs the required row locks under a non-login owner role and exposes only typed, bounded operations.
3. A redesigned lock protocol using database advisory locks or another proven primitive, with collision-resistant lock keys and matching transaction semantics in Django and PostgreSQL.

No option is selected here. The actual Runtime acceptance suite must execute the real ORM lock paths under the candidate principal, then prove that direct UPDATE to every column made writable solely for locking is rejected or cannot change protected state.



## 10. Source inventory of ORM row-lock targets

The current Catalog/Measurement service scan found the following `select_for_update()` targets. Each listed relation requires the PostgreSQL row-lock privilege described in §9 if the query executes under Runtime.

| Service module | Current lock targets |
|---|---|
| `catalog/services/attribute_values.py` | CategoryRevision → ProductRevision → ProductModelRevision/ProductVariantRevision owner as applicable → Product/Model/Variant attribute-value row. The choice-value query now uses `of=("self",)` to avoid locking its joined immutable AttributeDefinitionRevision/AttributeDefinition rows. |
| `catalog/services/authorization.py` | CatalogRoleAssignment candidates (`of=("self",)`); Category; Product-family identity targets; VariantPackage; generic supported identity rows; CatalogScope; selected CatalogRoleAssignment rows. |
| `catalog/services/category_transfer.py` | Source/target Category rows, locked in sorted PK order. |
| `catalog/services/gtin.py` | VariantPackageRevision (`of=("self",)`); GTINCurrentAssignment (`of=("self",)`); GTINChangeRequest (`of=("self",)` where joined relations are selected); current-assignment rows. |
| `catalog/services/lifecycle.py` | Product → ProductModel → ProductVariant identity rows, each in stable PK order. |
| `catalog/services/media.py` | Owner revision; MediaAsset; MediaDerivative; owner identity/revision; CatalogMediaUsage. |
| `catalog/services/publication.py` | Member revision classes; owner identity rows; CatalogReviewRequest; Category hierarchy identities; CatalogPublicationGroup; CatalogPublicationGroupMember; publication requests and revisions. |
| `catalog/services/review.py` | Revision target rows; CatalogReviewRequest; identity chain for lifecycle decisions. |
| `catalog/services/revisions.py` | Category; AttributeDefinition; MeasurementUnit; Product; ProductModel; ProductVariant; BrandRevision; AttributeChoice; CategoryRevision. |
| `catalog/services/variant_packages.py` | ProductVariant; VariantPackage; PackageType. |
| `catalog/services/relationships.py` | Relationship endpoint revision rows; ProductRelationship identity. |
| `measurement/services.py` | MeasurementUnit; MeasurementUnitRevision. |

### 10.1 Joined query lock scope

Django's default `select_for_update()` may lock rows from joined `select_related()` relations. The current source explicitly narrows joined lock targets with `of=("self",)` for:
- CatalogRoleAssignment permission candidates joined to Scope;
- GTIN package/current/request queries joined to related assignment/revision objects;
- AttributeValue choice mutation joined to its immutable definition revision and definition.

Queries without joined relations lock only their target model rows. Any future `select_related()` added to a locking query must either specify `of` deliberately or document why every joined row belongs in the global lock order.

This inventory is a source scan, not yet a complete wait-for graph: trigger-acquired row locks, deferred-FK checks, unique-index waits and locks acquired inside SECURITY DEFINER/trigger functions must still be merged into the same graph.



## 11. Verification checkpoint (2026-11-22)

- **Catalog/Measurement full regression #45021099858 — SUCCESS**, tested commit `fd409da00db3de15e865a0c5125813b7c13b7867`. The log reports **349 tests, OK**. This includes the independent-connection Measurement base-unit partial-unique-index wait test.
- **Disposable PostgreSQL privilege proof #45022525482 — SUCCESS**, tested commit `55358b3c84d6aa22bce4fc05e9b345efb4f611f3`. The proof now explicitly verifies that the SELECT-only Runtime principal receives SQLSTATE 42501 for `SELECT FOR UPDATE` on Catalog identity/governance and Measurement relations. This confirms the read-only candidate cannot run current ORM row-lock paths; it does not establish the final Runtime grant model.
- **PostgreSQL 18 pgsodium Ed25519 compatibility proof #45022525491 — SUCCESS**, same tested commit. This remains isolated compatibility evidence, not production signer integration.
- **Combined Catalog/Measurement regression #45022053143 — FAILURE**, tested commit `5c64b9978fd8ee0de1859c8d5c5aa8acc1f37492`. The log reports 353 tests with one failure and one error. The Category Scope idempotency and Scope unique-index race tests passed. The two defects were test-harness issues: the review test omitted the `create_category` import; the assignment-race test needed a nested savepoint so its GUC context could reset after the expected unique violation. The savepoint correction is commit `444eb8327834ac357ddaace498d0b6b4f8cbef99`; the import correction is commit `b7622cc7f4e38a1a4b9a5c79203dfc56961fe715`.
- **Combined Catalog/Measurement regression #45022836068 — FAILURE**, tested commit `5bcbe46d47285da44b5b0d8ece8ffef501b08a9a`. The log reports 354 tests: 353 passed and one error, solely the missing `create_category` import in the review-request fixture. The attribute joined-row lock regression, Measurement base-unit race, Category Scope idempotency, Scope unique-index race, and RoleAssignment unique-index race all passed in this run.
- **Final combined Catalog/Measurement regression #45023215102 — IN PROGRESS**, tested commit `b7622cc7f4e38a1a4b9a5c79203dfc56961fe715`. This run includes the review-test import correction and all current code/test changes. Do not mark the new tests Verified until this exact run completes successfully.

The successful 349-test run is not the final Runtime-positive acceptance test: it runs the normal test principal, not the eventual least-privilege Runtime identity. The successful privilege proof is a negative proof for the deliberately read-only candidate. Both limitations remain explicit.



### 11.1 Next queued GTIN race test

A further independent-connection test was added after the current full regression was queued:
- `catalog/test_gtin.py` now coordinates two actors on two different published package revisions, makes both pass the pending-request precheck, then verifies that the `catalog_gtin_pending_identifier_uniq` partial unique index is the serialization point for the shared GTIN.
- The first transaction is held after its request/event insert; the second must be observed waiting on `catalog_gtinchangerequest`, then rejected after the first commits.
- Test commits: `1ab0f6945eb1f6ab35c121e04b9a72c8fe1e8b12` plus PostgreSQL-only guard `0c411445a19661fd1b7a1dc30d17a57b31e4a241`.
- CI run `45024699229` is queued behind the current run `45023215102`; do not mark the GTIN race Verified until its exact run passes.


### 8.7 Signed Product-create verifier / Installer boundary reconciliation — 2026-12-07

The detailed source trace is recorded in [C8.1 Signed Product Create verifier / trigger trace](../reports/CATALOG_C8_1_SIGNED_PRODUCT_CREATE_VERIFIER_TRIGGER_TRACE_2026-12-07.md). This section corrects the former §8.1 wording: the Django adapter does not acquire locks; the verifier SQL does. The migration creates the history trigger as INVOKER, but the Installer-managed installed state changes the function owner/security/search_path/ACL to the dedicated `pinmarket_initial_history_writer` role. No architecture decision or production grant is inferred from this source reconciliation.



## 8.8 Current-branch sequence / routine reconciliation addendum — 2026-12-07

The current branch source review and post-0050 artifact reconciliation are recorded in [C8.1 Runtime Sequence and Routine Reconciliation](../reports/CATALOG_C8_1_RUNTIME_SEQUENCE_ROUTINE_RECONCILIATION_2026-12-07.md), with the exact 49-row [sequence consumer map](../reports/data/CATALOG_C8_1_SEQUENCE_CONSUMER_RECONCILIATION_2026-12-07.csv).

Corrections to this v1 inventory:
- The branch label in the original header is historical; current source was reconciled against f1/installer-v6-implementation at 09453901ba7930326064b384654aee3c471c4b48.
- The older 78-table / 74-sequence reference is superseded. Current post-0050 inventory is 49 Catalog/Measurement tables and 49 identity sequences.
- All 49 sequence owners and source-observed table writers are mapped, but the per-operation privilege disposition remains OPEN. Runtime/Migrator/Verifier each had zero direct privileges on the 49 sequences in the disposable inventory; Owner had all. The Installer separately grants USAGE on the ProductCategoryAssignment identity sequence to the dedicated initial-history writer. No blanket sequence grant is approved.
- Five non-trigger-attached routines have been source-reviewed. Three are helper functions invoked by attached triggers; two are orphan trigger functions left after a later replacement or table removal. PUBLIC EXECUTE remains an ACL issue; no revoke/drop is authorized by this addendum.
- F1 integrated workflow [47805569218](https://github.com/a7367reza/Catalog/actions/runs/47805569218) passed all three jobs on tested code SHA 31435d741c205c68a2c12af369c26033e4314220. This does not prove the general Runtime matrix or close C8.1.

**Disposition unchanged:** provisional source-derived matrix only; no GRANT script, role/ACL decision, target DB action, or deployment authorization. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked; DQ-10 remains unresolved.


## DQ-10-B approved architecture reconciliation — 2026-12-07

The consolidated decision register records **DQ-10-B — APPROVED (2026-11-22)**. Its normative direction is typed operation/table-specific SECURITY DEFINER lock coordinators and signed write operations, fixed safe search_path, non-login verifier ownership, locks acquired within the caller's transaction, post-lock security-state revalidation, exact Runtime EXECUTE grants, and verifier-owned trigger-maintained writes. Broad table UPDATE grants must not be added merely to satisfy ORM select_for_update().

This supersedes the stale DQ-10 unresolved wording above. F-01 is a distinct identifier; where its older candidate alternatives conflict with approved DQ-10-B, DQ-10-B governs. The matrix remains provisional because implementation-level coordinator coverage, per-operation grants, trigger invoker migration, sequence/routine ACLs, positive Runtime tests, negative direct-DML tests, and full wait-graph acceptance are incomplete. No GRANT script or target DB action is authorized. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked. See [DQ-10-B authority reconciliation](../reports/CATALOG_C8_1_DQ10_B_AUTHORITY_RECONCILIATION_2026-12-07.md).


## C8.1 operation-to-coordinator coverage reconciliation — 2026-12-07

The 73 ORM lock callsites are grouped into 12 logical operation families in [the Operation-to-Coordinator Coverage Matrix](../reports/CATALOG_C8_1_OPERATION_COORDINATOR_COVERAGE_MATRIX_2026-12-07.md). The current fixed Runtime signed domain operation evidenced in Installer SQL is Product Create only (`catalog_security.consume_signed_command(bytea,bytea)`). No fixed signed operation coverage was evidenced for the other ordinary service families in this audit.

The coverage IDs in the report are descriptive group labels, not proposed PostgreSQL function names. Each operation must have a fixed typed contract, fixed safe search_path, NOLOGIN verifier ownership, locks held in the caller's transaction, post-lock authorization/state revalidation, exact signed mutation, atomic Audit/Outbox, and exact Runtime EXECUTE. Trigger-maintained writes must use verifier-owned paths. No broad UPDATE grants or generic caller-selected lock API are permitted. This remains a source-derived coverage matrix, not an approved grant script. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.
