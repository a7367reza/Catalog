# C8.1 Lock-Target Expansion Checkpoint — 2026-12-07

## Disposition

**Read-only source expansion completed for representative ORM dynamic families, cross-app media locks, Catalog/Measurement trigger SQL, and the Installer's signed-command lock routines. The global lock graph and caller-specific capability matrix remain OPEN. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.**

This checkpoint extends, but does not replace, the 73-callsite base-queryset inventory. It does not claim every dynamic path, every SQL lock, every inbound Commerce caller, or every commit-time wait has been closed. No grant architecture is approved.

## Provenance and method

- Repository: `a7367reza/Catalog`
- Branch: `f1/installer-v6-implementation`
- PR: #21 (OPEN / DRAFT / NOT MERGED)
- Source HEAD reviewed: `e833c9827b1806d42b10f6b45b98cb18ecfe1e87`
- Main base: `5a6ccd019de8115b7799a325c15b81fc1606a818`
- Read source directly from GitHub raw/API endpoints; no local Working Tree or database was accessed.
- No tests/workflows were run for this source-only audit.

## 1. Dynamic ORM model families now made concrete

### Attribute values

`catalog/services/attribute_values.py` defines the exact typed value families:

| Scope | Value model/table family | Owner revision model |
|---|---|---|
| PRODUCT | `ProductAttributeValue` / `catalog_productattributevalue` | `ProductRevision` |
| MODEL | `ProductModelAttributeValue` / `catalog_productmodelattributevalue` | `ProductModelRevision` |
| VARIANT | `ProductVariantAttributeValue` / `catalog_productvariantattributevalue` | `ProductVariantRevision` |

The owner lock chain also locks `CategoryRevision` and `ProductRevision`; MODEL and VARIANT then lock their respective owner revision. The value creation path uses `select_for_update().get_or_create()`; the choice-edit path uses `select_for_update(of=("self",))` with a joined `attribute_definition_revision__attribute_definition`. The latter explicitly restricts the row-lock target to the value row, not those joined definition rows.

### Publication

`catalog/services/publication.py` has a registry-backed revision family and owner-identity family. The locked revision family is selected dynamically from the publication endpoint specification; the owner identity is also dynamically selected from its owner field. The source includes Category, Product, ProductModel, ProductVariant and ProductRelationship publication/revision paths. These are not one physical table and must remain separate lock targets in any privilege proof.

### Authorization identity targets

`catalog/services/authorization.py` locks dynamic target identity classes for AttributeDefinition, AttributeChoice, Brand and ProductRelationship, in addition to explicit Category, VariantPackage, CatalogScope and CatalogRoleAssignment paths. The generic `target.__class__` branch must be bounded by the explicit supported-type guard; it must not be interpreted as permission to lock arbitrary Django models.

### Media owner and cross-app locks

`catalog/services/media.py` locks the owning Catalog revision dynamically, and separately locks:

- `MediaAsset` (from `media_assets.models`)
- `MediaDerivative` (from `media_assets.models`)
- `CatalogMediaUsage`

MediaAsset and MediaDerivative are outside the 49-table Catalog/Measurement inventory. They are direct cross-app lock targets and need their own principal, relation, and column-capability proof. The current 73-row CSV correctly flagged them but did not include them as Catalog/Measurement inventory tables.

## 2. Joined-row lock semantics

The source confirms that `select_for_update(of=("self",))` is deliberately used where a queryset has `select_related()` joins, including:

- Authorization's `CatalogRoleAssignment.select_related("scope")` candidate query.
- GTIN's current-assignment and change-request queries with joined identifier/revision/assignment paths.
- Attribute value choice editing with joined AttributeDefinitionRevision/AttributeDefinition.

For these calls, the explicit `of=("self",)` limits the row-lock target to the base model. It does **not** eliminate ordinary SELECT/FK read requirements on joined relations.

Default `select_for_update()` calls without `of=("self",)` remain a review obligation wherever their queryset gains joins through a helper, manager, or future refactor. The present checkpoint does not certify every generated SQL query or every runtime branch; query-level SQL capture is still required before a complete joined-row closure claim.

## 3. Trigger/raw-SQL lock targets found in current migrations

The following are source-observed row locks in migration-defined trigger functions. These functions are declared as ordinary PL/pgSQL trigger functions, not SECURITY DEFINER, unless otherwise stated; therefore the underlying trigger work executes under the invoking transaction's effective role. The exact effective-role behavior and required privileges must be tested with the intended non-owner caller.

| Source | Trigger/operation | Explicit lock targets |
|---|---|---|
| Catalog 0038 | Product Category assignment history guard | `catalog_product` FOR UPDATE |
| Catalog 0039 / 0041 | Category Transfer aggregate and decision guards | `catalog_category` rows ordered by id FOR UPDATE; `catalog_product` FOR UPDATE; `catalog_productcategorytransfer` FOR UPDATE; authority `catalog_catalogroleassignment` FOR SHARE OF a; `accounts_user` FOR SHARE OF u |
| Catalog 0042 | GTIN request approval guard | `catalog_variantpackagerevision`, `catalog_gtinidentifier`, and relevant `catalog_gtincurrentassignment` / prior assignment rows FOR UPDATE |
| Catalog 0048 | Typed AttributeValue integrity guard | `catalog_categoryrevision`, `catalog_productrevision`, and the applicable `catalog_productmodelrevision` or `catalog_productvariantrevision` FOR UPDATE |
| Catalog 0049 | AttributeValueChoice cardinality/integrity guards | `catalog_categoryrevision`, `catalog_productrevision`, applicable model/variant revision, and applicable typed AttributeValue row FOR UPDATE; joined owner/value pairs use explicit `FOR UPDATE OF v, r`, `OF v, mr, pr`, or `OF v, vr, pr`; one CategoryRevision path uses FOR SHARE |
| Catalog 0050 | Product Category assignment transfer guard | source/target `catalog_category` rows ordered by id FOR UPDATE; `catalog_product` FOR UPDATE; referenced `catalog_productcategorytransfer` FOR UPDATE |
| Measurement 0002 | MeasurementUnitRevision owner guard | `measurement_measurementunit` FOR UPDATE |
| Measurement 0002 | Revision sequence/publish pointer triggers | AFTER INSERT/UPDATE trigger functions update `measurement_measurementunit.last_revision_number` and `current_published_revision_id`; these are write/row-lock side effects, not SELECT FOR UPDATE statements |

Important distinction: the table above records explicit SQL row locks and trigger write side effects. It is not a complete trigger call graph. In particular, the trigger function's caller identity is the transaction that fires it; a function name or trigger attachment does not by itself prove that the caller has the required UPDATE/SELECT privileges.

### Installer verifier lock routines

`ops/catalog_security_installer/sql/020_objects.sql` contains a distinct fixed signed-command path:

- `catalog_security.transition_key_status` locks `catalog_security.public_keys` FOR UPDATE.
- `catalog_security.find_verification_key` is SECURITY DEFINER and locks `catalog_security.public_keys` FOR SHARE when the locking option is requested.
- `catalog_security.lock_and_select_authority` is SECURITY DEFINER and locks `catalog_category` FOR UPDATE, `accounts_user` FOR SHARE, and candidate `catalog_catalogroleassignment` rows FOR UPDATE OF a in its fixed lock order.
- `catalog_security.consume_signed_command` is the fixed Runtime entrypoint and delegates to its verifier helpers.

These are fixed SECURITY DEFINER operation locks, not proof that ordinary Django Runtime ORM calls can run under the same principal. Key-administration functions are also not equivalent to the ordinary Runtime domain service surface.

## 4. Caller-specific disposition (provisional, not a grant plan)

| Lock source | Provisional caller class | Current proof status |
|---|---|---|
| 73 ordinary Django service callsites | Django service transaction / intended Runtime principal not yet proven | OPEN; must test each workflow under exact non-owner role |
| Catalog 0038–0050 and Measurement 0002 trigger locks/writes | Invoking transaction role (trigger functions are not generally SECURITY DEFINER) | OPEN; enumerate each DML trigger entrypoint and prove invoker privileges |
| Installer signed-command verifier locks | Fixed NOLOGIN SECURITY DEFINER verifier owner, invoked through the signed command API | Narrow F1 Product-create E2E passed on tested source SHA only |
| Installer key administration locks | Fixed SECURITY DEFINER function owner and authorized key-administration caller | Separate operational authority; not ordinary Runtime |
| Schema/migration DDL and inventory/reconciliation | Owner/Migrator | No blanket runtime implication |

Do not merge these classes into one “Runtime” role or infer that the F1 verifier's narrow column UPDATE grants cover ordinary ORM or trigger-invoker operations.

## 5. Why lock-only UPDATE is still not approved

PostgreSQL row-locking requires UPDATE privilege on each relation whose rows are locked (in addition to required SELECT privileges). A column-level UPDATE grant may satisfy the row-lock privilege check, but it is not automatically harmless: the grantee may also issue UPDATE against that granted column. Before any such design is accepted, the project must prove at database level that the chosen column cannot be meaningfully changed by that principal, that triggers/constraints do not create an alternate write path, and that all unrelated columns remain unwritable. Positive lock tests and negative direct-DML tests are required under the exact principal.

No new role, grant, revoke, ACL, function owner, key, feature flag or deployment change was made.

## 6. Remaining gaps and next bounded work

1. Capture generated SQL for the default (non-`of=("self",)`) queryset paths under representative concrete model families; enumerate every relation actually locked.
2. Finish exact publication revision/owner and relationship endpoint model registry enumeration, and verify every allowed dynamic target against a closed type set.
3. Trace all Catalog trigger DML entrypoints and effective invoker identities, including AFTER-trigger writes and Measurement pointer updates.
4. Expand Commerce inbound deferred-FK edges to their actual writers and transaction boundaries; this pass did not certify Commerce ORM lock paths.
5. Map every relation lock to exact caller identity, required UPDATE/SELECT columns, sequence usage, and routine EXECUTE requirements.
6. Add positive and negative tests for the selected operation model only after the owner resolves F-01/DQ-10. Do not add broad grants as a substitute for that decision.
7. Locate and reconcile the canonical DQ-10 decision record; do not assume it is F-01.

## 7. Verification and boundaries

- GitHub source reads: completed for the cited service, migration and Installer SQL paths.
- Tests/workflows: **not run** (read-only source analysis; no code or SQL behavior changed).
- Local Working Tree: not inspected.
- Target database / Staging / Production: not accessed.
- Application code, migrations, Installer SQL, manifest, roles, grants, revokes, ACLs, keys and feature flags: unchanged.
- `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`.
- PR #21 remains OPEN / DRAFT / NOT MERGED.
- C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.
