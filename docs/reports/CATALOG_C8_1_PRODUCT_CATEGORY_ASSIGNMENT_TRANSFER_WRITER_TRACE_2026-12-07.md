# C8.1 Product Category Assignment / Transfer Writer Trace — 2026-12-07

## Scope and evidence boundary

Read-only source reconciliation against `main` base commit `c3102673f25843a7588b0551c50240c0d6da5ae7`, using GitHub API file/tree reads. This pass traces the Product initial Category assignment trigger and the currently visible ProductCategoryTransfer / transfer-assignment paths. It does not claim a complete proof of external callers or deployed database behavior.

Reviewed source:
- `catalog/migrations/0036_product_identity_category_authority.py`
- `catalog/migrations/0038_product_category_assignment_history.py`
- `catalog/migrations/0039_product_category_transfer_aggregate.py`
- `catalog/migrations/0041_serialize_category_transfer_approval_authority.py`
- `catalog/migrations/0050_product_category_assignment_lock_order.py`
- `catalog/models/identity.py`
- `catalog/models/category_assignment.py`
- `catalog/models/category_transfer.py`
- `catalog/services/revisions.py`
- `catalog/services/category_transfer.py`
- `catalog/services/signed_product_create.py`
- `catalog/admin.py`
- `catalog/test_category_transfer.py`
- Catalog management-command directory inventory

## 1. Product initial Category assignment

### Database path

Migration 0038 installs:
- `AFTER INSERT ON catalog_product` trigger `catalog_product_category_initial_assignment`
- trigger function `catalog_product_category_initial_assignment_fn()`
- the function inserts one `INITIAL` row into `catalog_productcategoryassignment`, copying Product ID, Category ID and creator ID, and generating the event UUID/time.

The same migration installs `catalog_product_category_assignment_insert_guard` / `catalog_product_category_assignment_insert_guard_fn()` as a BEFORE INSERT guard on the assignment table. The guard accepts INITIAL only when trigger depth proves it was reached from the Product insert trigger, and checks Category/creator consistency. It rejects a direct top-level INITIAL insert.

The trigger functions are declared with ordinary `LANGUAGE plpgsql` and no `SECURITY DEFINER` clause. PostgreSQL's default is SECURITY INVOKER; the current disposable inventory independently reports all 93 Catalog/Measurement routines as SECURITY INVOKER. The Product INSERT therefore causes a dependent write to the assignment table in the invoking security context; this is a concrete Runtime privilege/transaction-path edge, not merely an ORM relationship.

Migration 0039 extends the assignment guard with TRANSFER checks. Migration 0050 replaces it with the current lock sequence: discover immutable transfer endpoints without locking, lock Category endpoints in ascending PK order, lock Product, then lock ProductCategoryTransfer. It verifies the approved transfer identity and source Category before allowing a TRANSFER assignment insert.

### Application writer

`catalog/services/revisions.py::create_product()` is the identified ordinary service writer. It is transaction-atomic, locks the Category row, checks `catalog.edit_draft`, and calls `Product.objects.create(category=..., created_by=...)`. The database trigger creates the INITIAL assignment; the service does not insert it itself.

When `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED` is true, the same service delegates to `catalog.services.signed_product_create::create_product_signed`, which calls `catalog_security.consume_signed_command`. This is a separate verifier-backed Product-create path. This source pass did not re-open the verifier SQL body, so it does not make an independent claim about its internal write sequence beyond the adapter's call contract.

`Product.save()` prevents category changes after creation. `catalog/admin.py` registers only SaleUnit; no Product Admin writer was found in that file. The Catalog management-command directory contains bootstrap and category-inventory commands, not a Product-create command. The Catalog app has no separate Product view/service adapter beyond the identified service and signed adapter in the reviewed app paths.

### Tests and coverage

- `catalog/test_category_transfer.py::CategoryTransferValidationTests::test_product_creation_records_exactly_one_initial_category_assignment` creates Product through `create_product()` and checks exactly one INITIAL row and its values.
- `test_initial_category_assignment_history_is_append_only` creates Product directly and checks append-only model behavior.
- These are functional tests. No predicate-specific concurrent Product-create test was identified for `catalog_product_category_initial_uniq`; the existing exact five-index concurrency evidence does not include this index.
- Test references were inspected, not executed in this documentation pass.

## 2. ProductCategoryTransfer submission and decision paths

### Database-enforced paths

Migration 0039 creates:
- `catalog_product_category_transfer_guard` BEFORE INSERT/UPDATE/DELETE on `catalog_productcategorytransfer`, using `catalog_product_category_transfer_guard_fn()`. INSERT checks Category endpoints, Product source Category, target leaf publication, submitter activity and authorization. UPDATE permits only constrained state transitions and immutable request evidence.
- `catalog_product_category_transfer_decision_guard` BEFORE INSERT/UPDATE/DELETE on the decision table, using `catalog_product_category_transfer_decision_guard_fn()`. It validates transfer state, Product source, reviewer independence, side-specific Category Admin authority and immutable decisions.
- `catalog_product_category_transfer_decision_apply` AFTER INSERT on the decision table, using `catalog_product_category_transfer_decision_apply_fn()`. A rejection updates the aggregate to REJECTED; two valid distinct approvals update it to APPROVED.

Migration 0041 replaces the aggregate guard and decision-apply function to serialize submission/approval authorization against role revocation and account deactivation. The AFTER INSERT decision function still performs only the REJECTED/APPROVED aggregate status update; it does not insert ProductCategoryAssignment, update Product.category, or mark the transfer COMMITTED.

These trigger functions also use ordinary `LANGUAGE plpgsql` declarations without `SECURITY DEFINER`; the inventory classifies Catalog/Measurement routines as SECURITY INVOKER. The aggregate/decision guards explicitly require `current_user` to equal the table owner, so the model-level `.objects.create()` calls in tests must not be interpreted as proof that the non-owner Runtime principal can submit or decide transfers.

### Application writer gap

The only file under `catalog/services/category_transfer.py` contains:
- `lock_category_transfer_endpoints()`
- `validate_published_leaf_category()`

It contains no submit, decide, reject, stale, or apply lifecycle service. The model classes are append-only / immutable through their `save()` and `delete()` overrides. No ProductCategoryTransfer Admin registration, Catalog view, management command, or other application lifecycle entry point was identified in the reviewed Catalog app paths.

`catalog/test_category_transfer.py` constructs ProductCategoryTransfer and ProductCategoryTransferDecision directly with model `.objects.create()` calls to exercise database guards and two-sided approval rules. These are database-level test fixtures, not a production service path. The current model and migration therefore provide a guarded request/decision data model, but the repository source reviewed here does not expose a complete application submission/decision lifecycle.

## 3. Transfer application / ProductCategoryAssignment TRANSFER path

The `TRANSFER` branch of `catalog_product_category_assignment_insert_guard_fn()`:
1. requires the invoking database user to be the assignment table owner (privileged verifier boundary);
2. discovers the transfer's Product and immutable Category endpoints;
3. locks both Category identities in ascending PK order;
4. locks Product;
5. locks ProductCategoryTransfer only after Product;
6. verifies the transfer is APPROVED, the endpoints match the assignment, and Product still has the source Category.

It is a BEFORE INSERT validation/serialization guard. It does not itself insert the assignment, change `catalog_product.category_id`, or transition the transfer to COMMITTED.

The model-level `Product.save()` rejects changing `category_id`; migration 0036 also installs a database trigger rejecting Product Category updates. The assignment model is append-only. In the reviewed source there is no application function or database trigger that completes the atomic apply operation by updating Product category, inserting the TRANSFER assignment, and setting the transfer COMMITTED as one governed operation.

The test `CategoryTransferAssignmentTriggerLockOrderTests::test_transfer_assignment_trigger_waits_for_product_before_locking_transfer` inserts a TRANSFER assignment directly inside a TransactionTestCase to exercise the trigger's lock ordering. It is valuable trigger-lock evidence, but it is not evidence of a production transfer-application writer. Other direct model inserts in `test_category_transfer.py` are similarly fixtures.

## 4. Partial-index disposition

| Index | Writer disposition | Concurrency evidence |
|---|---|---|
| `catalog_product_category_initial_uniq` | Trigger-generated INITIAL assignment from Product INSERT; ordinary service path is `create_product()`, with signed adapter as separate path | Functional only; no exact concurrent predicate test identified |
| `catalog_product_cat_assignment_xfer_uniq` | No application transfer-apply writer; transfer assignment insertion is visible in tests and guarded for privileged verifier context | Trigger lock-order test exists, but not a production-writer or index-specific concurrent duplicate test |
| `catalog_product_category_transfer_open_uniq` | No application submit/decide lifecycle service; direct model creation is visible in tests and DB guard requires owner context | No exact concurrent predicate-specific wait/reject test identified |

The three CSV rows are updated to record these distinctions. The five existing direct-concurrency index proofs remain unchanged.

## 5. Findings and unresolved questions

1. Product creation has a concrete trigger-dependent write into ProductCategoryAssignment. Its invoker security context must be represented in the per-object Runtime capability matrix alongside the Product INSERT and assignment INSERT requirements.
2. The signed Product-create adapter is a distinct path. Its verifier SQL implementation and whether it has any special trigger/privilege handling were not independently re-audited here.
3. Transfer request and decision database guards exist, but no ordinary non-owner application service path is exposed in the reviewed Catalog source.
4. Two-sided approval only transitions the transfer aggregate to APPROVED/REJECTED. It does not apply the Category change.
5. The TRANSFER assignment trigger validates and orders locks but is not an application writer and does not complete the Product/aggregate state transition.
6. No atomic transfer-application implementation was found in the reviewed Catalog service/model/migration/admin/management-command paths. This remains a writer/lifecycle gap, not authorization to implement it while C8.1 is blocking.
7. A complete repository-wide external-caller proof is not claimed. Raw SQL or external integrations outside the reviewed repository paths remain unverified.

## 6. Test / execution statement

- Source references reviewed: migration 0036, 0038, 0039, 0041, 0050; Product/assignment/transfer models; revision and transfer services; signed Product-create adapter; Catalog Admin and management-command inventory; category-transfer tests.
- Tests run: **none**.
- Workflows run: **none**.
- Database access: **none**.
- Local Working Tree: **not inspected** (GitHub API-only source review).
- No application code, SQL, migration, trigger, database role/grant, verifier, key, or deployment was changed.

## Gate and next action

C8.1 remains **OPEN / BLOCKING — NO-GO**. C8.2 remains blocked. DQ-10 remains unresolved.

Next: incorporate the Product-trigger dependent write into the C8.1 per-object Runtime capability / trigger wait matrix; separately obtain and review the verifier SQL contract for signed Product creation. Keep transfer lifecycle/application implementation out of scope until C8.1 is formally accepted and a separately authorized design/implementation task is issued.

## Follow-up correction — signed Product-create / Installer-managed trigger boundary

The separate signed-path review is now recorded in [C8.1 Signed Product Create verifier / trigger trace](CATALOG_C8_1_SIGNED_PRODUCT_CREATE_VERIFIER_TRIGGER_TRACE_2026-12-07.md).

Clarification: migration 0038 defines the initial-history trigger as SECURITY INVOKER, but the F1 Installer's installed state manages that function as SECURITY DEFINER owned by the dedicated NOLOGIN `pinmarket_initial_history_writer` role, with fixed `pg_catalog, public, pg_temp` search_path and owner-only EXECUTE ACL. It is not owned by `pinmarket_verifier`. The verifier owns `catalog_security.consume_signed_command`; that function inserts Product, causing the dedicated history-writer trigger to insert INITIAL history. The trigger's body hash and exact security attributes are pinned in the Installer manifest. This is the intended installed path; the raw migration definition must not be conflated with post-Installer state.

The Django adapter takes no locks. The verifier SQL performs the advisory/key/Category → Actor → RoleAssignment lock protocol. The Runtime Write Matrix §8.1 has been corrected accordingly. No tests were run in this source-only follow-up.
