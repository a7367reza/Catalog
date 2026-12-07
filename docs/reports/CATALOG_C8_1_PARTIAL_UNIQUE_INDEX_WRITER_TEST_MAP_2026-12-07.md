# C8.1 Partial Unique Index → Writer → Test Evidence Map — 2026-12-07

## Scope and method

This is a repository-source reconciliation of the 45 partial unique indexes in the post-0050 disposable inventory. It does not claim that every index has an independent concurrency proof. Each row records the model/index declaration, the source-level writer path identified (or the absence of a complete path), existing functional test references, and whether an exact predicate-specific concurrent wait/reject test was found.

- Base repository snapshot: `20f4b1b5ac28ef31241d3afe48f5962901b91aed`
- Current index inventory: [post-0050 exact-object inventory](CATALOG_C8_1_POST_0050_EXACT_OBJECT_INVENTORY_2026-12-07.md), §4
- Source map: [`CATALOG_C8_1_PARTIAL_UNIQUE_INDEX_WRITER_TEST_MAP_2026-12-07.csv`](data/CATALOG_C8_1_PARTIAL_UNIQUE_INDEX_WRITER_TEST_MAP_2026-12-07.csv)
- Rows: **45** (expected 45)
- Source review used GitHub main files only; no local clone/working tree was available or inspected.

## Evidence classification

- `DIRECT_CONCURRENCY`: test specifically exercises the same uniqueness predicate with concurrent transactions, observes a lock wait, and checks the losing insert.
- `DIRECT_CONCURRENCY_CATEGORY_TARGET` / `DIRECT_CONCURRENCY_CATEGORY_SCOPE`: direct concurrency evidence exists only for that particular target family/predicate; it is not transferable to other rows.
- `FUNCTIONAL_ONLY`: a relevant writer and functional/constraint tests exist, but no exact named-index concurrent wait/reject test was identified.
- `WRITER_GAP`: model/index exists, but a complete production writer/service path is absent or not established.
- `NO_DIRECT_CONCURRENCY`: no exact concurrent test was identified for that index.

The CSV intentionally uses `—` where there is no direct concurrency test. Test references are source evidence only: **no tests were executed in this documentation pass**.

## Findings

1. **45/45 index declarations and normalized predicates** are individually represented in the CSV.
2. Exact direct concurrent unique-index wait/reject evidence was found for:
   - `catalog_gtin_pending_identifier_uniq` — `catalog/test_gtin.py::test_concurrent_assignments_for_same_gtin_wait_on_pending_identifier_index`.
   - `catalog_user_role_scope_uniq` — `catalog/test_governance.py::test_concurrent_active_assignment_inserts_wait_then_unique_index_rejects_duplicate`.
   - `catalog_category_scope_uniq` — `catalog/test_governance.py::test_concurrent_category_scope_inserts_wait_then_unique_index_rejects_duplicate`.
   - `measurement_one_base_unit_per_dimension` — `measurement/tests.py::MeasurementBaseUnitConcurrencyTests::test_concurrent_base_unit_designation_waits_then_rejects_duplicate`.
   - `catalog_review_category_uniq` — `catalog/test_review_workflow.py::test_concurrent_review_requests_wait_then_unique_index_rejects_duplicate`; its fixture inserts a request with `category_revision_id`, so it proves only this predicate.
3. AttributeValueChoice (3) has a service writer and functional tests, but the existing max-choice concurrency test is not a named partial-unique-index proof.
4. CatalogMediaUsage (12) has `add_catalog_media_usage` and functional/lock-order tests. Existing media rights/attach concurrency tests cover asset/owner serialization, not all 12 media uniqueness predicates.
5. CatalogReviewRequest (12) has `submit_catalog_revision`; the existing unique-index concurrency fixture covers only the category-revision target. The other 11 predicates have no exact concurrent wait/reject test identified.
6. GTIN pending-prior and pending-target predicates have request workflows and functional tests, but no exact predicate-specific concurrent test was identified.
7. CatalogScope's category predicate has a direct test; other nine target/global predicates do not have an equivalent exact concurrent wait/reject test identified.
8. ProductCategoryAssignment initial/transfer and ProductCategoryTransfer open indexes need further writer/trigger/lifecycle tracing. In particular, the transfer-application service is not complete; direct model inserts in tests are not accepted as proof of a production writer path.
9. The Measurement base-unit predicate has direct concurrency evidence.

## Important boundaries

- A test that checks a unique constraint sequentially is not a concurrency proof.
- A lock-order test or a wait on a different table/index is not a proof for this predicate.
- A test that covers one target type does not prove the sibling partial indexes.
- The previous aggregate five-test PASS is not promoted to 45-index coverage.
- No new test, workflow, SQL, DB schedule, or migration was run. This pass is source inspection and documentation only.
- No production/staging DB, role, grant, trigger, verifier, key, or deployment was touched.

## Gate and next action

C8.1 remains **OPEN / BLOCKING — NO-GO**; C8.2 remains blocked; DQ-10 unresolved. This map is a first-pass, predicate-specific evidence register, not acceptance closure.

Next: close the writer/trigger trace for the two ProductCategoryAssignment indexes and ProductCategoryTransfer open index; inspect all remaining source paths (including admin, bulk/raw SQL, management commands and external callers); then decide whether missing predicate-specific concurrency tests are necessary based on actual reachable writer paths. Do not begin C8.2 or select DQ-10.

## 2026-12-07 source-trace refinement — Product Category writers

The follow-up source trace is recorded in [Product Category Assignment / Transfer writer trace](CATALOG_C8_1_PRODUCT_CATEGORY_ASSIGNMENT_TRANSFER_WRITER_TRACE_2026-12-07.md).

- `catalog_product_category_initial_uniq`: writer is the Product AFTER INSERT trigger `catalog_product_category_initial_assignment` / `catalog_product_category_initial_assignment_fn()`, normally reached through `catalog/services/revisions.py::create_product()`. It remains FUNCTIONAL_ONLY for concurrency; the current functional test proves exactly one INITIAL history row, not a concurrent conflict wait/reject.
- `catalog_product_cat_assignment_xfer_uniq`: the transfer-assignment guard is not an application writer. TRANSFER assignment creation is visible in tests, including a trigger lock-order TransactionTestCase; no production apply service was found. Keep WRITER_GAP.
- `catalog_product_category_transfer_open_uniq`: guarded transfer/decision triggers exist, but no application lifecycle service was found; direct model creation is present in tests only. Keep WRITER_GAP.

This refinement does not upgrade any index to direct concurrency coverage and does not close C8.1.
