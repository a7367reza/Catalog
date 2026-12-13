# C8.1 AUTH / Scope Lock-Graph Reconciliation and SQL Capture

**Date:** 2026-12-07  
**Reviewed branch:** `f1/installer-v6-implementation`  
**Baseline before this report:** `10411da5245e44d00cfc8017e13510bfe51a244e`  
**Disposition:** source and test-coverage reconciliation; no C8.1 acceptance or privilege approval.

## 1. Why this follow-up was necessary

The prior typed-operation report described Grant's selected-authority-then-target lock sequence as potentially conflicting with Revoke's sorted candidate-plus-target sequence. That wording overstated the evidence: a difference in row-lock acquisition strategy is not itself a demonstrated deadlock. This report re-evaluates the actual Scope and Assignment prefixes and inventories the PostgreSQL concurrency tests already present in the branch.

## 2. Current source lock paths

### 2.1 Scope create / get-or-create

`get_or_create_catalog_scope` performs:

1. Validate fixed Scope kind and target model allowlist.
2. Lock and re-read target identity. Category targets lock Category; Product-family targets use the lifecycle identity lock path with Category and Product-family parent validation; other supported identity targets lock their own row.
3. Lock the existing Scope row if it exists.
4. Resolve and lock the applicable authority Assignment; for a missing Scope, authorize against the typed candidate Scope before insert.
5. Create under `catalog_scope_write()` and record the Scope-created event only on actual creation.

A missing Scope row is not the only serialization boundary: concurrent creators of the same target first contend on the same target identity row. The database unique constraint remains a final duplicate guard. The branch already has explicit tests for same-Category concurrent creation and the unique-index wait/rejection.

### 2.2 Role Grant

`grant_catalog_role` performs:

1. Validate the closed role enum, persisted Scope, active grantee, and no self-grant.
2. Lock the target Scope row.
3. Resolve and lock the narrowest currently eligible authority Assignment via the ranked authority queryset (`FOR UPDATE OF self`, ordered by authority rank and Assignment PK).
4. Compare the requested role's permission bundle with the grantor's authority bundle.
5. Lock an existing active target Assignment, if any; otherwise insert through `catalog_assignment_write()`.
6. Record the grant Audit + Outbox event in the same transaction.

The target Assignment belongs to the grantee, while the selected authority Assignment belongs to the grantor. The grantee's `is_active` flag is read before the Scope/Assignment locks and is not explicitly row-locked in this service.

### 2.3 Role Revoke

`revoke_catalog_role` performs:

1. Discover the target Assignment's Scope ID.
2. Lock that Scope.
3. Discover all authority candidate Assignment IDs and union them with the target ID.
4. Lock the union in one `SELECT FOR UPDATE OF self ORDER BY pk` query.
5. Re-resolve authority from the locked rows (bounded stabilization retry).
6. Enforce the last-global-admin rule and revoke through `catalog_assignment_write()`.
7. Record the revoke Audit + Outbox event in the same transaction.

### 2.4 Permission barrier

`require_catalog_permissions` gathers the candidate Assignments for all requested checks and locks them in one ascending-PK query. Its queryset uses `select_related("scope")` but explicitly applies `select_for_update(of=("self",))`, so the joined Scope rows are not row-lock targets. Permission resolution then selects the narrowest matching authority.

## 3. Deadlock analysis — corrected conclusion

- Grant and Revoke both lock their target Scope before locking Assignment rows. Operations against the same Scope therefore serialize at the Scope row before their different Assignment acquisition strategies can overlap.
- For a cross-scope case, a Grant may hold a child/target Scope while waiting on an authority Assignment in a broader Scope. Revoking that authority locks the authority's own Scope and its relevant Assignment set; it does not subsequently need the Grant's child Scope. This is a wait, but the inspected paths do not establish a cycle.
- The Grant target Assignment is owned by the grantee, not by the grantor. The selected grantor authority Assignment and grantee target Assignment are not the same user's permission candidate set. Thus the observed Grant sequence (selected grantor authority, then grantee target) versus Revoke sequence (sorted revoker candidates plus target) is not, by itself, proof of a deadlock.
- The branch has an explicit Revoke regression for the historical lower-PK target / higher-PK authority cycle, and explicit multi-permission lock-order tests.
- A dedicated cross-scope Grant-versus-authority-Revoke schedule is still required to prove that a Grant waiting on an authority row is denied after the authority is revoked, and succeeds only if its authority lock linearizes first. This is a correctness/revalidation test, not a claim that a deadlock has already been found.

## 4. Existing PostgreSQL concurrency coverage found in source

The following tests exist in `catalog/test_governance.py`:

| Test class / test | Coverage |
|---|---|
| `CatalogBatchPermissionAssignmentLockOrderTests.test_reversed_object_orders_lock_all_assignments_without_deadlock` | Two simultaneous permission checks with reversed object order; all candidate Assignment rows locked in deterministic PK order |
| `CatalogBatchPermissionAssignmentLockOrderTests.test_inactive_assignment_is_locked_and_re_resolved_after_concurrent_revocation` | Permission query waits on concurrent revoke and re-evaluates the inactive row / global fallback |
| `CatalogScopeAssignmentLockOrderTests.test_existing_scope_lookup_locks_scope_before_actor_assignment` | Existing Scope lookup waits on the Scope row before authorization Assignment work |
| `CatalogScopeAssignmentLockOrderTests.test_revoking_scope_management_authority_blocks_waiting_existing_scope_lookup` | Authority revoke wins Scope lock; waiting Scope lookup is denied and emits no creation event |
| `CatalogScopeAssignmentLockOrderTests.test_scope_creation_waits_for_category_identity_before_authority` | Category identity is locked before authority/Scope work |
| `CatalogScopeAssignmentLockOrderTests.test_scope_creation_loser_is_denied_after_authority_revocation` | Concurrent creator waits on target Category; global authority revoked before it resumes; loser is denied |
| `CatalogScopeAssignmentLockOrderTests.test_concurrent_same_category_scope_creation_is_idempotent` | Concurrent same-target creators converge on one Scope; one created, one reused |
| `CatalogScopeAssignmentLockOrderTests.test_concurrent_category_scope_inserts_wait_then_unique_index_rejects_duplicate` | Direct duplicate insert waits on the partial unique index and is rejected |
| `CatalogScopeAssignmentLockOrderTests.test_concurrent_active_assignment_inserts_wait_then_unique_index_rejects_duplicate` | Active assignment uniqueness race |
| `CatalogAttributeScopeLockOrderTests.test_category_attribute_and_entity_scope_creation_serialize_on_definition_identity` | CategoryAttribute and entity-Scope operations serialize on shared AttributeDefinition identity |
| `RevokeCatalogRoleLockOrderTests.test_self_revoke_of_lower_pk_assignment_does_not_deadlock` | Historical target-low / authority-high deadlock schedule |
| `RevokeCatalogRoleLockOrderTests.test_revoking_another_users_assignment_does_not_deadlock` | Same lock-order schedule when revoking another user's Assignment |

These tests are present in source. They must not be described as newly executed in this stage. The current F1 workflow's explicit Django command runs only `RevokeCatalogRoleLockOrderTests` plus the signed Product-create suites; the other listed classes are not currently selected by that command.

## 5. New generated-SQL capture tests added

Added `CatalogAuthorizationGeneratedSqlTests` to `catalog/test_governance.py`. It executes the actual PostgreSQL querysets under `CaptureQueriesContext` and asserts:

- `_catalog_scope_authority(..., lock=True)` emits a joined Assignment/Scope query with `FOR UPDATE OF catalog_catalogroleassignment`, not a Scope row lock.
- `require_catalog_permissions` emits a joined Assignment/Scope query with the same explicit Assignment-only lock target.

This is an executable assertion of generated SQL, rather than a source-level inference. It has **not yet been executed** in this stage and is not currently included in the F1 workflow's explicit Django test command. CI wiring and execution are a required next step. It does not capture every default `select_for_update()` queryset across Catalog/Measurement; those remain a separate global inventory task.

## 6. Remaining operation-contract gaps

1. Add a two-connection Grant-vs-cross-scope-authority-Revoke test, covering both serialization orders and proving post-wait authority revalidation.
2. Decide and test the grantee and Actor active-state linearization policy. In particular, Grant currently checks grantee `is_active` before acquiring the Scope and authority locks; it does not lock the User row.
3. Keep the Scope-before-Assignment prefix consistent across Scope create, Grant, Revoke and any future fixed verifier operations.
4. Retain ascending-PK locking for multi-row Assignment sets; do not turn the Grant/Revoke difference into a blanket requirement to lock unrelated Assignment rows.
5. Wire the existing Scope/Batch/Attribute lock-order classes and the new generated-SQL capture class into PostgreSQL CI, then run them on the exact PR head.
6. Extend generated-SQL capture to any remaining default joined `select_for_update()` querysets identified in the full ORM inventory.
7. Reconcile the Django write path with DQ-10-B's verifier-owned mutation boundary; current model guards/context managers and PostgreSQL trigger behavior do not by themselves establish Runtime EXECUTE-only acceptance.

## 7. Status and boundaries

- DQ-10-B remains APPROVED and authoritative.
- C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.
- No application behavior, migration, Installer SQL, manifest, role, grant, revoke, ACL, key, feature flag, target database or deployment changed.
- The only non-documentation change in this stage is test-only: two generated-SQL capture tests in `catalog/test_governance.py`.
- No tests were executed and no generated SQL was captured by a live run in this stage. The new tests define the executable capture but remain pending CI execution.
- `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0` remains unchanged.
