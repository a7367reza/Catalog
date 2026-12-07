# C8.1 Domain Mutation Audit / Outbox Coverage Matrix — 2026-12-07

## Disposition

**Source-level coverage checkpoint only. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.** This report completes the next authorized action from the Audit/Outbox contract reconciliation: map concrete service mutations to current Audit/Outbox callsites and the closed event registry.

This is not a decision that every draft mutation must emit a public domain event. Where the product/audit policy is not explicit, the row is marked **POLICY DECISION REQUIRED** rather than silently inventing an event. No implementation, schema, ACL or runtime behavior is changed.

## 1. Evidence boundary

- Repository: `a7367reza/Catalog`
- Branch: `f1/installer-v6-implementation`
- Reviewed HEAD before this checkpoint: `89f7f6f6526ae67ca21ebe6ef95939b899f8fac9`
- Main base: `5a6ccd019de8115b7799a325c15b81fc1606a818`
- Sources inspected: `catalog/services/event_registry.py`, `audit.py`, `revisions.py`, `review.py`, `publication.py`, `media.py`, `attribute_values.py`, `attributes.py`, `relationships.py`, `variant_packages.py`, `category_transfer.py`, and `signed_product_create.py`.
- Existing service code was inspected through GitHub committed-file reads. No local Working Tree, database, workflow, staging or production environment was accessed.

## 2. Concrete operation-to-event matrix

| Mutation / service operation | Current Audit/Outbox callsite | Registry contract | Coverage disposition |
|---|---|---|---|
| `create_category` | None in `revisions.py` | No Category-created spec | POLICY DECISION REQUIRED; no event currently emitted |
| `create_category_revision` | None | No revision-created spec | GAP if draft revision creation is in audit scope; otherwise document explicit exclusion |
| `create_attribute_definition` | None | No definition-created spec | POLICY DECISION REQUIRED |
| `create_attribute_definition_revision` | None | No revision-created spec | GAP / POLICY DECISION REQUIRED |
| `create_product` legacy Django path | None in adapter | No Product-created spec | Legacy path remains feature-flag dependent; event policy not established here |
| Signed Product create | Adapter calls only `catalog_security.consume_signed_command`; no Python helper call | No Product-created event in Python registry | Inspect fixed SQL routine and Installer ledger/outcome separately before claiming missing or present Audit/Outbox |
| `create_product_model`, `create_product_variant` | None | No identity-created specs | POLICY DECISION REQUIRED |
| `create_product_revision`, `create_product_model_revision`, `create_product_variant_revision` | None | No revision-created specs | GAP if draft revision creation is in scope; explicit exclusion otherwise |
| `create_attribute_choice`, `create_attribute_choice_revision` | None | No choice-created/revision-created specs | POLICY DECISION REQUIRED |
| `create_category_attribute` | None | No category-attribute configuration spec | POLICY DECISION REQUIRED |
| `set_attribute_value`, `set_attribute_value_choices` | None | No typed Attribute Value event specs | POLICY DECISION REQUIRED; distinguish replace/upsert semantics and choice-set replacement |
| `create_product_relationship_revision` | None | No relationship-revision-created spec | GAP / POLICY DECISION REQUIRED |
| `create_variant_package`, `create_variant_package_revision` | None | No package-created/revision-created specs | GAP / POLICY DECISION REQUIRED |
| `submit_catalog_revision` | Yes, `REVISION_SUBMITTED` | `catalog.revision.submitted.v1` | PRESENT; revision owner and exact request/action/approval count are bound |
| `start_catalog_review` | Yes, `REVIEW_STARTED` | `catalog.review.started.v1` | PRESENT |
| `decide_catalog_review` | Yes, `REVIEW_APPROVE` or `REVIEW_REJECT` | `catalog.review.approve.v1` / `catalog.review.reject.v1` | PRESENT; decision row/status/comment recorded |
| `withdraw_catalog_review` | Yes, `REVIEW_WITHDRAWN` | `catalog.review.withdrawn.v1` | PRESENT |
| `submit_catalog_identity_lifecycle` | Yes, identity-specific RETIRE/RECOVER submitted action | Product / ProductModel / ProductVariant lifecycle submitted specs | PRESENT |
| Approved lifecycle application in `decide_catalog_review` | Yes, identity-specific RETIRED/RECOVERED event plus review decision event | Product / ProductModel / ProductVariant lifecycle result specs and Review decision spec | PRESENT; two events are intentionally emitted in the same outer transaction |
| `create_catalog_publication_group` | Yes, `PUBLICATION_GROUP_CREATED` | `catalog.publication_group.created.v1` | PRESENT |
| `publish_catalog_publication_group` | Yes, one `REVISION_PUBLISHED` per revision plus `PUBLICATION_GROUP_PUBLISHED` | `catalog.revision.published.v1`, `catalog.publication_group.published.v1` | PRESENT; same transaction as revision status/current-pointer and group updates |
| `add_catalog_media_usage` | Yes, `CATALOG_MEDIA_USAGE_ADDED` | `catalog.media.usage_added.v1` | PRESENT |
| `remove_catalog_media_usage` | Yes, `CATALOG_MEDIA_USAGE_REMOVED` | `catalog.media.usage_removed.v1` | PRESENT; append occurs before delete, under same atomic transaction |
| `ingest_catalog_image_asset` | No helper call in public service wrapper | No asset-ingested event spec | POLICY DECISION REQUIRED; internal ingest helper not treated as an event contract |
| `review_catalog_media_asset_rights` | No helper call in public service wrapper | No media-rights-reviewed event spec | POLICY DECISION REQUIRED; approval/rejection is a material governance transition |
| Category Transfer submit / source approve / target approve / reject / commit | No corresponding Django lifecycle service or helper call found; `category_transfer.py` contains lock/leaf validation helpers only | Five matching transfer event specs exist | REGISTRY-ONLY / NO CALLER. Do not treat registry entries as implemented workflow coverage; full workflow remains absent |
| Outbox delivery claim / lease / retry / acknowledge | No dispatcher/worker found in current Catalog service tree | Not applicable | NOT IMPLEMENTED / NOT ACCEPTED; separate owner decision and privilege contract required |

## 3. Closed registry versus live callsites

The current registry contains the following event families:
- Governance: Scope created, Role granted/revoked, Admin bootstrapped.
- Media Usage: added/removed.
- Review/publication: revision submitted, review started/approved/rejected/withdrawn, revision published, publication group created/published.
- Product-family lifecycle: Product, ProductModel and ProductVariant retire/recover submitted and completed.
- Category Transfer: submitted, source approved, target approved, rejected and committed.

A registry entry proves only that a pair of action/event strings and a closed payload shape are accepted by the Python validator. It does **not** prove that a service invokes the helper, that the event is written by a verifier-owned SQL path, or that the operation is reachable under the intended Runtime identity.

The five Category Transfer entries are the clearest example: the registry accepts them, but the reviewed service module has only lock/leaf validation helpers and no submit/decide/apply lifecycle. The entries must remain classified as registry-only until a real operation exists.

## 4. Policy questions that must not be silently decided

Before adding event types mechanically, the owner/product contract must distinguish:
1. **Draft construction events** — Should every identity/revision/attribute configuration/typed value write produce an immutable event, or should the audit trail begin at submission/review/publication? If excluded, record the exact exclusions and rationale.
2. **Asset governance events** — Should asset ingestion and media-rights approval/rejection be audited separately from attaching/removing an asset to an entity revision?
3. **Attribute Value changes** — If in scope, whether a single upsert event and a distinct choice-set replacement event are required; payload must avoid raw sensitive/user-entered values unless explicitly approved.
4. **Signed Product Create** — Inspect the actual Installer routine and immutable ledger/outcome contract to determine whether it already records an audit-equivalent fact. Do not duplicate or assume an Audit/Outbox append from the Python adapter.
5. **Category Transfer** — The five registry entries do not authorize a workflow. Its eventual submit/decision/commit operations must each be tied to the approved typed coordinator and actual persisted decision/assignment rows.
6. **Outbox delivery** — Delivery-state transitions are not domain events. A separate worker boundary must not be conflated with the immutable domain append.

## 5. Required next work after policy resolution

1. Obtain or locate an explicit decision for the audit boundary of draft construction, attribute values and media-rights review. If no approved decision exists, keep these operations blocked from automatic event expansion.
2. Inspect the Product-create Installer SQL function, trigger ownership, ledger/outcome rows and exact ACL to classify its audit-equivalent evidence without adding a duplicate event.
3. For each in-scope mutation, define one fixed action/event pair and exact payload schema; bind Actor from the authenticated/signed command, aggregate/revision identity from locked rows, and before/after state where necessary.
4. Add caller-level tests for success, semantic mismatch, idempotent retry, conflicting event ID and rollback after append. For fixed Runtime operations, run positive and direct-DML-negative tests under the exact intended non-owner principal on a migrated real schema.
5. Keep Category Transfer and Outbox delivery marked unimplemented until their own typed operation and privilege contracts exist.

## 6. Tests, changes and gate

- Tests/workflows: **not run**; source/documentation reconciliation only.
- No application code, event registry, SQL, migration, role, grant, ACL, key, feature flag, target database or deployment changed.
- No decision to audit every draft mutation was made.
- `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0` remains unchanged.
- DQ-10-B remains approved.
- C8.1 remains **OPEN / BLOCKING — NO-GO**; C8.2 remains blocked.

**Next authorized action:** reconcile the above policy questions against the approved decision register and existing product/audit policy. Only after that, finalize the event contract set and implement the fixed operation boundary; do not generate events solely to fill registry gaps.
