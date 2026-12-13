# C8.1 Audit / Outbox Typed Coordinator Contract Reconciliation — 2026-12-07

## Disposition

**Source/design checkpoint only. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.** This report decomposes the existing Audit/Outbox contract against approved DQ-10-B. It does not authorize SQL routines, grants, worker roles, migrations, production ACL changes, or deployment.

## 1. Evidence reviewed

Repository: `a7367reza/Catalog`  
Branch: `f1/installer-v6-implementation`  
Reviewed branch HEAD: `3dc5d72556a5327de48b2dd7bd8cca3859f0d16f`  
Main base: `5a6ccd019de8115b7799a325c15b81fc1606a818`

Source files:
- `catalog/services/audit.py`
- `catalog/services/event_registry.py`
- `catalog/migrations/0021_catalog_audit_outbox.py`
- `catalog/test_audit_outbox.py`
- `catalog/services/authorization.py`
- `catalog/services/revisions.py`
- `catalog/services/publication.py`

Architecture authority: `docs/decisions/CATALOG_COMMERCE_DECISION_REGISTER.md`, DQ-10-B. The existing typed operation contract and 12-family coordinator coverage matrix remain the upstream references.

No local Working Tree, target database, staging or production environment was accessed.

## 2. Current implementation facts

### 2.1 Event contract and semantic validation

- `event_registry.py` defines a closed `EVENT_SPECS` mapping keyed by the exact `(action, event_type)` pair. Each spec constrains aggregate types, revision types and typed payload fields.
- `validate_event_contract` rejects unknown action/event pairs, disallowed aggregate/revision types and payload shape/type mismatches.
- `record_catalog_event` requires a persisted entity and an authenticated, active Actor; validates revision ownership; validates the event registry entry; and invokes semantic checks that bind event claims to persisted governance, review, publication, lifecycle, media and transfer rows.
- The helper is decorated with `transaction.atomic`. It creates or reuses the Audit and Outbox rows using the same UUID `event_id`; a reused identifier with different immutable content is rejected.
- The helper's docstring explicitly requires callers to invoke it only from an already-authorized domain service inside its transaction. It is not itself an authorization or Runtime trust boundary.

### 2.2 Persistence invariants

Migration `0021_catalog_audit_outbox.py` establishes:
- Audit events are append-only, except the narrowly permitted Actor FK nullification on user deletion.
- Outbox event identity and payload are immutable; rows cannot be deleted; attempt count cannot decrease; terminal `DELIVERED` and `DEAD` rows cannot be changed.
- Outbox status is constrained to `PENDING`, `PROCESSING`, `DELIVERED`, or `DEAD`, with delivery timestamp consistency.
- Audit and Outbox share a unique event UUID; the Outbox payload references the Audit row.

These are persistence guards, not a complete verifier-owned privilege boundary. The trigger functions in this migration are ordinary trigger functions; this source review does not establish an Installer-managed NOLOGIN owner, exact function ACL, safe fixed search_path, or Runtime denial/positive-operation proof for these paths.

### 2.3 Existing caller coverage and gaps

The reviewed typed-operation contract records explicit `record_catalog_event` calls for:
- Scope creation and governance Role grant/revoke;
- Publication Group create/publish (including the relevant publication event calls);
- Review and lifecycle/media/transfer event semantics where those services currently call the helper.

The contract review identified non-uniform or missing explicit Audit/Outbox calls in Revision creation operations. Do not infer event coverage merely because the registry supports an event type or because the helper exists. Each mutation needs an explicit event requirement, exact action/type/payload and rollback proof.

The repository tree contains no dedicated Outbox dispatcher/worker module or management command at this checkpoint. The delivery state fields and trigger permit a state machine, but there is no evidenced claim/lease/retry/ack worker protocol or worker-principal privilege contract. Do not invent one or grant a worker table-wide UPDATE.

## 3. DQ-10-B typed operation boundaries

The following are descriptive contract IDs, **not PostgreSQL function names**.

### EVT-APPEND — domain operation's atomic Audit/Outbox append

This is an internal, verifier-owned part of each fixed domain mutation, not a generic Runtime-callable event API.

Required typed inputs are inherited from the owning domain operation: authenticated Actor binding, fixed action/event type, fixed aggregate identity, optional exact revision identity, bounded typed payload, before/after state where defined, reason, correlation UUID and idempotency/event UUID.

Required behavior:
1. Derive Actor from the authenticated/signed command context; do not accept a caller-selected Actor ID as authority.
2. Execute after the domain operation has acquired its prescribed locks and revalidated Actor, Scope/authority, target ownership, revision pins and state.
3. Bind action, event type, aggregate/revision kinds and payload to a closed per-operation contract; no caller-selected table, model, event schema, SQL or dynamic routine.
4. Validate semantic claims against the locked transaction state. Reuse the same domain transaction and event UUID.
5. Append immutable Audit and Outbox rows atomically with the domain mutation. Any validation, uniqueness, trigger or later domain failure must roll back all three.
6. Preserve idempotency: exact same event UUID and identical immutable content may return the existing pair; conflicting reuse must fail closed.
7. Keep event append and domain mutation inside the same outer transaction; no independent commit or asynchronous append.

### EVT-DELIVERY — Outbox delivery state transition

No current worker implementation was found. Before designing a delivery coordinator, the owner must decide the delivery execution model and failure/lease semantics. At minimum the future contract must specify:
- Claim eligibility and deterministic ordering for due `PENDING` rows and expired/recoverable `PROCESSING` rows;
- Concurrent claim exclusion / lease token and lease expiry semantics;
- Exact retry counter and `next_attempt_at` update rules;
- Idempotent external delivery key (the immutable `event_id`);
- Ack/failure transitions, terminal `DEAD` behavior and immutable payload preservation;
- Worker identity, exact column-level privileges, and whether state transitions are verifier-owned routines or a separately approved narrowly scoped worker boundary.

Until those decisions and tests exist, delivery operations remain **NOT IMPLEMENTED / NOT ACCEPTED**. Do not infer that the domain-event append contract also authorizes delivery worker access.

## 4. Lock/wait and privilege requirements

- The domain operation's existing lock prefix remains authoritative; event append occurs after the relevant domain/Actor/authority locks. Event append must not introduce a reverse lock edge into domain tables.
- The unique `event_id` constraints on Audit and Outbox can create concurrent uniqueness waits. Both inserts must use one canonical UUID and remain in the same transaction. A two-connection duplicate-event schedule is required under the intended Runtime identity.
- Semantic validation currently performs reads of related rows. The verifier-owned implementation must either consume already locked/revalidated facts or acquire a documented deterministic lock set; it must not perform unbounded dynamic relation discovery after acquiring event-table locks.
- Audit append requires exact verifier-owned INSERT authority. Audit UPDATE/DELETE remains denied except the existing Actor-FK nullification mechanism under a separately controlled deletion path.
- Outbox append requires exact verifier-owned INSERT authority. Delivery updates, if later approved, must be limited to explicit state columns and guarded transitions; immutable identity/payload columns remain unavailable to the worker.
- PUBLIC EXECUTE must be absent for verifier entrypoints. Runtime receives only exact EXECUTE on the fixed owning domain operation, not a generic event-append API.
- No table-wide Runtime UPDATE, generic lock coordinator, caller-supplied SQL, or caller-selected event registry lookup is permitted.

## 5. Acceptance evidence still required

1. A per-domain-operation event coverage table mapping every mutation to required action, event type, aggregate/revision, payload schema, caller and rollback behavior; explicitly resolve Revision-create gaps.
2. Fixed SQL/verifier implementation design that preserves DQ-10-B and the domain lock prefix, with exact owner, search_path and ACL evidence.
3. Positive ordinary-workflow tests and negative direct INSERT/UPDATE/DELETE tests under the exact intended non-owner Runtime identity on the real migrated schema.
4. Two-connection schedules for same-event duplicate append, conflicting event UUID reuse, domain rollback after append, and concurrent duplicate Outbox insertion.
5. Prove Audit and Outbox are both absent after any domain transaction rollback and exactly one pair exists after a successful idempotent retry.
6. If delivery is in scope, separately approved worker/lease/retry protocol, column-level ACL proof, claim contention, crash recovery, duplicate external delivery and terminal-state tests.
7. Verify all relevant triggers execute with the intended verifier/worker identity and fixed safe search_path; no caller-settable GUC may bypass the boundary.

Existing `catalog/test_audit_outbox.py` covers pair creation, semantic mismatch, idempotency, conflicting reuse, transaction rollback, Audit immutability, Outbox payload immutability and delivery-state guard behavior at the Django test layer. These tests are source evidence only in this checkpoint; they were **not run** and do not prove the intended Runtime principal or verifier-owned SQL boundary.

## 6. Decisions and stop lines

- DQ-10-B remains the approved architecture and is not reopened here.
- This report does not choose an Outbox worker design or authorize a worker principal.
- Revision event coverage must be explicitly decided per mutation; do not add generic events mechanically.
- No SQL, migration, application code, role, grant, ACL, key, feature flag, target database or deployment was changed.
- `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0` remains unchanged.
- C8.1 remains **OPEN / BLOCKING — NO-GO**; C8.2 remains blocked.

## 7. Next authorized action

Complete the per-operation event coverage table for Revision, Review, Media, Measurement, Attribute Value, Relationship and Variant Package mutations; reconcile each event's action/type/payload against `EVENT_SPECS` and current service callsites. In parallel, prepare an owner decision brief only if a separate Outbox delivery worker is to be introduced. Do not implement SQL routines or change privileges in this documentation-only step.
