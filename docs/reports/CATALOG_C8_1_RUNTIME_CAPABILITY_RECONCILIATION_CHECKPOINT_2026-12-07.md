# C8.1 Runtime Capability Reconciliation Checkpoint — 2026-12-07

## Disposition

**C8.1 remains OPEN / BLOCKING — NO-GO. C8.2 remains blocked.** This checkpoint reconciles the currently committed evidence and establishes the next bounded analysis task. It makes no privilege, verifier, locking, or deployment decision.

## Repository and evidence provenance

- Repository: `a7367reza/Catalog`
- Working branch: `f1/installer-v6-implementation`
- PR: [#21](https://github.com/a7367reza/Catalog/pull/21), OPEN / DRAFT / NOT MERGED
- Base branch: `main`, base SHA `5a6ccd019de8115b7799a325c15b81fc1606a818`
- Branch head at review: `395c3c2036745c6c8a8977394f536ee854774205`
- Successful integrated F1 tested code SHA: `31435d741c205c68a2c12af369c26033e4314220`
- GitHub compare: tested SHA → branch head is 8 commits ahead / 0 behind. The four changed paths are `.github/workflows/f1-provisioning-installer.yml`, `docs/DOCUMENT_INDEX.md`, `docs/PRODUCT_ROADMAP.md`, and `docs/reports/CATALOG_F1_INSTALLER_V6_IMPLEMENTATION_CHECKPOINT_2026-12-07.md`. No application source, migration, Installer SQL, manifest, or test source changed after the successful tested snapshot.

### Current F1 acceptance evidence

Workflow [47805569218](https://github.com/a7367reza/Catalog/actions/runs/47805569218) completed SUCCESS. The current GitHub Actions job listing confirms all three jobs completed successfully:

| Job | Job ID | Result | Scope |
|---|---:|---|---|
| Synthetic Installer | 146582525921 | PASS | Static checks, fresh/reinstall/verify, drift and fail-closed |
| Django + PostgreSQL | 146582526398 | PASS | Two-connection P3 lock-order tests, signed Product-create adapter, independent Ed25519 signer comparison, real-schema Runtime adapter E2E |
| Real migrated-schema Installer | 146582526479 | PASS | Disposable role/database setup, Django migrations, CLI install/verify/reinstall/verify, Phase 4 drift/fail-closed |

This establishes the integrated Installer v6 + Commerce CI acceptance at the tested source scope. It does not establish a current target database state, staging/production qualification, a final general-purpose Runtime grant model, C8.1 closure, C8.2/C8.3/C9 closure, or permission to deploy. `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0` remains the required state.

## 1. Evidence now durable in the repository

1. **Schema inventory:** disposable PostgreSQL 18.6 / PostGIS 3.6.4 snapshot, Catalog migrations 0001–0050 and Measurement 0001–0004; 49 Catalog/Measurement tables, 171 source FKs, 45 partial unique indexes, 49 identity sequences, 123 enabled non-internal trigger attachments, 88 attached trigger functions, and 93 routines. Source: [exact inventory report](CATALOG_C8_1_POST_0050_EXACT_OBJECT_INVENTORY_2026-12-07.md), workflow [47701464534](https://github.com/a7367reza/Catalog/actions/runs/47701464534), artifact 16009387090.
2. **FK map:** all 171 Catalog/Measurement-source FK rows are persisted in `data/CATALOG_C8_1_FK_SOURCE_MAP_2026-12-07.csv.gz`; this is disposable-CI evidence, not a live target query.
3. **Partial unique indexes:** all 45 predicates have per-index writer/test classification in `data/CATALOG_C8_1_PARTIAL_UNIQUE_INDEX_WRITER_TEST_MAP_2026-12-07.csv`. Five direct predicate-specific concurrent wait/reject tests were identified; the remaining rows are not thereby proven concurrency-safe.
4. **Product history writer:** Product INSERT emits an INITIAL ProductCategoryAssignment write. The installed F1 design routes the signed Product-create command through `catalog_security.consume_signed_command` and the separate `pinmarket_initial_history_writer` SECURITY DEFINER trigger owner. The integrated F1 run above now provides PASS evidence for the real-schema signed-command and Django adapter acceptance at the tested SHA.
5. **Category Transfer:** database guards and two-sided decision aggregation exist, but no complete application SUBMIT / DECIDE / REJECT / STALE / APPLY lifecycle was found in the reviewed service paths. The decision trigger moves the aggregate to APPROVED/REJECTED; it does not apply the Product category change. C8.2 remains blocked.

## 2. Remaining C8.1 blockers — do not infer a grant design

### A. Ordinary ORM row-lock compatibility

Current Django services use `SELECT ... FOR UPDATE` across authorization, revisions, publication, review, GTIN, Category Transfer helpers, and Measurement. PostgreSQL requires UPDATE privilege on a relation targeted by `SELECT FOR UPDATE`. The disposable zero-table-privilege Runtime candidate therefore cannot execute ordinary ORM lock paths. This is a demonstrated incompatibility of that candidate, not approval for broad UPDATE grants.

### B. Per-object Runtime capability matrix

The current `CATALOG_MEASUREMENT_RUNTIME_WRITE_MATRIX_v1.md` is explicitly provisional and contains a historical branch label. It must not be treated as a final grant script or as an approved operation boundary. A final matrix is still needed for every in-scope table/column, including:
- direct SELECT / INSERT / UPDATE / DELETE / TRUNCATE / REFERENCES / TRIGGER disposition;
- caller identity (Runtime, verifier, dedicated trigger writer, worker, owner/migrator);
- row-lock requirement and exact ORM/service lock prefix;
- trigger-invoked dependent writes and their security context;
- positive ordinary-workflow and negative direct-DML proof;
- Audit/Outbox atomicity and rollback behavior.

### C. Routines and sequences

- All 93 captured routines had effective EXECUTE through PostgreSQL's default PUBLIC behavior in the disposable inventory. This is not an approved Runtime allowlist. The five routines not attached to the captured non-internal trigger set require individual source disposition; no blanket EXECUTE policy is approved.
- The 49 sequences are identity-owned by the listed table PK columns and owned by `pinmarket_owner`. Runtime and Migrator had zero effective sequence privileges in the disposable capture. The ownership/name map exists, but the per-operation consumer and exact sequence privilege matrix is not yet closed. Sequence advancement is not a row-lock edge and is not rolled back like ordinary row changes.

### D. Trigger and deferred-constraint wait graph

The FK map and transaction-path report identify 11 referential SCCs and two inbound Commerce FK edges. SCC membership alone is not a deadlock. Concrete writer callsites, explicit lock prefixes, trigger-induced writes, deferred constraint timing, unique-index waits, and COMMIT/ROLLBACK outcomes must be reconciled before proposing any new independent-connection schedule.

Known trigger-dependent write paths that must remain explicit:
- Product INSERT → initial ProductCategoryAssignment history;
- TransferDecision INSERT → ProductCategoryTransfer aggregate UPDATE;
- MeasurementUnitRevision INSERT → MeasurementUnit revision-counter UPDATE;
- MeasurementUnitRevision publication → MeasurementUnit current-published-revision pointer UPDATE.

The installed Product-create trigger-writer boundary is a distinct accepted F1 path. The Measurement triggers remain invoker-security in the reviewed migration source and their effective Runtime capability is not proven by the Product-create acceptance.

### E. Direct-DML and verifier boundaries

C8.1 still needs a complete, operation-specific direct-DML disposition for non-Product-create writes, exact callable routine ACL policy (including PUBLIC/default ACL), and a positive ordinary-workflow proof under the intended non-owner identities. DQ-10 remains unresolved. No option is inferred or approved here.

## 3. Bounded next analysis (read-only)

Before code, grants, verifier SQL, or concurrency test changes:

1. Reconcile the current Runtime write matrix against the exact current source and migrations; replace stale branch/provenance statements with a clearly versioned current-source review, without converting provisional rows into approvals.
2. Produce a per-operation table/column capability matrix for all Catalog + Measurement writers, including the row-lock privilege dependency and all trigger-dependent writes.
3. Classify each of the 49 identity sequences by consuming operation, caller identity, INSERT path, and minimum required sequence privilege.
4. Source-review all 93 routine definitions and ACLs; explicitly classify the five unattached functions and propose (do not apply) the exact PUBLIC/role EXECUTE disposition.
5. Tie each partial-index row to the actual writer, exception/savepoint handling, test method, exact tested SHA, and run result. Preserve uncovered rows as gaps.
6. Complete writer callsite and transaction-prefix mapping for both inbound Commerce FKs and the 171 deferred FKs. Only then propose additional COMMIT-first / ROLLBACK-first schedules for concrete uncovered wait edges.
7. Present the resulting alternatives and unresolved trade-offs for owner decision, including DQ-10. Do not select broad UPDATE, SECURITY DEFINER, advisory-lock, or alternate executor architecture by inference.

## 4. Explicit boundaries

- No code, migration, Installer SQL, manifest, role, grant, revoke, default ACL, ownership, trigger, verifier, key, feature flag, or database was changed in this checkpoint.
- No new test or workflow was run for this documentation reconciliation. The F1 run above was retrieved and its three job conclusions independently checked.
- No live Development/Staging/Production database was accessed.
- No local Working Tree was inspected; repository state was read through GitHub.
- C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked; DQ-10 remains unresolved.
- `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`; no deployment or target DB operation is authorized.

## 5. Next action

Complete the read-only per-object Runtime capability / sequence / routine matrix and reconcile it against current writer paths. Do not begin C8.2 or change database privileges until the owner has reviewed and approved the resulting architecture decision.
