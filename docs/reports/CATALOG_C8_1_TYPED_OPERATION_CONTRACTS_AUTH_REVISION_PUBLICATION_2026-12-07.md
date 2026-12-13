# C8.1 Typed Operation Contract Freeze — AUTH, Scope, Revision and Publication

**Date:** 2026-12-07  
**Repository ref reviewed:** `f1/installer-v6-implementation`  
**PR:** #21  
**Review type:** read-only source and Installer contract analysis  
**Disposition:** contract baseline proposed; implementation and acceptance remain OPEN. No SQL routine names or grants are authorized by this report.

## 1. Scope and evidence

Reviewed the live PR metadata and branch files:

- `catalog/services/authorization.py`
- `catalog/services/revisions.py`
- `catalog/services/publication.py`
- `ops/catalog_security_installer/sql/020_objects.sql`
- `docs/decisions/CATALOG_COMMERCE_DECISION_REGISTER.md`
- Product Roadmap, Open Decisions, Project State, Document Index and project handoff.

The branch currently contains the Django service operations described below. Installer v6's reviewed fixed Runtime domain entrypoint remains `catalog_security.consume_signed_command(bytea,bytea)`, whose implemented operation is signed Product Create. The installer SQL is consolidated in `020_objects.sql`; there is no `030_grants.sql` at the reviewed path. The existing signed command's lock prefix is command/nonce advisory locks, Category identity, Actor `FOR SHARE`, then every eligible authority Assignment `FOR UPDATE` in ascending Assignment ID. The function is owned by the NOLOGIN verifier and has an exact Runtime EXECUTE grant. This is evidence for Product Create only, not for the ordinary Django operations in this report.

DQ-10-B is APPROVED and governs: fixed typed SECURITY DEFINER operations, fixed safe `search_path`, verifier-owned mutation/trigger paths, transaction-local lock retention, post-lock revalidation, and exact Runtime EXECUTE. Broad Runtime UPDATE grants and generic caller-selected lock APIs are excluded.

## 2. Contract rules common to all operations

Every future fixed operation must define, before SQL implementation:

1. **Typed request:** fixed operation code and fixed scalar/array argument types. No caller-selected model/table, SQL, column, lock mode, predicate, or dynamic routine name.
2. **Actor binding:** Actor identity is derived from the authenticated/signed request and revalidated against the current user row after its prescribed lock. A caller-supplied Actor ID is not authority.
3. **Scope binding:** permission code, target identity kind, and target ID are fixed by the operation. Recompute the applicable entity/category/global authority after locks; never trust a client-selected scope as authorization.
4. **Lock contract:** enumerate exact relation rows, lock mode, deterministic ordering, and cross-operation prefix. Include trigger, FK/key-share, unique-index, advisory and joined-row effects.
5. **Post-lock validation:** re-read status, ownership, parent pointers, active flags, revision pins, permission membership and any discovery-read fields after the serialization locks.
6. **Atomic write:** domain mutation, Audit event and any required Outbox record commit or roll back together. A successful routine must not commit independently of the caller's outer transaction.
7. **Privilege contract:** one NOLOGIN verifier-owned implementation per fixed operation or explicitly justified fixed operation group; exact Runtime EXECUTE only; no PUBLIC EXECUTE; safe fixed search path.
8. **Acceptance:** positive and negative tests under the exact intended non-owner Runtime principal on the real migrated schema, including direct-DML denial, replay/idempotency, rollback, and two-connection concurrency schedules.

Coverage IDs below are descriptive labels, not proposed PostgreSQL function names.

## 3. AUTH / Scope operation contracts

### AUTH-SCOPE-CREATE — get or create a non-global Scope

**Current service:** `get_or_create_catalog_scope(actor, scope_type, target)`.

- **Input:** `scope_type ∈ {CATEGORY, ENTITY}`; `target_kind` from the explicit allowlist (Category, Product, ProductModel, ProductVariant, ProductRelationship, AttributeDefinition, AttributeChoice, Brand, VariantPackage); typed `target_id`. GLOBAL creation remains bootstrap-only.
- **Actor:** authenticated active actor; authority is `catalog.permission_manage` in the target scope's applicable hierarchy.
- **Current lock sequence:** target identity first; for Product-family targets, Category → Product → Model/Variant/Package identity chain with stale-parent/category revalidation; then existing Scope row if present; then authority Assignment lookup/lock. A missing Scope is serialized by the unique scope constraint and `get_or_create`.
- **Mutation:** create the exact typed Scope only if absent; return existing Scope idempotently otherwise.
- **Audit/Outbox:** `CATALOG_SCOPE_CREATED` calls `record_catalog_event`; the helper validates the event and atomically creates/reuses both immutable `CatalogAuditEvent` and idempotent `CatalogOutboxEvent` rows inside the caller's transaction. This occurs only on creation.
- **Concurrency evidence refinement:** the source already contains PostgreSQL two-connection tests for target-identity-before-authority ordering, an authority-revocation race against Scope creation, concurrent same-Category Scope creation idempotency, and the unique-index duplicate wait. These tests are present in `catalog/test_governance.py` but are not included in the current F1 workflow's explicit Django test command. The ordered `first()` lock is one selected authority row, not the full candidate set; whether that is sufficient for Grant must be tested against cross-scope authority revocation. See the dedicated AUTH/Scope reconciliation report.

### AUTH-ROLE-GRANT — grant a role to another active user

**Current service:** `grant_catalog_role(actor, user, role, scope)`.

- **Input:** `grantee_user_id`, closed `role` enum, `scope_id`.
- **Actor:** active grantor; self-grant is denied. The requested role's permission set must be a subset of the grantor's effective authority role.
- **Current lock sequence:** Scope row → selected authority Assignment → existing active target Assignment lookup. The grantee active flag and role-permission sets are read but not explicitly row-locked in this function.
- **Mutation:** insert the exact assignment if no active matching assignment exists; otherwise return the existing active assignment.
- **Audit/Outbox:** `CATALOG_ROLE_GRANTED` calls `record_catalog_event`, which atomically creates/reuses the Audit and Outbox rows with the assignment in the same transaction.
- **Concurrency evidence refinement:** Grant's selected-authority-then-target lock set differs from Revoke's sorted union, but this difference alone is not evidence of a deadlock. Both operations lock their target Scope first, which serializes operations on the same Scope; the Grant target Assignment belongs to the grantee, whereas the selected authority Assignment belongs to the grantor. A cross-scope Grant-versus-revocation schedule is still needed to prove post-wait authority revalidation. Existing tests prove permission-bundle registry immutability and active-assignment uniqueness waits. The grantee's active-state read is not explicitly row-locked and requires a stated linearization policy. See the dedicated AUTH/Scope reconciliation report.

### AUTH-ROLE-REVOKE — revoke a specific assignment

**Current service:** `revoke_catalog_role(actor, assignment)`.

- **Input:** `assignment_id`; Scope is discovered from the assignment, then re-read under lock.
- **Actor:** active actor with current `catalog.permission_manage` authority over the Scope.
- **Current lock sequence:** discover Scope ID; lock Scope; discover authority candidates; lock the union of candidate and target Assignment IDs in one ascending-PK statement; re-select authority; then re-read target Assignment. Retry is bounded to five candidate-set stabilization attempts.
- **Mutation:** inactive assignment returns false; active assignment is revoked. The last active GLOBAL ADMIN assignment cannot be revoked.
- **Audit/Outbox:** `CATALOG_ROLE_REVOKED` includes before/after state and authority evidence; `record_catalog_event` atomically pairs the Audit and Outbox rows with the revoke.
- **Concurrency evidence refinement:** the existing two-connection revoke regression deliberately creates a lower-PK target and higher-PK authority and proves the sorted union avoids the historical deadlock schedule. The ScopeAssignment tests also cover revocation blocking a waiting Scope lookup. Remaining work is cross-scope Grant/revoke proof, Actor/grantee active-state semantics, and the verifier-owned DB boundary; see the dedicated AUTH/Scope reconciliation report.

### AUTH-CHECK — internal authorization barrier, not a public mutation

**Current helpers:** `require_catalog_permissions`, `require_catalog_permission`, and scope authority helpers.

- Permission checks accept Python object instances and permission-code strings. They are useful service barriers, not suitable generic Runtime SQL APIs.
- `require_catalog_permissions` locks candidate Assignment rows with `FOR UPDATE OF a` in ascending PK order and resolves ENTITY before CATEGORY before GLOBAL, with PK tie-break.
- The helper's explicit `of=("self",)` excludes joined Scope rows from the row-lock target. This is a source-level fact; generated SQL has not yet been captured.
- Permission-role mappings and Actor state are read outside a fixed verifier operation. Their mutability/serialization must be decided.
- Treat authorization as an internal step embedded in each signed domain operation; do not expose a caller-controlled “check arbitrary permission on arbitrary target” coordinator.

## 4. Revision operation contracts

The current `revisions.py` exposes distinct domain mutations. They must not be collapsed into a generic polymorphic “create revision” API.

| Descriptive ID | Current service | Typed identity inputs | Observed lock / validation boundary |
|---|---|---|---|
| REV-CATEGORY-CREATE | `create_category` | Actor only | Global `catalog.edit_draft` check then Category insert; no target identity exists yet |
| REV-CATEGORY-REVISION-CREATE | `create_category_revision` | category ID, optional parent revision ID, content | Discover child/parent Category IDs; lock all Category identities ascending PK; authorize child; re-read parent revision and validate ancestry/cycles; insert revision |
| REV-ATTRIBUTE-DEFINITION-CREATE | `create_attribute_definition` | code, scope, data type | Global edit permission then fixed definition insert |
| REV-ATTRIBUTE-DEFINITION-REVISION-CREATE | `create_attribute_definition_revision` | definition ID, revision fields, optional MeasurementUnit ID | Lock definition; authorize; optionally lock MeasurementUnit and revalidate active/current published revision; insert pinned revision |
| REV-PRODUCT-CREATE | `create_product` | Category ID, command ID | Signed path delegates to the existing fixed Product Create command when enabled; legacy ORM fallback remains in source but feature flag is 0. Do not enable it or treat it as accepted Runtime behavior |
| REV-PRODUCT-MODEL-CREATE | `create_product_model` | Product ID | Lock Product; authorize and check effective lifecycle; insert Model |
| REV-PRODUCT-VARIANT-CREATE | `create_product_variant` | Product ID, optional Model ID, SaleUnit ID | Lock Product then optional Model; authorize and validate parent/effective lifecycle; validate SaleUnit and insert Variant |
| REV-PRODUCT-REVISION-CREATE | `create_product_revision` | Product ID, CategoryRevision ID, optional BrandRevision ID, content | Optional BrandRevision lock precedes Product lock; validate active Product and CategoryRevision ownership; authorize Product; insert pinned revision |
| REV-PRODUCT-MODEL-REVISION-CREATE | `create_product_model_revision` | Model ID, ProductRevision ID, content | Initial discovery reads; effective-active lock of Model; authorize against ProductRevision; lock/revalidate Model parent; insert |
| REV-PRODUCT-VARIANT-REVISION-CREATE | `create_product_variant_revision` | Variant ID, ProductRevision ID, optional ModelRevision ID, quantities | Initial discovery; lifecycle lock; authorization; Variant lock; MeasurementUnit lock and current SaleUnit revision validation; validate Product/Model revision pins and quantity divisibility; insert |
| REV-ATTRIBUTE-CHOICE-CREATE | `create_attribute_choice` | AttributeDefinition ID, code | Lock definition; authorize; enforce choice data type; insert Choice |
| REV-ATTRIBUTE-CHOICE-REVISION-CREATE | `create_attribute_choice_revision` | Choice ID, revision fields | Lock Choice; authorize; insert revision |
| REV-CATEGORY-ATTRIBUTE-CONFIGURE | `create_category_attribute` | CategoryRevision ID, AttributeDefinition ID, optional pinned definition revision and typed choice-revision ID set | Lock CategoryRevision then Definition; require draft category revision and published exact definition revision; authorize; insert config and exact choice links |

### Revision contract gaps to close before implementation

- **Discovery vs lock:** several services discover owner/revision relationships before locks. The contract must state which discovery fields are re-read and which changed relationships cause a clean retry.
- **Lock-order variance:** ProductRevision locks optional BrandRevision before Product; ProductModelRevision and ProductVariantRevision use lifecycle locks, authorization, and later owner locks; VariantRevision additionally locks MeasurementUnit. These paths need one cross-operation lock graph, not an assumed uniform Product → Model → Variant sequence.
- **Revision numbering:** `Max(revision_number)+1` is safe only if the owning identity lock is the serialization boundary for every writer, including direct SQL and alternate services.
- **Immutable pins:** exact Category/Brand/Product/Model/Variant/Measurement revisions must be checked for owner identity and state after relevant locks.
- **Audit/Outbox gap:** the reviewed revision-creation functions do not show explicit `record_catalog_event` calls. The helper itself is verified to atomically create/reuse both `CatalogAuditEvent` and `CatalogOutboxEvent`; decide which revision-create operations require events and add/verify those calls before acceptance. Do not infer uniform event coverage from the helper's existence.
- **Trigger effects:** Category hierarchy, MeasurementUnit, CategoryAttribute and typed-choice writes may activate trigger-side locks or writes. These must be included in the verifier-owned mutation design.
- **Input shape:** preserve fixed per-operation field lists and enum constraints. Arrays such as allowed choice revision IDs require bounded cardinality, duplicate rejection, deterministic sorting and exact membership validation.

## 5. Publication operation contracts

### PUB-GROUP-CREATE — assemble an approved set of revisions

**Current service:** `create_catalog_publication_group(actor, review_request_ids)`.

- **Input:** Actor plus a non-empty, duplicate-collapsed set of review-request IDs. Future signed contract must define maximum cardinality and canonical order.
- **Current lock sequence:** lock ReviewRequest rows by PK; validate PUBLISH/APPROVED and DRAFT target revisions; reject already-member requests; lock Category child/parent identities by PK; run dependency validation (typed endpoint revision and identity/owner locks); lock/resolve all `catalog.publish` Assignment candidates; insert Group and ordered Members.
- **Mutation and Audit/Outbox:** Group and Members are written in the atomic service transaction; `PUBLICATION_GROUP_CREATED` calls `record_catalog_event`, which atomically pairs the Audit row with its Outbox row.
- **Open issues:** the dependency validator's exact lock set and generated SQL need capture; uniqueness races on group membership must be proved at database level; verify the paired Audit/Outbox writes roll back with the group if any step fails and are compatible with the verifier-owned database write boundary.

### PUB-GROUP-PUBLISH — publish every member atomically

**Current service:** `publish_catalog_publication_group(group_id, actor)`.

- **Input:** Actor plus one Group ID. Membership is read from the locked group, not supplied by caller.
- **Current lock sequence:** Group → Members by PK → ReviewRequests by PK → all member Revision rows in closed model-priority/PK order → affected Category identities by PK → dependency endpoint revisions and Product/Model/Variant plus non-product owner identities → publish-permission Assignments. Then validate dependency order and revision state.
- **Mutation:** set transaction-local publication group context; mark exact revisions PUBLISHED; update each owner's current-published pointer; mark matching ReviewRequests PUBLISHED; finally mark Group PUBLISHED.
- **Audit/Outbox:** one revision-published event per member plus publication-group-published event call `record_catalog_event`, which pairs each Audit row with its Outbox row within the same outer transaction.
- **Open issues:** owner pointer writes and trigger guards must be verifier-owned; exact trigger lock targets and deferred FK/unique waits need proof. The publication context GUC is transaction-local but is not by itself an authorization boundary. Verify paired Audit/Outbox rows and the full transaction roll back if any member, pointer, event or trigger fails.

These are separate fixed operations. Group creation and publication have different lock graphs, allowed state transitions, mutation surfaces and audit semantics; they must not share a generic “publish arbitrary revisions” entrypoint.

## 6. Proposed operation boundary (not SQL naming approval)

Freeze the following distinct semantic operations for contract/acceptance work:

- Scope create/get-or-create, Role grant, and Role revoke as three distinct AUTH mutations.
- Category/identity/revision creation operations as distinct typed operations listed in section 4.
- Publication Group create and Group publish as separate operations.
- Permission resolution remains an internal verifier step, not an exposed arbitrary query API.

This is a contract decomposition, not approval to create one routine per row immediately. Related operations may share private verifier-owned helpers only where their lock prefix, Actor/scope rules and privilege surface are demonstrably identical. No generic table lock helper is exposed to Runtime.

## 7. Required acceptance matrix

| Area | Positive acceptance | Negative / concurrency acceptance |
|---|---|---|
| Scope | Create each allowed typed scope; return existing idempotently; correct narrowest authority | Reject GLOBAL/non-allowlisted/stale target; concurrent create; authority revoke/grant race; cross-category parent move |
| Role grant | Grant within authority subset; idempotent existing assignment; audit event | Reject self-grant/inactive user/escalated role/invalid scope; concurrent grant vs revoke; prove consistent Assignment lock order |
| Role revoke | Revoke authorized assignment; preserve last global admin invariant | Reject unauthorized/stale authority; concurrent revoke/grant; no direct Assignment UPDATE/DELETE bypass |
| Revisions | Each operation creates exact owner-bound revision with valid pinned references and monotonic number | Wrong owner/status, stale parent/pin, invalid lifecycle, duplicate code/number, trigger failure, concurrent revision number allocation |
| Publication create | Approved request set becomes one ordered group; dependency closure and event atomic | Duplicate/already-grouped request, stale approval, invalid draft pin, missing dependency, concurrent group creation |
| Publication publish | Entire group and owner pointers publish atomically | Stale state/authority, incomplete dependency set, cycle, direct pointer/status DML, failure mid-group rolls back all state and events |
| Runtime boundary | Execute only fixed operation as intended non-owner Runtime; lock remains in caller transaction | Direct table DML denied; PUBLIC execute absent; verifier not login; wrong Actor/scope/replay rejected |

Every concurrency test must use two independent database connections and the real migrated schema. Reuse existing passing schedules; add only uncovered schedules.

## 8. Evidence still missing / explicit stop lines

1. Generated PostgreSQL SQL for default `select_for_update()` querysets and every joined relation. Source-level inspection is not a substitute for captured SQL.
2. A single cross-operation wait graph including Scope/Assignment, Category/identity, Revision/owner, MeasurementUnit, trigger side effects, partial unique indexes and deferred FK/key-share waits.
3. Trigger execution ownership and direct-DML denial for Scope, Assignment, revision, publication pointers and related tables.
4. Per-operation exact table/column/routine/sequence privileges and negative direct-DML proof under the actual non-owner Runtime principal.
5. Audit/Outbox coverage: preserve the verified `record_catalog_event` atomic Audit+Outbox helper for operations that call it; identify missing required events on Revision creation and prove its database write path is verifier-owned.
6. Positive/negative acceptance runs on exact branch HEAD and an independently reviewed contract.

No code, migration, Installer SQL, manifest, role, grant, revoke, ACL, key, feature flag, target database or deployment was changed. `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0` remains unchanged. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked pending formal C8.1 acceptance.
