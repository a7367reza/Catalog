# C8.1 Dynamic Registry and Commerce FK Expansion — 2026-12-07

## Disposition

This read-only source pass closes the exact source-level membership of three dynamic registries and records the concrete Commerce-to-Catalog FK edges found in the current branch. It does **not** close the global lock graph, certify generated SQL, or establish a Runtime privilege matrix.

**C8.1 remains OPEN / BLOCKING — NO-GO. C8.2 remains blocked. No grants or security architecture are approved.**

## Provenance

- Repository: `a7367reza/Catalog`
- Branch: `f1/installer-v6-implementation`
- Reviewed HEAD: `1860ebd792e649bbeee74db227af16ac8f9b2565`
- Main base: `5a6ccd019de8115b7799a325c15b81fc1606a818`
- Method: direct GitHub source reads of current branch files and recursive tree.
- No local Working Tree, database, or test environment was accessed.

## 1. Exact dynamic registry closure at source level

### Publication revision registry

`catalog/services/publication.py::_REVISION_TARGETS` has nine explicit revision targets:

| Registry model key | Owner field | Concrete revision model |
|---|---|---|
| `categoryrevision` | `category_revision` | CategoryRevision |
| `productrevision` | `product_revision` | ProductRevision |
| `productmodelrevision` | `product_model_revision` | ProductModelRevision |
| `productvariantrevision` | `product_variant_revision` | ProductVariantRevision |
| `attributedefinitionrevision` | `attribute_definition_revision` | AttributeDefinitionRevision |
| `attributechoicerevision` | `attribute_choice_revision` | AttributeChoiceRevision |
| `brandrevision` | `brand_revision` | BrandRevision |
| `variantpackagerevision` | `variant_package_revision` | VariantPackageRevision |
| `productrelationshiprevision` | `product_relationship_revision` | ProductRelationshipRevision |

The separate publication priority is explicit and orders Category, AttributeDefinition, AttributeChoice, Brand, Product, ProductModel, ProductVariant, VariantPackage, then ProductRelationship revisions. The registry is closed at this source location, but query-generated joined lock targets and related helper paths still require SQL capture.

### Relationship endpoint registry

`catalog/services/relationships.py::_ENDPOINTS` is a closed three-entry registry:

- PRODUCT → Product / ProductRevision / `product`
- MODEL → ProductModel / ProductModelRevision / `product_model`
- VARIANT → ProductVariant / ProductVariantRevision / `product_variant`

The endpoint resolver rejects values outside those keys and validates that the selected revision belongs to the selected identity. This is not an arbitrary model registry.

### Authorization scope-target lock allowlist

`catalog/services/authorization.py::_lock_scope_target_identity` explicitly accepts:

- Category
- Product, ProductModel, ProductVariant, VariantPackage (with the Category → Product-family identity chain)
- AttributeDefinition, AttributeChoice, Brand, ProductRelationship

The `target.__class__` lock branch is guarded by the explicit four-type tuple above. It must not be interpreted as a generic capability to lock arbitrary Django models. Dynamic Product-family parent discovery uses ordinary SELECT reads before the ordered Category/Product/Model/Variant locks; those discovery reads and subsequent validation are part of the transaction proof.

## 2. Commerce inbound FK edges into Catalog

The current `commerce/models.py` defines the following direct cross-app references:

| Commerce relation | Referenced Catalog relation | Delete behavior | Source-level implication |
|---|---|---|---|
| `commerce_storeproduct.product_variant_id` | `catalog_productvariant.id` | PROTECT | StoreProduct insertion/update has an FK check against ProductVariant; referenced-row key changes/deletes can conflict or wait with concurrent child writes |
| `commerce_commercialpackage.variant_package_id` (nullable) | `catalog_variantpackage.id` | PROTECT | CommercialPackage insertion/update has an FK check against VariantPackage; referenced-row key changes/deletes can conflict or wait with concurrent child writes |

Additional intra-Commerce chain:

- StoreOffer → StoreProduct (PROTECT)
- CommercialPackage → StoreOffer (PROTECT)
- Inventory → StoreProduct (PROTECT)
- InventoryMovement → Inventory (PROTECT)

The last two are listed only as existing model relationships. Inventory implementation/activation remains deferred and this report does not advance it.

### Interpretation boundary

These are **FK integrity edges**, not evidence that a Commerce service explicitly calls `select_for_update()` on Catalog rows. PostgreSQL referential-integrity checks can acquire key-share-style row locks on referenced keys and can wait against conflicting key updates/deletes. The exact timing and lock interactions must be established with concurrent real-database tests and the actual insert/update/delete SQL paths.

In this source snapshot, no dedicated `commerce/services.py` exists and the Commerce app consists of models, migrations, admin and tests. `CommercialPackage.clean()` reads StoreOffer → StoreProduct.product_variant_id and VariantPackage.product_variant_id to validate same-variant membership; its `save()` calls `full_clean()`. This application validation is not a substitute for the database FK or a concurrency-safe cross-row invariant. The model code alone does not prove that the same-variant invariant is protected against concurrent reassignment; however the referenced StoreProduct and VariantPackage relations are not shown as mutable through a dedicated Commerce service in this pass.

No reverse Catalog deletion path is authorized or assumed. Catalog identity rows are treated as durable product identities; the FK edges still belong in the global wait/dependency graph.

## 3. Media and Catalog ownership boundary reaffirmed

The preceding checkpoint established that Catalog media services lock MediaAsset and MediaDerivative relations owned by `media_assets`. This checkpoint adds no new media lock path. Together, Media and Commerce show that the C8.1 inventory cannot be bounded to Catalog/Measurement tables alone: it must include cross-app rows and inbound FK writers.

## 4. Caller-specific classification (still provisional)

| Operation | Caller / lock context | What is known | What remains unproven |
|---|---|---|---|
| Publication | ordinary Django service transaction | nine revision classes and explicit publication priority | exact SQL lock targets for every queryset/helper and principal privileges |
| Relationship revision creation | ordinary Django service transaction | three endpoint levels, revision-first then identity lock sequence | SQL capture, trigger side effects and effective principal |
| Scope target locking | ordinary Django service transaction | closed target allowlist and explicit Product-family chain | full call graph, query lock behavior and relation/column privilege proof |
| Commerce child insert/update | Commerce application transaction / DB FK check | two direct inbound Catalog FK edges | exact writer endpoints, isolation/transaction boundaries, concurrency waits and role grants |
| Commerce CommercialPackage validation | model `full_clean()` / save | cross-row same-variant read validation | race safety of the invariant under concurrent edits |
| Media rights review | media service transaction | MediaAsset is directly locked; derivative reads/verification occur | full cross-app lock graph and grants for media caller |

No caller class is collapsed into a single Runtime principal.

## 5. Merge decision — PR #21

At the time of this checkpoint, PR #21 is OPEN / DRAFT and points to `1860ebd792e649bbeee74db227af16ac8f9b2565`. The current head has zero GitHub check runs/status contexts and no PR review records. The successful integrated Installer v6 workflow remains tied to tested source SHA `31435d741c205c68a2c12af369c26033e4314220`, not the current docs-updated HEAD.

The tested-to-current comparison shows 39 commits ahead / 0 behind, and the intervening changes are workflow trigger/comment and documentation paths only; no application source, migration, Installer SQL, manifest or test source changed after the successful tested source snapshot.

**Decision: do not merge PR #21 yet.** The owner has delegated merge timing, but merging a Draft with no checks on its current HEAD and no review evidence would bypass a reasonable verification gate. This is a temporary hold, not a request for another permission. Before merge: mark ready for review, run the relevant workflow on the exact head, inspect the final diff and results, then merge only if the exact-head acceptance is green and the PR remains scoped to the approved Installer v6 work. This decision does not block read-only C8.1 analysis on the branch.

## 6. Remaining work

1. Capture generated SQL for default `select_for_update()` querysets, including any joined rows actually locked.
2. Trace concrete Commerce write endpoints and transaction boundaries (including admin/model save paths), then test concurrent FK insert versus referenced-key update/delete waits.
3. Test the CommercialPackage same-variant invariant under concurrent StoreProduct/VariantPackage changes; do not infer race safety from `full_clean()`.
4. Build the global lock/wait graph across Catalog, Measurement, Media, Commerce and trigger functions.
5. For each lock target, map exact principal, relation privileges, column UPDATE capability, routine EXECUTE, sequence access and FK/key-share effects.
6. Add positive lock tests and negative direct-DML tests only after the owner resolves the canonical DQ-10 record and F-01 decision.
7. Do not start C8.2 implementation until C8.1 is formally closed.

## 7. Verification and change boundaries

- GitHub source review: completed for publication, relationship, authorization, lifecycle, Commerce models/migrations, stores services and Media services/models.
- Tests/workflows: **not run** for this source/documentation-only checkpoint.
- No application code, migration, Installer SQL, role, grant, revoke, ACL, key, feature flag, database or deployment changed.
- `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`.
- PR #21 remains OPEN / DRAFT / NOT MERGED pending exact-head checks/review.
- C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.


## 8. Commerce writer entrypoints and legacy Store Product distinction — follow-up source check

A follow-up read of the current branch's Commerce admin, Commerce tests, Stores views and Stores models narrows the inbound-writer evidence:

- `commerce/admin.py` registers StoreProduct, StoreOffer, CommercialPackage, Inventory and InventoryMovement for Django admin. These registrations expose ordinary admin model-form write paths; this branch has no dedicated `commerce/services.py` or Commerce service-layer transaction API.
- `commerce/tests.py` currently verifies model ownership contracts and index-name limits. It does not exercise FK concurrency, cross-row CommercialPackage same-variant races, or Runtime-principal lock behavior.
- `CommercialPackage.save()` calls `full_clean()`; its validation follows StoreOffer → StoreProduct → ProductVariant and VariantPackage → ProductVariant. This is a multi-row read validation before save, not a database-level cross-table constraint. Concurrent changes to the referenced StoreProduct or VariantPackage can therefore invalidate the assumption unless writer coordination or a database-enforced design is added and tested. No such concurrency proof is present in this pass.
- `stores/views.py::add_product` and `product_edit` operate on `stores.models.Product`, a legacy store-owned product table with its own `store`, `category`, name/price/stock fields. It is **not** `commerce.StoreProduct` and is **not** `catalog.Product`. Do not infer that these storefront views exercise the Commerce → Catalog FK edge or the Catalog Product identity service. They are a separate legacy product path.
- `stores/services.py` and `stores/review_services.py` lock Store/User/StoreMembership/StoreEditRequest records, not Commerce StoreProduct/StoreOffer/CommercialPackage rows in the inspected callsites.

Consequently, the current Commerce write surface evidenced here is Django admin plus model save/full_clean behavior and any future external caller; no production service endpoint or transaction contract has been established. The next concurrency investigation must explicitly test admin/model writes and any actual external callsites discovered later. This remains a bounded source observation, not a claim that all possible callers have been enumerated.
