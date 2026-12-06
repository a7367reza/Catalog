# C8.1 Commerce Writer and Sequence Source Audit — 2026-12-07

## Disposition

**BOUNDED SOURCE AUDIT COMPLETE; REPOSITORY-WIDE WRITER CLOSURE AND SEQUENCE CLASSIFICATION REMAIN OPEN. C8.1 remains OPEN / BLOCKING — NO-GO. C8.2 remains blocked.**

This read-only audit starts from official repository `a7367reza/Catalog`, branch `main`, HEAD `459ac52c3a4f2265bceadaded57cf1d47cae2e78`. It corrects an ambiguity in the previous FK transaction-path matrix and records the exact Commerce-side writer surface established by the source reviewed here. It does not claim a complete repository-wide callsite search or a complete 49-sequence inventory.

## 1. Confirmed Commerce inbound FK model paths

The post-0050 disposable schema inventory records two deferred inbound references:

1. `commerce_storeproduct.product_variant_id → catalog_productvariant.id`
2. `commerce_commercialpackage.variant_package_id → catalog_variantpackage.id`

Current `commerce/models.py` confirms both fields. `StoreProduct.product_variant` is a non-null PROTECT FK. `CommercialPackage.variant_package` is nullable/blank and PROTECT. The migration creates both fields as Django `BigAutoField`-based models and the Catalog references are part of the initial Commerce schema.

## 2. Writer-path findings and correction

### Confirmed application/admin entry points

- `commerce/admin.py` registers both `StoreProduct` and `CommercialPackage` with Django Admin. The default ModelAdmin add/change flows therefore constitute application write entry points for both FK columns; neither class has a custom ModelAdmin `save_model` override in the reviewed file.
- `CommercialPackage.save()` calls `full_clean()` and then `super().save()`. Its model validation checks that the selected VariantPackage belongs to the same ProductVariant as the StoreOffer's StoreProduct. This is a consistency validation path, not a lock-order or concurrency guarantee.
- The reviewed `commerce/` Python tree contains models, admin, tests, and migrations; no `commerce/services.py` or `commerce/services/` module exists in this snapshot.

### Explicit false-positive removed

`stores.views.add_product` (current source lines 354–375) saves `stores.forms.ProductForm`, whose Meta model is `stores.Product`. It does **not** create `commerce.StoreProduct` and must not be listed as a writer for `commerce_storeproduct.product_variant_id`.

The same stores view's product edit path also operates on `stores.Product`, not Commerce StoreProduct.

### Remaining limits

This audit did not establish every possible repository-wide writer (including indirect generic admin, scripts, fixtures, raw SQL, or future external integration paths) nor the exact transaction/lock prefix of Django Admin writes. No dedicated Commerce-vs-Catalog independent-connection COMMIT/ROLLBACK schedule was found in the reviewed evidence. The admin registration is a confirmed write surface, not proof of a deadlock or proof that the FK edge is safe.

## 3. Sequence classification status

The post-0050 disposable inventory records **49 Catalog + Measurement sequences**. The post-0049 inventory separately records 46 Catalog and 3 Measurement sequences, but the current repository documents available in this review do not include the raw post-0050 sequence-definition/ownership/consumer rows or an artifact download path.

Therefore this audit does **not** invent the 49 sequence names, table ownership, identity/serial behavior, consumers, or per-role USAGE/SELECT/UPDATE disposition. The following remains required for each exact sequence:

- schema-qualified sequence name and owning table/column;
- identity/serial/default expression and whether inserts call `nextval`;
- `OWNED BY` relationship and sequence owner;
- all application, trigger, migration, and raw-SQL consumers;
- Runtime, verifier, migrator, and owner privilege requirements;
- whether sequence advancement is transaction-independent in the relevant failure/rollback path (sequence values are not rolled back like ordinary row changes).

The older 78-table/74-sequence count in the Runtime matrix remains stale/unreconciled and is not reused.

## 4. Reproducibility — reviewed source blobs

| Path | Blob SHA |
|---|---|
| `commerce/models.py` | `de3688f7a065fd91866bce0b92b5b8d09998e8bf` |
| `commerce/admin.py` | `56f17c13bf1eff06156fd6798ad7c6c6f851142a` |
| `commerce/migrations/0001_initial.py` | `64e73a2e0d34a384708918674ed34603de20cbb7` |
| `commerce/tests.py` | `a9c0ca2999ed21f290fe73789c17fd00b29ab48d` |
| `stores/views.py` | `75834b215db237b2c78778589400ce0208fb4dea` |
| `stores/forms.py` | `e590a962a1d5d65fbdb5c434766b4b2e9964d155` |

The repository tree was also checked for the Commerce Python module layout. The file hashes above are source provenance, not test artifacts.

## 5. Next bounded actions

1. Obtain the raw post-0050 inventory artifact or rerun only the authorized disposable inventory extraction when that artifact is available; enumerate all 49 sequences exactly.
2. Complete a repository-wide writer scan for the two Commerce FK columns, distinguishing Admin writes, model saves, bulk operations, raw SQL, fixtures, management commands, and external callers.
3. For the two confirmed Admin paths, determine whether a meaningful cross-domain COMMIT/ROLLBACK schedule is required after inspecting actual Admin transaction behavior and the referenced Catalog lock prefixes.
4. Continue the per-FK 171-constraint name/column map and the 45 partial-index predicate-to-test/run map; do not claim these complete from this bounded audit.

## 6. Explicit boundaries and checkpoint

- No tests or workflows were run.
- No database, SQL session, or local Working Tree was accessed.
- No code, migration, grant, role, trigger, verifier, key, or deployment was changed.
- No architecture option was selected; DQ-10 remains unresolved.
- C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.
