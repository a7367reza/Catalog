# C8.1 ORM Row-Lock Callsite Inventory — 2026-12-07

## Disposition

**Static callsite inventory completed; complete lock-target / privilege reconciliation remains OPEN. C8.1 remains OPEN / BLOCKING — NO-GO.** A source scan of the current active branch found 73 explicit Django `select_for_update()` callsites across 12 service modules. The exact source path, line, enclosing function, queryset expression, inferred model/family, and Django lock mode are persisted in the CSV. This maps base queryset expressions only; it is not yet the complete lock graph and does not authorize any UPDATE grant.

## Provenance

- Repository: `a7367reza/Catalog`
- Branch: `f1/installer-v6-implementation`
- Source branch HEAD before this scan: `ab7950246249eb65b2fe5972cf138020c511cab0`
- Source blobs were read directly from GitHub; no local Working Tree or database was accessed.
- CSV: [CATALOG_C8_1_ORM_SELECT_FOR_UPDATE_CALLSITE_MAP_2026-12-07.csv](CATALOG_C8_1_ORM_SELECT_FOR_UPDATE_CALLSITE_MAP_2026-12-07.csv)
- The CSV contains 73 callsite rows plus a header.

## 1. Callsite counts

| Module | Call sites |
|---|---:|
| `catalog/services/authorization.py` | 12 |
| `catalog/services/category_transfer.py` | 1 |
| `catalog/services/gtin.py` | 6 |
| `catalog/services/revisions.py` | 16 |
| `catalog/services/publication.py` | 9 |
| `catalog/services/review.py` | 5 |
| `catalog/services/media.py` | 5 |
| `catalog/services/lifecycle.py` | 3 |
| `measurement/services.py` | 5 |
| `catalog/services/attribute_values.py` | 5 |
| `catalog/services/relationships.py` | 2 |
| `catalog/services/variant_packages.py` | 4 |
| **Total** | **73** |

The scan covers Authorization, Category Transfer helpers, GTIN, Revision creation, Publication, Review, Media Usage, Identity Lifecycle, Measurement, Attribute Values, Relationships, and Variant Packages.

## 2. What the inventory establishes

1. Ordinary application locking is not confined to Governance or a single write family. It is used in product/category/revision creation, scope/role authorization, publication/review, GTIN, media, relationships, package revisions, attribute values, and Measurement operations.
2. Every base relation locked by these ORM statements requires UPDATE privilege on that relation for PostgreSQL row-lock execution, in addition to SELECT. A strictly SELECT-only Runtime cannot execute these calls.
3. The current F1 Product-create verifier proves a narrow alternate pattern: Runtime calls a fixed signed command; a NOLOGIN SECURITY DEFINER verifier holds narrowly scoped column UPDATE privileges on its own Category/Actor/RoleAssignment lock targets. Those grants do not flow to ordinary Runtime ORM sessions.
4. The CSV distinguishes explicit model references from dynamic families (e.g. revision model, owner model, target identity, typed AttributeValue model). Dynamic families must be expanded to each concrete model before a final per-table/per-column grant or verifier contract can be approved.
5. MediaAsset and MediaDerivative are cross-app lock targets in the Catalog media services. They are outside the 49-table Catalog/Measurement inventory and require an explicit cross-app privilege/lock contract; do not silently omit them.

## 3. Important limits — why this is not yet the global lock graph

- **Joined rows:** Django's default `select_for_update()` may lock rows selected through `select_related()` joins as well as the base model. Only calls explicitly using `of=("self",)` restrict the row-lock target to the base relation. The CSV records the visible queryset expression and lock mode; joined lock targets still require query-plan/source expansion.
- **Dynamic model classes:** `revision_model`, `revision_class`, `owner_model`, and `model` are selected from runtime arguments or operation context. The CSV labels these as model families rather than pretending one physical table is sufficient.
- **Alias querysets:** a small number of lock calls apply to prebuilt querysets (e.g. authority Assignment candidates, Product/ProductModel/ProductVariant querysets); their construction and joins must be traced with the enclosing function.
- **Trigger SQL:** this scan covers Django ORM `select_for_update()` only. It does not include SQL `FOR UPDATE` / `FOR SHARE` inside migration-defined trigger functions, Installer verifier routines, raw SQL, or other apps.
- **Other locking primitives:** advisory locks, unique-index waits, deferred FK/key-share work and trigger-internal locks are separate edges and are not counted in the 73 ORM callsites.
- **Callsite count is not unique table count:** repeated callsites may lock the same relation, and a single callsite may lock multiple relations.

## 4. Required next reconciliation

1. Expand each dynamic family into the exact concrete models reachable from its caller and operation.
2. For every callsite without `of=("self",)`, inspect the complete queryset and joins; enumerate every relation PostgreSQL may lock.
3. Add trigger/SQL lock targets from Catalog migrations 0038–0050 and Measurement 0002/0003, plus the Installer verifier's fixed lock routine.
4. Attach the exact table and column capability requirement to each row-lock relation. Distinguish:
   - Runtime direct ORM lock;
   - fixed NOLOGIN verifier lock;
   - trigger-invoker lock;
   - SECURITY DEFINER trigger-owner lock;
   - owner/migrator-only lock.
5. For each candidate lock-only UPDATE privilege, prove that direct modification of the granted column is blocked or impossible and that all other columns remain unwritable. No such general proof currently exists.
6. Build positive Runtime workflow tests for every intended operation and negative direct-DML tests; do not infer success from the existing signed Product-create E2E.

## 5. Boundaries

- This is a read-only static source scan; no tests or workflows were run.
- No code, migrations, Installer SQL/manifest, roles, grants, revokes, ACLs, keys, flags, databases or deployment were changed.
- The CSV is evidence of source callsites, not a final grant script or accepted lock graph.
- C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked. DQ-10-B is owner-approved; remaining work is operation-to-implementation reconciliation under that decision. F-01 is a distinct identifier.
- `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`.

**Next:** expand the 73 base callsites to joined/dynamic/trigger relation lock targets and map each to a specific caller identity before choosing the Runtime execution architecture.
