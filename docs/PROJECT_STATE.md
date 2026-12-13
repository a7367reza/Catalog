# PinMarket Product Catalog — Project State

**Snapshot date:** 2026-12-07  
**Repository:** `a7367reza/Catalog`  
**Official repository branch:** `main`  
**Default branch:** `main`  
**Status:** Active development; not release-complete.

## Current repository provenance

- Official repository: `a7367reza/Catalog`.
- Official branch: `main`.
- Snapshot baseline transferred to this repository: `6b3a3679f6cb15c7c270d6f660a44c1c2bbb66f0`.
- This repository is a snapshot originating from the legacy `reza-7367/pinmarket-product` repository. The legacy repository and its `feature/f1-provisioning-installer` branch are historical provenance only, not the active development source for this project.
- The snapshot does not carry the legacy Git history. Legacy HEADs, commit SHAs, branch comparisons, and Actions run links remain historical records and are not independently verified against this repository's `main` snapshot.
- Historical evidence label: **Historical evidence from the legacy repository. Not independently verified against the current `a7367reza/Catalog` main snapshot.**
- GitHub API inspection verifies committed refs only; no local Working Tree was inspected for this documentation task.

> Always read the live GitHub branch ref at the start of a new chat. The commit recorded below is the verified baseline for this documentation-standard implementation, not a substitute for checking the live ref again.

## 1. Historical legacy-repository baseline (provenance only)

- Legacy feature-branch HEAD at completion of the main-only documentation reconciliation batch: **45e09ccf5683861138e3fcdaeba64f296122ea5f**.
- The documentation-standardization commits after code baseline **a855086af2afdd210bda3220431c4439d1541be0** were reviewed and contain documentation-only changes; the application code baseline was not changed.
- Legacy repository default-branch baseline at the comparison checkpoint: **main @ 1e0a46d5f47fc2f76c32cdeab16694a169a1d576** (the last of the eight main-only documentation commits reviewed).
- At the live comparison immediately before this reconciliation batch, the legacy feature branch and legacy main were diverged: feature branch 633 commits ahead and 8 behind. The eight main-only commits were reviewed individually; they are documentation-only and their substantive findings are now preserved in [Product–Logistics main-branch reconciliation](reports/PRODUCT_LOGISTICS_MAIN_BRANCH_RECONCILIATION_2026-11-30.md). No merge or cherry-pick was performed. Recheck live refs before any future transfer or merge.
- No application code, migration, database, workflow, role, grant, key, or deployment change was made in this documentation-standard work.

## 2. Current active stage

**C8.1 — Global Lock Graph / Runtime Privilege / Verifier Safety: OPEN / BLOCKING — NO-GO.**

**C8.2 remains blocked.** Do not start Category Transfer adapter/service implementation until C8.1 is formally accepted against its exit criteria.

## 3. Latest evidence-backed checkpoint

The post-0050 inventory was captured from a disposable PostgreSQL 18.6 / PostGIS 3.6.4 CI database after applying Catalog migrations 0001–0050 and Measurement migrations 0001–0004. It is not an actual target Runtime database.

- 171 validated, initially deferred Catalog/Measurement foreign keys;
- 11 non-trivial referential strongly connected components;
- two inbound deferred Commerce-to-Catalog foreign keys;
- 45 partial unique indexes;
- 49 Catalog/Measurement sequences;
- 93 routines with effective EXECUTE under the synthetic Runtime identity, due to PUBLIC EXECUTE entries;
- synthetic Runtime has no effective table or sequence privileges, so ordinary Django workflow compatibility is not proven.

These are inventory observations, not proof of deadlock cycles or an approved deployable Runtime grant model.

### Implementation checkpoint — 2026-12-08

The effective-privilege verifier is implemented in Installer v6 (v5 frozen; no v7). **Owner decision (2026-12-08): the normal verifier is fail-closed.** Any effective Runtime access not yet compatible with the approved policy (direct grants, PUBLIC, role membership / inheritance, column-level grants; tables, sequences, routines) keeps the security result at `OPEN / BLOCKING — NO-GO`: `verify` prints that banner and exits 4, never prints a security pass (`--integrity-only` prints NOT EVALUATED), and needs no GUC; PUBLIC / membership / column-level access is also an integrity failure. Today there are **92 open findings** (87 trigger functions + 3 nested helpers + 2 orphans; 1 of the 88 attached trigger functions is closed by the Installer); direct Runtime grants add more (the approved `provision_runtime_v1.sql` adds 6 table findings → 98). Table/sequence DML policy and routine EXECUTE policy are separate manifest sections. Proven on PostgreSQL 18.6: a trigger function cannot be invoked directly and needs no EXECUTE to fire; a nested helper needs EXECUTE for the role that fires the trigger; the target helper design (no PUBLIC / Runtime EXECUTE, explicit EXECUTE for SECURITY DEFINER coordinator owners) works on the real schema but cannot be applied before the DQ-10-B coordinators exist ([design](design/CATALOG_C8_1_HELPER_EXECUTE_ARCHITECTURE_v1.md)). The two orphans were not removed. Nothing was revoked, granted or deployed. Local evidence only (PG 18.6 built from source); not pushed; no GitHub Actions run. Details: [gap report §11](reports/CATALOG_C8_1_RUNTIME_EFFECTIVE_PRIVILEGE_VERIFIER_GAP_2026-12-07.md); [93-routine reconciliation](reports/CATALOG_C8_1_ROUTINE_RECONCILIATION_2026-12-08.md). **C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.**

**Correction:** the post-0050 note above says 93 routines are effectively executable; after the Installer objects phase it is 92 of 93 (the managed history function is closed). Earlier text that the Runtime has an explicit `privileges: []` census is inaccurate: the manifest has no `privileges` key for the Runtime role, and direct Runtime grants are now open security findings.

See [post-0050 evidence](reports/CATALOG_C8_1_POST_0050_EVIDENCE_2026-12-06.md), [lock graph inventory](reports/CATALOG_C8_1_POST_0050_LOCK_GRAPH_INVENTORY_2026-12-06.md), and [final C8.1 disposition](reports/CATALOG_C8_1_FINAL_GATE_DISPOSITION_2026-12-05.md).

## 4. Next authorized work

Continue C8.1 only:

1. Map the 11 FK SCCs to concrete ORM/service/direct-DML transaction paths and analyze deferred key-share/constraint-trigger timing, including both Commerce inbound edges.
2. Reconcile the 45 partial unique indexes with owning write paths and existing concurrency evidence; preserve passing schedules.
3. Classify all 49 sequences and the 93 effectively executable routines, including the five non-trigger helpers and PUBLIC EXECUTE surface.
4. Define the intended Runtime read/write execution model and exact per-object privileges.

**Explicit unresolved C8.1 blocker — ORM row locking:** PostgreSQL requires `UPDATE` privilege on the target relation for `SELECT ... FOR UPDATE`. A strictly SELECT-only Runtime principal therefore cannot execute the current Django ORM row-lock paths. In addition, some `SECURITY INVOKER` triggers perform dependent writes during ordinary operations. This is a blocker to record and resolve through the approved C8.1 process; it does not approve broad Runtime DML or select a new security architecture. See `docs/design/CATALOG_MEASUREMENT_RUNTIME_WRITE_MATRIX_v1.md`, §9.

**DQ-10-B reconciliation:** DQ-10-B is APPROVED (2026-11-22) in `docs/decisions/CATALOG_COMMERCE_DECISION_REGISTER.md` ([authority reconciliation](reports/CATALOG_C8_1_DQ10_B_AUTHORITY_RECONCILIATION_2026-12-07.md)). Earlier entries that say "DQ-10 unresolved" are superseded for the architecture selection only; coordinators, per-operation EXECUTE surface and workflow proof remain open, so approval does not close C8.1.
5. Complete the actual-schema fixed verifier contract and prove both denied direct DML and successful ordinary workflows under the intended non-owner Runtime identity.
6. Only after those prerequisites, revisit blocked schedule rows 6/12 and issue a formal C8.1 decision.

Do not repeat passing schedules without a relevant uncovered edge. Do not start C8.2.

## 5. Other important open/deferred work

- F1 Stage 8 B9 Phase B is not closed; see OPEN_DECISIONS.md.
- Wholesale/B2B seller-buyer identity and offer design remains open.
- Inventory is an approved independent target domain but implementation is deferred.
- Stores, Cart, Orders, and Logistics integration remains deferred to a controlled stage. The historical source audit confirms a post-dispatch cancellation/stock-restoration release blocker and records Stores source-contract gaps; see [Product–Logistics reconciliation](reports/PRODUCT_LOGISTICS_MAIN_BRANCH_RECONCILIATION_2026-11-30.md). These findings do not authorize cross-domain implementation.
- Production provisioning, role/grant changes, signing-key operations, deployment, rollout, and restore remain separately gated.

## 6. Documentation-standard implementation record

The earlier documentation-standardization record refers to the legacy repository and its feature branch. For current continuation, use `a7367reza/Catalog` on `main` and query the live ref before each task. This provenance-alignment batch changes documentation only; it does not alter application code, migrations, database behavior, workflows, roles, grants, keys, or deployment.


## 7. Main-only documentation reconciliation — 2026-12-06

The eight commits unique to `main` at the comparison checkpoint were reviewed. All eight changed documentation only. Their substantive Product–Logistics delivery alignment, post-dispatch stock-restoration defect, cancellation-test coverage gap, and Stores source-contract findings were preserved in `reports/PRODUCT_LOGISTICS_MAIN_BRANCH_RECONCILIATION_2026-11-30.md`. The cited `orders/models.py`, `orders/tests.py`, `orders/services.py`, `stores/models.py`, `stores/services.py`, and `orders/views.py` source snapshots were checked against the active branch; the cited key blobs match. No merge, cherry-pick, application-code change, test, migration, or deployment was performed. This branch comparison is historical legacy-repository context and does not describe the current `a7367reza/Catalog` branch topology.


## 8. C8.1 current-source reconciliation — 2026-12-07

Reviewed current `main` at source-review base `0b614ec5d799591e97abfefd9e4bf0d7f364f89b` through GitHub API. Current service files confirm row-lock calls across Authorization, GTIN, Revisions, Publication, Review, Category Transfer helpers, and Measurement. Migration source confirms dependent trigger writes in Product initial Category history, Category Transfer decision aggregation, and MeasurementUnit revision counter/current-pointer maintenance.

The read-only Runtime candidate is incompatible with current ORM row locks; the matrix's options remain alternatives only, not approved architecture. Broad Runtime UPDATE, production ACL changes, SECURITY DEFINER changes, verifier implementation, and Category Transfer integration remain unauthorized. DQ-10 remains unresolved.

The post-0050 counts remain historical disposable-artifact evidence, not a fresh query of a current target database. The 11 FK SCCs are not deadlock proof; two inbound Commerce FKs must remain in scope. See [C8.1 source reconciliation report](reports/CATALOG_C8_1_RUNTIME_LOCK_PRIVILEGE_SOURCE_RECONCILIATION_2026-12-07.md).

**Tests/workflows:** none run. **Database/runtime:** not accessed. **Local Working Tree:** not inspected. **Current gate:** C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked.

**Next action:** build the concrete FK/transaction-path matrix and per-object Runtime capability matrix, then present architecture alternatives for owner decision.

## 9. C8.1 FK / transaction-path matrix — 2026-12-07

A read-only review against current `main` HEAD `2949c93bd1d90b16623a3de9ba949e3dad8e42a7` mapped the 11 post-0050 FK SCCs to current identity/revision model references, Django service writers, relevant triggers, and deferred/implicit wait questions. Both Commerce inbound edges remain included: StoreProduct → ProductVariant and CommercialPackage → VariantPackage.

The report explicitly distinguishes referential SCCs from deadlocks. No PostgreSQL lock wait graph was captured, and no COMMIT/ROLLBACK concurrency test was run in this pass. Existing focused PASS/structural evidence remains scoped; the five-test partial-unique aggregate PASS record is not expanded to all 45 predicates because the current repository evidence does not map every test to each family.

See [C8.1 FK / transaction-path matrix](reports/CATALOG_C8_1_FK_TRANSACTION_PATH_MATRIX_2026-12-07.md). C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked. DQ-10 remains unresolved.

**Tests/workflows:** none run. **Database/runtime:** not accessed. **Local Working Tree:** not inspected. No application code, SQL, migration, role/grant, key, or verifier change.

**Next action:** complete FK constraint/column and Commerce writer inventories, map all 45 partial-index predicates to evidence, classify all 49 sequences, then prepare only justified COMMIT/ROLLBACK schedules and the Runtime per-object capability matrix.

## 10. C8.1 Commerce writer / sequence source audit — 2026-12-07

A bounded current-source review confirms `commerce/admin.py` registers `StoreProduct` and `CommercialPackage`, establishing Django Admin write entry points for the two inbound Catalog FKs. `CommercialPackage.save()` calls `full_clean()` before saving. The previously apparent `stores.views.add_product` path is not a Commerce writer: its form persists `stores.Product`, not `commerce.StoreProduct`.

This does not close the repository-wide writer scan or prove the transaction/lock prefix of Admin writes. No dedicated cross-domain COMMIT/ROLLBACK schedule was run. The 49 post-0050 sequence names, owning columns, consumers, and exact privileges remain unclassified because the raw inventory rows were not available in the reviewed repository documents. The 74-sequence figure in the Runtime matrix remains stale/unreconciled.

See [C8.1 Commerce writer and sequence source audit](reports/CATALOG_C8_1_COMMERCE_WRITER_SEQUENCE_SOURCE_AUDIT_2026-12-07.md).

**Tests/workflows:** none run. **Database/runtime:** not accessed. **Local Working Tree:** not inspected. No code, SQL, migration, role/grant, trigger, key, or verifier change. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked; DQ-10 unresolved.

**Next action:** obtain exact post-0050 sequence inventory rows; complete repository-wide Commerce writer, 171-FK constraint/column, and 45 partial-index predicate-to-test mappings. Do not infer a new concurrency schedule until a concrete uncovered wait edge is identified.


## 11. C8.1 current-repository inventory workflow checkpoint — 2026-12-07

The active schema-inventory workflow in this repository was triggered on an isolated branch, producing run [47700786121](https://github.com/a7367reza/Catalog/actions/runs/47700786121), head `42e92baca17e48dc666404ecf3ecb67ad7d39953`. At the checkpoint, the run was still initializing its disposable PostgreSQL service; no artifact or result was available. This run is distinct from the historical inventory run in the legacy `reza-7367/pinmarket-product` repository.

No exact sequence/FK inventory is claimed until the current run completes and its artifact is downloaded and parsed. See [inventory run checkpoint](reports/CATALOG_C8_1_POST_0050_INVENTORY_RUN_CHECKPOINT_2026-12-07.md).

No production/staging DB access or code/migration/grant/verifier change occurred. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved.

## 12. C8.1 current-repository inventory workflow failure — 2026-12-07

Run [47700786121](https://github.com/a7367reza/Catalog/actions/runs/47700786121) failed at the first Runtime inventory capture because `devtools/postgres_privilege_proof/inspect_actual_schema.sql` is absent from the current repository tree. Disposable PostgreSQL startup, principal/database provisioning, dependencies, and migrations (Catalog 0001–0050; Measurement through 0004; other app migrations) succeeded. Migrator/Owner/Verifier captures and artifact upload were skipped. No exact inventory rows were produced.

The workflow, README and `run.sh` all reference this missing file. This is a source/repository defect, not a PostgreSQL or migration failure. See [failure analysis](reports/CATALOG_C8_1_POST_0050_INVENTORY_RUN_FAILURE_2026-12-07.md).

No live target database or local Working Tree was accessed. No code, migration, grant, role, trigger, verifier, key or deployment was changed in this audit. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved.

**Next action:** add a reviewed read-only inventory SQL file, validate its four identity captures, rerun the disposable workflow, then derive the exact 49-sequence and 171-FK maps from the artifact.
## 13. C8.1 inventory SQL repair and retry — 2026-12-07

The missing read-only inventory SQL was added in PR #7, merge `05c5e83d9aaf60da3e627cc0588b4dbf7c6b58fd`. It captures session/role/database/schema, table/column privileges, FK details, constraints, indexes, sequences, triggers, routines and ACLs, inside an explicit READ ONLY transaction.

Retry run [47701464534](https://github.com/a7367reza/Catalog/actions/runs/47701464534) is in progress on an isolated branch. No artifact or SQL execution result is yet available; no inventory counts/names are claimed. See [repair checkpoint](reports/CATALOG_C8_1_INVENTORY_QUERY_REPAIR_CHECKPOINT_2026-12-07.md).
## 14. C8.1 post-0050 exact inventory — 2026-12-07

Current-repository disposable inventory run [47701464534](https://github.com/a7367reza/Catalog/actions/runs/47701464534) passed all steps and uploaded artifact 16009387090 (SHA-256 `4bac217e517f630cd137e172a36a62af03f243aeb0805ec110cf47af76a0c927`; expiry 2027-01-05). Snapshot `662df3beab50f6ea661bd36f60e87757a1a20c1d` applied Catalog 0001–0050 and Measurement 0001–0004 on PostgreSQL 18.6 / PostGIS 3.6.4.

Catalog/Measurement scope: 49 tables, 440 columns (285 not-null), 171 source FKs, 134 unique/primary indexes (45 partial unique), 123 enabled non-internal triggers / 88 distinct attached functions, 93 routines, and 49 identity sequences. All 216 public FKs are validated, DEFERRABLE INITIALLY DEFERRED, NO ACTION on UPDATE/DELETE. Two inbound Commerce FKs target ProductVariant and VariantPackage.

Runtime and Migrator have zero effective privileges on the 49 tables and sequences; Owner has all; Verifier has none. All 93 routines are effectively EXECUTE via default PUBLIC EXECUTE and all are SECURITY INVOKER. See [exact inventory report](reports/CATALOG_C8_1_POST_0050_EXACT_OBJECT_INVENTORY_2026-12-07.md).

**Remaining:** persist the 171 exact FK rows into a durable source map; map 45 partial predicates to writer/test/run evidence; classify the five unattached routines; reconcile trigger/deferred/unique waits; resolve Runtime row-lock compatibility and verifier contract. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved.

## 10. C8.1 durable FK source map — 2026-12-07

Artifact 16009387090 from successful current-repository workflow 47701464534 was re-downloaded and parsed. The Runtime capture yielded exactly 171 rows with `source_scope=catalog_measurement`; the rows were sorted and persisted as [the compressed FK source map](reports/data/CATALOG_C8_1_FK_SOURCE_MAP_2026-12-07.csv.gz). CSV SHA-256: `e618a462b1fc3c40c340d3d9340daf8854f9a4d15890dffc64c1131fe3a013d9`. Every row is validated, DEFERRABLE INITIALLY DEFERRED, and NO ACTION for UPDATE/DELETE.

This is frozen disposable PostgreSQL 18.6 / PostGIS 3.6.4 evidence, not a live target-database query. It closes the durable FK row extraction only. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved. No tests or new workflow were run; no DB, roles, grants, migrations, verifier, keys, or deployment changed. Local working tree was not inspected.


## 2026-12-07 — 45 partial unique index evidence reconciliation

The 45 index declarations now each have a row in [the predicate-to-writer/test map](reports/data/CATALOG_C8_1_PARTIAL_UNIQUE_INDEX_WRITER_TEST_MAP_2026-12-07.csv), with source paths, existing test references, and explicit coverage status. Five direct predicate-specific concurrent wait/reject tests were found; all other rows remain bounded as functional-only/no-direct-concurrency or writer-gap. In particular, the 12 Media indexes are not covered by related media lock-order tests; 11 Review indexes are not covered by the category-target concurrency fixture; and two pending GTIN predicates lack direct concurrent proof. ProductCategoryTransfer has no complete production application service. No tests/workflows ran. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved.

## 2026-12-07 — Product Category Assignment / Transfer writer trace

Read-only source review against `c3102673f25843a7588b0551c50240c0d6da5ae7` confirmed that migration 0038's AFTER INSERT Product trigger creates the INITIAL ProductCategoryAssignment through a SECURITY INVOKER function. The ordinary `create_product()` service relies on that dependent write. The signed Product-create adapter is a separate path whose verifier SQL body was not re-audited here.

Transfer database guards validate request/decision writes and move the aggregate to APPROVED/REJECTED after two-sided decisions, but do not apply the category change. Migration 0050's transfer-assignment guard validates and locks Category endpoints → Product → Transfer; it does not perform the apply operation. No complete application submit/decide/apply service was found in the reviewed Catalog service/model/admin/management-command paths. Direct model inserts in `catalog/test_category_transfer.py` are test fixtures, not production writer evidence.

See [Product Category Assignment / Transfer writer trace](reports/CATALOG_C8_1_PRODUCT_CATEGORY_ASSIGNMENT_TRANSFER_WRITER_TRACE_2026-12-07.md). The initial-assignment index remains functional-only for concurrency; transfer assignment/open-transfer indexes remain writer gaps. No tests/workflows/DB operations ran; no application/security/schema change. GitHub API-only review; local Working Tree not inspected.

**Current gate:** C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved. **Next action:** add the Product-trigger dependent write to the per-object Runtime capability/wait matrix and review the signed Product-create verifier SQL contract. Transfer implementation remains out of scope.

## 2026-12-07 — Signed Product-create verifier / trigger boundary

Current `main` source at base `d6c770491f1d392146767b58f3458835ddf9f6a0` confirms that the Django signed adapter does not lock rows; it obtains a read-only authority hint, signs a fixed PRODUCT_CREATE envelope and calls only `catalog_security.consume_signed_command` inside the outer transaction. The verifier function is SECURITY DEFINER owned by `pinmarket_verifier`, and owns advisory/key/Category → Actor → RoleAssignment locking, authorization re-check, Product insert and ledger/outcome writes.

Migration 0038 creates the initial-history trigger as INVOKER, but the installed F1 Installer state manages that exact function as SECURITY DEFINER owned by separate NOLOGIN `pinmarket_initial_history_writer`, with pinned `pg_catalog, public, pg_temp` search_path, owner-only EXECUTE, body hash and narrow Product SELECT / assignment INSERT / sequence USAGE privileges. Runtime receives only EXECUTE on the consume API for this path; it does not receive direct Product or history INSERT. The previous §8.1 matrix text claiming the adapter acquired locks and that the trigger should be verifier-owned was corrected.

Detailed source evidence and test references: [Signed Product Create verifier / trigger trace](reports/CATALOG_C8_1_SIGNED_PRODUCT_CREATE_VERIFIER_TRIGGER_TRACE_2026-12-07.md). Real-schema SQL and Django adapter tests exist in source and the manual F1 workflow includes them, but no current PASS was run or retrieved in this pass. Target DB Installer state and feature-flag state were not inspected; feature flag remains disabled by default. No implementation or security object changed.

**Current gate:** C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved. **Next:** obtain and review a current-repository real-schema signed-command + Django adapter run, then continue the remaining per-object Runtime capability/global wait graph.


## 2026-12-07 — Signed Product-create acceptance dispatch blocker

Current official `main` was verified at `2cb1810e69cd12f45db3b1b0c7f876e6e2c404c7`. The F1 Provisioning Installer workflow is active and manual-dispatch; source includes the real-schema signed-command tests and the Django adapter E2E test as Runtime. The connected GitHub action interface available to this session has no workflow-dispatch operation, and rerun operations cannot create a new run. No current-main acceptance run was dispatched or retrieved, so no PASS is claimed. This is a tooling limitation, not a workflow failure.

Owner action: manually run [the workflow](https://github.com/a7367reza/Catalog/actions/workflows/f1-provisioning-installer.yml) on `main`; verify the checked-out SHA equals current `main`; inspect the real migrated-schema and Django adapter jobs and preserve their logs/artifacts. Details: [acceptance dispatch blocker](reports/CATALOG_C8_1_SIGNED_PRODUCT_CREATE_ACCEPTANCE_DISPATCH_BLOCKER_2026-12-07.md).

No tests/workflows or DB operations ran in this checkpoint; no code, migration, SQL, Installer, role/grant, trigger, key, feature flag, or deployment changed. GitHub API-only; local Working Tree not inspected. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved.


## 2026-12-07 — F1 acceptance run failure analysis

Run [47775733191](https://github.com/a7367reza/Catalog/actions/runs/47775733191) was dispatched on exact current-main SHA `1178f1268056ecb0d3a86c235e7fc185f3711c91`; all three jobs failed. The synthetic Installer static suite ran 8 tests (6 passed, 2 failed): manifest body hash and manifest freshness checks both identify stale `catalog_product_category_assignment_insert_guard_fn` metadata (manifest 58145..., migration-0050 source d0ca...). The real migrated-schema job completed migrations through Catalog 0050, then Installer verification failed on the same hash mismatch; signed-command tests skipped. The Django job failed at `manage.py check` with five Commerce Index names violating Django's 30-character `models.E034` rule; targeted signed Product-create tests did not run and Runtime adapter E2E skipped. No workflow artifacts were uploaded.

Detailed logs, source reconciliation and safe remediation order: [F1 acceptance failure analysis](reports/CATALOG_C8_1_F1_ACCEPTANCE_FAILURE_ANALYSIS_2026-12-07.md). Do not regenerate v5 manifest in place without establishing whether a v5 installation exists; checksum is persisted in `installer_state`, so a changed same-version package would reject an installed v5 estate. If v5 may exist, preserve it and design a pinned forward upgrade. Rename the five Commerce indexes using a new migration; do not edit 0001.

No remediation code or tests were run in this documentation checkpoint; no target DB, role, grant, trigger, key, flag or deployment was touched. C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved. Feature flag remains disabled.

## 9. F1 acceptance failure and v6 remediation checkpoint — 2026-12-07

Current-main F1 run `47775733191` failed in all three jobs. The Installer static tests and real migrated-schema verification failed because v5 pins the pre-migration-0050 body hash for `catalog_product_category_assignment_insert_guard_fn`; Django `manage.py check` failed on five Commerce index names longer than Django's 30-character limit. Signed-command SQL tests and Runtime adapter E2E were not reached.

Owner approved preserving v5 and using a forward v6 direction because the existence of an installed v5 estate is unknown. Source review identified a mandatory additional design issue: after migration 0050 changes the trigger body, strict verification against the immutable v5 manifest fails, so a naïve v5→v6 predecessor check would reject a legitimate estate. V6 needs an exact, one-time compatibility preflight for this single migration-0050 body change, with strict verification of all other v5 state and final verification against v6. The v5 package must remain byte-identical and immutable.

The independent Commerce fix must be a new reversible migration renaming all five indexes and aligning model state; do not edit `commerce/migrations/0001_initial.py`.

See [F1 Installer v6 versioning design review](reports/CATALOG_F1_INSTALLER_V6_VERSIONING_DESIGN_REVIEW_2026-12-07.md). No code/tests/DB operations were performed in this checkpoint. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved; feature flag remains disabled. Next: close and review the v5 predecessor compatibility contract before implementation.


## 10. F1 Installer v6 implementation checkpoint — 2026-12-07

Owner authorization has been given for the separate Installer v6 implementation work package. The isolated branch `f1/installer-v6-implementation` preserves the v5 predecessor package and implements the narrowly scoped migration-0050 compatibility preflight, selected-manifest verification, v6 state transition and no-role-delta constraint. It also adds v6 tests to synthetic and real migrated-schema acceptance commands.

The first implementation run [47793461385](https://github.com/a7367reza/Catalog/actions/runs/47793461385) failed (synthetic: 368 tests, 4 failures/6 errors/1 skipped; real schema: 318 tests, 2 failures/13 errors/16 skipped). The downloaded logs exposed fixture/harness defects; follow-up fixes are recorded in [the implementation checkpoint report](reports/CATALOG_F1_INSTALLER_V6_IMPLEMENTATION_CHECKPOINT_2026-12-07.md). At the time of this historical checkpoint, follow-up run [47798720189](https://github.com/a7367reza/Catalog/actions/runs/47798720189) was still in progress. Its completed result is recorded in §11 below; this pending status is superseded.

The Commerce index rename remains a separate blocker and is not included in the Installer branch. No target DB, role/grant, key, feature flag, deployment or staging/production environment was touched. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved; `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`. **Historical next action (superseded):** review the pending run. See §11 for the completed run result and current integration gate.


## 11. F1 Installer v6 follow-up CI result — 2026-12-07

Run [47798720189](https://github.com/a7367reza/Catalog/actions/runs/47798720189) completed on code SHA `75b36710c6d0619a706407591e0222e065892f23`. Static Installer tests, the synthetic PostgreSQL suite (job `146560877225`), and the real Django-migrated-schema suite (job `146560876701`) passed. The real-schema path completed role setup, Django migrations, CLI install/verify/re-install/verify and Phase 4 integration tests. Artifacts `16050712730` and `16050243255` were uploaded.

The Django job (job `146560877252`) failed before the targeted tests at `manage.py check` because of exactly five Commerce `models.E034` index-name violations. Independent signer, signed-command and Runtime adapter E2E were not completed. The failure is attributable to the separately scoped Commerce index migration, not a demonstrated failure in the passing Installer synthetic/real-schema suites. PR #19 remains Draft and unmerged; its scoped PostgreSQL forward/reverse migration, Django checks, migration-state check and Commerce model tests (2/2) passed. Integration and full F1 acceptance remain pending.

**Current status:** Installer v6 implementation is partially verified; overall F1 is BLOCKED / NOT ACCEPTED. Keep PR #21 Draft. After PR #19 is integrated through normal review, run the complete workflow against the exact resulting SHA and inspect all logs/artifacts. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved; `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`. No target DB or deployment action occurred.

## 12. Commerce prerequisite review status — 2026-12-07

PR #19 is **Ready for review**, open and unmerged. Exact changed-file enumeration confirms `commerce/migrations/0001_initial.py` is untouched. Both targeted PostgreSQL runs 47786600086 and 47786977943 passed; run 47786977943 includes explicit reverse/forward index-name verification. This does not authorize merging or target-database migration. PR #21 remains Draft and overall F1 acceptance remains BLOCKED / NOT ACCEPTED pending reviewed integration and full exact-SHA acceptance.


## Commerce PR #19 merged and integrated into Installer branch — 2026-12-07

The repository owner explicitly authorized the merge. Commerce PR [#19](https://github.com/a7367reza/Catalog/pull/19) was successfully squash-merged into `main` as commit `5a6ccd019de8115b7799a325c15b81fc1606a818`. It is CLOSED / MERGED. The five-index reversible migration, model state, focused tests, and PostgreSQL workflow correction have now also been integrated into `f1/installer-v6-implementation` as a separate sequence of commits; no direct changes were made to `main` after the PR merge.

Integrated files:
- `.github/catalog-test-trigger.txt`
- `.github/workflows/catalog-postgres-tests.yml`
- `commerce/models.py`
- `commerce/migrations/0004_rename_overlength_indexes.py`
- `commerce/tests.py`

The transfer preserves the PR implementation: five shortened index names, reversible Commerce 0004 RenameIndex operations, model metadata assertions, and CI verification of reverse-to-0003 / forward-to-0004. `commerce/migrations/0001_initial.py` remains unchanged. The workflow no longer suppresses the five `models.E034` errors and verifies old/new index names in disposable PostgreSQL.

The Commerce evidence remains scoped to runs [47786600086](https://github.com/a7367reza/Catalog/actions/runs/47786600086) and [47786977943](https://github.com/a7367reza/Catalog/actions/runs/47786977943), both successful on their recorded PR commits; the full Catalog/Measurement regression was skipped. **No new tests have yet been run on the combined Installer branch.** The next mandatory step is a full F1 workflow on the exact combined branch SHA, including static, synthetic PostgreSQL, real migrated-schema, Django, signer, signed-command and Runtime adapter coverage, with logs/artifacts reviewed.

Installer PR [#21](https://github.com/a7367reza/Catalog/pull/21) remains OPEN / DRAFT / NOT MERGED. Do not merge it until exact-SHA integrated acceptance passes. `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`; no target database, staging/production environment, role/grant, key or deployment was touched. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved.


## 2026-12-07 — Current repository state reconciliation

- Official repository/default branch: `a7367reza/Catalog` / `main`.
- Current working branch: `f1/installer-v6-implementation`.
- PR #21: OPEN / DRAFT / NOT MERGED; current pre-documentation head `395c3c2036745c6c8a8977394f536ee854774205`; base main `5a6ccd019de8115b7799a325c15b81fc1606a818`.
- F1 integrated acceptance: workflow [47805569218](https://github.com/a7367reza/Catalog/actions/runs/47805569218) SUCCESS; all three jobs PASS on tested code SHA `31435d741c205c68a2c12af369c26033e4314220`. The compare to the branch head shows only workflow/documentation changes after that tested source snapshot.
- F1 Installer v6 + Commerce is CI-accepted at that scope only. No staging/production or target DB qualification is implied.
- Catalog C8.1: OPEN / BLOCKING — NO-GO. C8.2 blocked. C8.3 and C9 remain incomplete. DQ-10 unresolved.
- Remaining C8.1 work: per-object Runtime table/column capability, ordinary `SELECT FOR UPDATE` privilege compatibility, 49 sequence consumer/privilege classification, 93 routine/PUBLIC EXECUTE disposition, trigger-dependent writes, and actual transaction-path/commit-time wait analysis for deferred FKs and partial unique indexes.
- `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`; no target DB, role/grant, key, deployment or production state was touched.
- This checkpoint is GitHub API-only. No local Working Tree was inspected and no tests/workflows were run for the documentation update.

Next action: read-only Runtime capability / sequence / routine matrix reconciliation as defined in [the C8.1 checkpoint](reports/CATALOG_C8_1_RUNTIME_CAPABILITY_RECONCILIATION_CHECKPOINT_2026-12-07.md).

## 2026-12-07 — C8.1 sequence / routine reconciliation checkpoint

- Current working branch: f1/installer-v6-implementation.
- PR #21 remains OPEN / DRAFT / NOT MERGED; latest branch head before this documentation batch: 09453901ba7930326064b384654aee3c471c4b48; base main remains 5a6ccd019de8115b7799a325c15b81fc1606a818.
- Exact post-0050 inventory includes 49 Catalog/Measurement identity sequences. All 49 owner table/columns and source-observed insert consumers are now recorded in [the sequence CSV](reports/data/CATALOG_C8_1_SEQUENCE_CONSUMER_RECONCILIATION_2026-12-07.csv).
- The sequence consumer map is not a grant decision. Disposable inventory: Runtime/Migrator/Verifier 0/49 direct sequence privileges; Owner 49/49. The Installer separately grants USAGE to the dedicated initial-history writer on the ProductCategoryAssignment sequence.
- Five non-trigger-attached functions were reviewed: three trigger helpers and two residual trigger functions after replacement/table removal. All 93 routines were observed with effective PUBLIC EXECUTE through NULL proacl; no ACL was changed.
- Current F1 Installer v6 + Commerce workflow [47805569218](https://github.com/a7367reza/Catalog/actions/runs/47805569218) passed all three jobs on tested source SHA 31435d741c205c68a2c12af369c26033e4314220. This proves the tested signed Product-create path only, not general Runtime ORM workflows.
- F-01 remains an unresolved trust-boundary conflict (Runtime-callable signed API vs separate Governance executor). DQ-10 remains unresolved; the reviewed docs/decisions/ directory has no dedicated DQ-10 record, and the two identifiers must not be conflated.
- C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; C8.3/C9 incomplete. CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0.
- No tests/workflows were run for this documentation/source reconciliation. No code, SQL, migration, DB, role/grant, ACL, key or deployment changed.

Next: finish operation-to-column / lock-target mapping and present the F-01/DQ-10 decision alternatives for owner review. See [the sequence/routine report](reports/CATALOG_C8_1_RUNTIME_SEQUENCE_ROUTINE_RECONCILIATION_2026-12-07.md).


## 2026-12-07 — ORM row-lock callsite inventory

- Static source scan found 73 Django select_for_update() callsites across 12 Catalog/Measurement service modules; exact rows are in [the CSV](reports/data/CATALOG_C8_1_ORM_SELECT_FOR_UPDATE_CALLSITE_MAP_2026-12-07.csv), analysis in [the report](reports/CATALOG_C8_1_ORM_ROW_LOCK_CALLSITE_INVENTORY_2026-12-07.md).
- This proves the row-lock dependency is distributed across normal domain services, not isolated to Product Create. It does not complete the lock graph: dynamic model families, joined relations, trigger/raw SQL locks and cross-app MediaAsset/MediaDerivative remain open.
- Every actual relation targeted by SELECT FOR UPDATE needs UPDATE privilege; the current F1 verifier's narrow column UPDATE grants are isolated to its NOLOGIN operation and do not grant Runtime ORM compatibility.
- No tests ran; no code, grants, roles, SQL or database changed. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked.


## 2026-12-07 — C8.1 lock-target expansion

- Added [C8.1 Lock-Target Expansion Checkpoint](reports/CATALOG_C8_1_LOCK_TARGET_EXPANSION_CHECKPOINT_2026-12-07.md).
- Expanded the 73-callsite inventory with concrete typed AttributeValue/owner families, dynamic publication/authorization targets, cross-app MediaAsset/MediaDerivative locks, Catalog trigger SQL (0038–0050), Measurement revision trigger locks/writes, and Installer SECURITY DEFINER lock routines.
- Ordinary media service locks reach MediaAsset and MediaDerivative, outside the 49 Catalog/Measurement table inventory. Category Transfer, GTIN and typed AttributeValue triggers have additional invoker-context lock targets; Measurement revision triggers update MeasurementUnit state.
- This remains source evidence, not a complete SQL lock graph or grant plan. Caller-specific privileges, default-query joined-row SQL capture, Commerce inbound writers and negative direct-DML proof remain open.
- No tests/workflows ran. No application code, migrations, Installer SQL, roles, grants, ACLs, keys, feature flags, target databases or deployments changed.
- C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10/F-01 unresolved; PR #21 OPEN / DRAFT / NOT MERGED; `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`.


## 2026-12-07 — Dynamic registries and Commerce inbound FK evidence

- Added [C8.1 Dynamic Registry and Commerce FK Expansion](reports/CATALOG_C8_1_DYNAMIC_REGISTRY_COMMERCE_FK_EXPANSION_2026-12-07.md).
- Source-level closed registries: Publication has nine concrete revision targets; ProductRelationship has three typed endpoint levels; Authorization scope-target lock helper has an explicit supported target allowlist.
- Commerce adds inbound FK dependencies into Catalog: StoreProduct → ProductVariant and CommercialPackage → VariantPackage, both PROTECT. Treat as FK integrity/key-share wait edges, not as explicit Commerce ORM `select_for_update()` calls. CommercialPackage same-variant validation is model-level `full_clean()`; concurrency safety remains unproven. Inventory remains deferred.
- PR #21 is intentionally not merged yet: current Draft head has zero check runs/status contexts and no review records; passing integrated CI is on tested source SHA, not exact current head. Owner delegated merge timing; merge after exact-head CI/review, not before.
- No tests/workflows ran for this source/documentation checkpoint. No code, SQL, roles, grants, ACLs, keys, flags, target DB or deployment changed. C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked.


### Commerce writer-path clarification

- Commerce admin registers StoreProduct, StoreOffer, CommercialPackage, Inventory and InventoryMovement; no dedicated Commerce service module was found. Current Commerce tests do not test FK concurrency or the CommercialPackage same-variant race.
- Storefront `add_product/product_edit` use a distinct legacy `stores.models.Product`, not Commerce StoreProduct or Catalog Product. Do not conflate these product tables.
- Commerce admin/model write paths and any external callsites remain to be exercised under the exact intended principal. No new privilege or architecture conclusion.


## 2026-12-07 — DQ-10-B decision authority correction

The current consolidated decision register explicitly records **DQ-10-B — APPROVED (2026-11-22)**. The approved direction is typed operation/table-specific SECURITY DEFINER lock coordinators plus signed write operations, fixed safe search_path, non-login verifier ownership, in-transaction locks, post-lock revalidation, exact Runtime EXECUTE grants, and verifier-owned trigger-maintained writes. Broad table UPDATE grants are not an acceptable workaround for ordinary ORM select_for_update().

This corrects earlier state entries describing DQ-10 as unresolved or claiming no canonical record exists. DQ-10-B is distinct from F-01; where older F-01 candidate alternatives conflict, the approved DQ-10-B decision governs. Remaining F-01 work is implementation reconciliation only.

C8.1 remains OPEN / BLOCKING — NO-GO: the architecture is approved, but complete per-operation coordinator coverage, trigger migration, exact role/ACL proof, positive Runtime workflows, negative direct-DML tests, global wait graph and verifier acceptance remain outstanding. C8.2 remains blocked. No security grants, database, feature flag, key or deployment changed. See [DQ-10-B authority reconciliation](reports/CATALOG_C8_1_DQ10_B_AUTHORITY_RECONCILIATION_2026-12-07.md).


## 2026-12-07 — C8.1 operation coverage reconciliation

The 73 ORM lock callsites have been reconciled into 12 logical operation families in [the Operation-to-Coordinator Coverage Matrix](reports/CATALOG_C8_1_OPERATION_COORDINATOR_COVERAGE_MATRIX_2026-12-07.md). Only the fixed signed Product Create entrypoint is currently evidenced as a Runtime operation. The other Catalog/Measurement service families have no evidenced fixed signed coordinator coverage in the reviewed Installer source. Trigger side effects, cross-app Media locks, Commerce deferred FK writers and commit-time waits remain part of C8.1.

This is a coverage inventory, not a claim that 12 SQL functions should be created one-for-one. Each operation needs typed inputs, fixed lock order, Actor/scope revalidation, exact mutation, Audit/Outbox atomicity, verifier ownership and exact EXECUTE grants under approved DQ-10-B. No broad UPDATE grants or target DB changes were made. No tests ran for this documentation-only pass. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.


## 2026-12-07 — Typed AUTH / Revision / Publication contract checkpoint

- Added [C8.1 Typed Operation Contract Freeze — AUTH, Scope, Revision and Publication](reports/CATALOG_C8_1_TYPED_OPERATION_CONTRACTS_AUTH_REVISION_PUBLICATION_2026-12-07.md).
- Source-decomposed Scope create, Role grant/revoke, internal authorization checks, 12 Revision mutations, and Publication Group create/publish. Recorded typed inputs, Actor/scope, observed lock order, post-lock validation, mutation, Audit calls and acceptance gaps.
- Material findings: grant/revoke Assignment lock-order mismatch needs resolution; Scope authority/missing-row races need concurrent proof; Revision operations have non-uniform identity/revision/MeasurementUnit lock sequences; explicit Audit/Outbox semantics are not uniform; Publication pointer/trigger ownership remains unproven.
- Live GitHub baseline at review: main `5a6ccd019de8115b7799a325c15b81fc1606a818`; PR #21 head `26f73a2ab4814ed6b9212c5cd9390256b252fbd7`. PR body contained stale earlier HEAD metadata. At the inspected head there were no pull_request workflow runs, combined status contexts or review records. PR remains OPEN / DRAFT / NOT MERGED.
- No generated SQL capture or tests ran. Documentation-only; no application code, migration, Installer SQL, role, grant, ACL, key, feature flag, target DB or deployment changed. `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`. C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked.


### Audit / Outbox evidence refinement — 2026-12-07

Follow-up source inspection verified that `record_catalog_event` is `transaction.atomic` and creates/reuses both immutable Audit and idempotent Outbox rows. Scope create, Role grant/revoke and Publication Group create/publish call it. The remaining gap is missing/non-uniform explicit event calls in Revision creation and proof that the DB write path is compatible with the verifier-owned boundary. The typed-contract report was corrected; no tests or code changes were made.


## 2026-12-07 — AUTH / Scope lock-graph evidence refinement

- Added [C8.1 AUTH / Scope Lock-Graph Reconciliation and SQL Capture](reports/CATALOG_C8_1_AUTH_SCOPE_LOCK_GRAPH_RECONCILIATION_2026-12-07.md).
- Corrected the prior characterization of Grant-vs-Revoke ordering: both paths lock target Scope first; differing Assignment lock sets alone do not prove a deadlock. Grant target is grantee-owned; authority row is grantor-owned. Cross-scope authority revocation revalidation remains unproven for Grant.
- Existing PostgreSQL two-connection tests cover Scope identity prefix, authority revoke vs Scope lookup, concurrent same-target Scope creation, unique-index waits, batch permission ordering, and the Revoke historical deadlock schedule. Most are not in the current F1 workflow's explicit Django test command.
- Added test-only `CatalogAuthorizationGeneratedSqlTests` for actual joined-query SQL capture and Assignment-only `FOR UPDATE OF` assertions. Tests are not executed and not yet wired into current CI selection.
- Grantee `is_active` is checked before lock acquisition in Grant and is not explicitly locked; Actor/grantee active-state linearization needs a decision/test.
- No tests or live SQL capture ran. No application behavior, migration, Installer SQL, role, grant, ACL, key, feature flag, target DB or deployment changed. `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`. C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked.
## 2026-12-07 — Authorization / Scope PostgreSQL CI coverage

- Expanded `.github/workflows/f1-provisioning-installer.yml` Django test selection to run generated-SQL lock-target assertions plus Batch Permission, Scope Assignment, Attribute Scope, and Revoke lock-order suites.
- Exact run [47826406190](https://github.com/a7367reza/Catalog/actions/runs/47826406190) targets commit `aa895b0b4c8800d2e71a280606e8250cc8cdd46c`; status was still in progress at report time. Do not treat this as a test PASS until all jobs and the Django log are inspected.
- Added [C8.1 Authorization / Scope PostgreSQL CI coverage checkpoint](reports/CATALOG_C8_1_AUTH_SCOPE_POSTGRES_CI_COVERAGE_2026-12-07.md).
- Next: test Grant-vs-cross-Scope-authority-Revoke in both linearization orders; define grantee active-state semantics without assuming a User row-lock contract.
- No runtime source, migrations, Installer SQL, role/grant/ACL, key, target DB, feature flag or deployment changed. `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`. C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked.
## 2026-12-07 — PostgreSQL CI failure and correction

- Diagnosed first expanded run [47826406190](https://github.com/a7367reza/Catalog/actions/runs/47826406190): synthetic and real-migrated Installer jobs PASS; Django job failed only because the new SQL-capture fixture referenced undefined `CatalogScopeType`. 44 other selected Django tests passed. The later signer and adapter E2E steps were skipped after the job failure.
- Fixed the fixture in `catalog/test_governance.py` to use `"GLOBAL"`; fixed F1 push path filter to include governance tests and authorization service changes.
- Reran failed Django job (attempt 2, job ID `146667949477`) and queued full run [47830617995](https://github.com/a7367reza/Catalog/actions/runs/47830617995) on HEAD `96ae974643954feb6d53085c72604d16f336fc6d`. Outcomes were pending/running at checkpoint time.
- Report: [C8.1 PostgreSQL CI failure diagnosis](reports/CATALOG_C8_1_POSTGRES_CI_FAILURE_DIAGNOSIS_2026-12-07.md).
- C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked. No runtime/security/database/deployment behavior changed.


## 2026-12-07 — Cross-Scope authorization concurrency tests

- Corrected the SQL-capture fixture fully: both scope types now use the established "GLOBAL" and "CATEGORY" literals; no CatalogScopeType references remain in catalog/test_governance.py.
- Added two PostgreSQL two-connection tests for both Grant-vs-Global-Admin-authority-Revoke linearization orders. They assert real row-lock waiting, post-wait authorization behavior, Assignment state, and transactional Audit/Outbox effects.
- Source commit: 63e4c123bb6dfbe8db6ed58d81aaa2cffef36f10.
- Exact-SHA workflow [47832042085](https://github.com/a7367reza/Catalog/actions/runs/47832042085) was PENDING at last poll. No execution PASS is claimed. Run 47826406190 attempt 2 failed at the remaining CATEGORY fixture enum reference; both Installer jobs passed and 44 selected Django tests passed. Run 47830617995 is on an earlier SHA; run 47831884758 was cancelled after a newer push.
- No runtime code, migration, Installer SQL/manifest, role/grant/ACL, key, target DB, feature flag or deployment changed. CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0.
- Grantee is_active semantics remain an open decision pending User lifecycle writer/lock-order review. C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked.


## 2026-12-07 — User active-state lifecycle source audit

The User model has only a plain is_active BooleanField and no custom lifecycle method. UserAdmin updates it via the inherited Django admin save path; make_superuser explicitly reactivates it without an explicit row lock. UserManager exposes no active-state mutation API. Catalog bootstrap_catalog_admin locks User only for its own bootstrap check. No reviewed profile/authentication view mutates is_active. Thus no coordinated User lifecycle lock protocol or safe lock order is established.

Grant's grantee is_active check remains pre-lock and is not revalidated. This is an OPEN contract question, not an approved request-start guarantee or a proven race-safe lifecycle. No User lock or runtime change was made.

The two cross-Scope Grant/Revoke schedules are implemented but await PostgreSQL CI. Workflow [47832412144](https://github.com/a7367reza/Catalog/actions/runs/47832412144) targets trigger commit 3775c29f9b233e8d871c54f8b9b8688e1e4491e6 and was PENDING at latest poll. No PASS is claimed. C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked.


## 2026-12-07 — Exact CI validation of cross-Scope Grant/Revoke

Full workflow [47832412144](https://github.com/a7367reza/Catalog/actions/runs/47832412144) completed SUCCESS on SHA 3775c29f9b233e8d871c54f8b9b8688e1e4491e6, including source/test commit 63e4c123bb6dfbe8db6ed58d81aaa2cffef36f10. All three jobs passed:
- Django/PostgreSQL selected authorization + signed Product Create suite: 48 tests, OK; both cross-Scope Grant/Revoke ordering tests passed.
- Real-schema Django adapter E2E: 2 tests, OK.
- Installer on real Django-migrated schema: 318 tests; job SUCCESS.
- Installer on synthetic schema: 368 tests; job SUCCESS.

Subsequent branch commits through pre-doc-update HEAD 58ab9afc91db601384bf61e88f37ba502e3787ab were documentation/PR metadata only, so the tested source is the current source. The execution gap for the two cross-Scope tests is closed. Grantee is_active semantics remain an OPEN contract decision pending a coordinated User lifecycle/lock-order design. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked. No runtime, migration, Installer SQL/manifest, role/grant/ACL, key, target DB, feature flag or deployment change; CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0.


## 2026-12-07 — Audit / Outbox contract checkpoint

The C8.1 Audit/Outbox boundary was reconciled against current branch source and approved DQ-10-B. See [C8.1 Audit / Outbox Typed Coordinator Contract Reconciliation](reports/CATALOG_C8_1_AUDIT_OUTBOX_TYPED_COORDINATOR_CONTRACT_2026-12-07.md).

The existing `record_catalog_event` helper atomically creates/reuses an immutable Audit row and idempotent Outbox row with one event UUID, and validates closed action/event/payload contracts plus persisted-row semantics. It remains a Django service helper, not a verifier-owned Runtime trust boundary. Revision-create event coverage remains non-uniform/missing. No dedicated Outbox dispatcher/worker was found; delivery claim/lease/retry and worker privileges remain undefined and unauthorized.

No tests/workflows were run in this documentation-only checkpoint. No code, SQL, migration, role, grant, ACL, key, feature flag, target database or deployment changed. `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`.

**Current gate:** C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked. **Next:** complete per-operation event coverage across remaining domain mutations, preserving DQ-10-B and existing domain lock prefixes.

 
## 2026-12-07 — Domain mutation Audit / Outbox coverage checkpoint

Added [C8.1 Domain Mutation Audit / Outbox Coverage Matrix](reports/CATALOG_C8_1_DOMAIN_MUTATION_AUDIT_OUTBOX_COVERAGE_2026-12-07.md). Source-level review mapped mutation callsites to `EVENT_SPECS`. Existing callsites cover Review transitions, lifecycle submission/application, publication group/revision publication, and Media Usage add/remove. Category Transfer has registry-only event specs but no workflow service. Attribute Value, Relationship, Variant Package and most draft construction operations lack event callsites/specs. Media ingestion/rights review lack explicit events. Signed Product Create's adapter calls the SQL consume API directly; its SQL ledger/audit-equivalent behavior remains unclassified.

No explicit owner-approved policy defining the audit boundary for draft construction and Attribute Value mutations was found in the decision register. No event expansion should be made until this is resolved. No tests/workflows run; no code, SQL, migration, privilege, key, feature flag, target DB or deployment changed.

**Current gate:** C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked. **Next:** resolve audit-boundary policy and classify Product Create's SQL evidence before finalizing additional event contracts.


## 2026-12-07 — Signed Product Create SQL audit/outcome classification

The current Installer v6 signed Product Create path writes three linked append-only records — command, nonce and successful outcome — in the same caller transaction. The deferred completeness trigger prevents a command row from committing without both its nonce and outcome. Runtime receives only EXECUTE on `catalog_security.consume_signed_command`; it has no direct ledger table/API privileges. The verifier and command-ledger NOLOGIN principals remain separate, and the Product INITIAL Category history row is written through its separately constrained Installer-managed trigger identity.

This is strong security-command audit evidence for successful execution, but it is not a Catalog domain Audit/Outbox event: there is no Catalog Audit row, Outbox row, Product-created event contract, or delivery worker on this path. The signed payload is only a correlation UUID, with the Category target represented separately. Failed/aborted attempts do not leave committed command-ledger records. See [the reconciliation report](reports/CATALOG_C8_1_SIGNED_PRODUCT_CREATE_SQL_AUDIT_OUTCOME_RECONCILIATION_2026-12-07.md).

The relevant PostgreSQL 18 Actions run [47832412144](https://github.com/a7367reza/Catalog/actions/runs/47832412144) passed all three jobs on tested code SHA `3775c29f9b233e8d871c54f8b9b8688e1e4491e6`; the compare to current HEAD `38b0aa816ff82ef8f9b59891d2ed4f87e6b1d979` contains documentation-only changes. No tests were run in this documentation pass. No code, SQL, migration, role/grant/ACL, key, flag, target DB or deployment changed. `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`.

**Current gate:** Signed Product Create SQL classification DONE; draft/value audit-boundary policy OPEN; C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked. The next technical acceptance work remains the per-object Runtime capability/ACL matrix, trigger-dependent writes, complete lock closure and global wait graph.


## 2026-12-07 — Runtime effective ACL verifier coverage gap

A current-source review of Installer v6 found that the manifest compares explicit non-owner ACL grants to `pinmarket_runtime` and checks PinMarket role memberships, but its effective negative checks are object-specific. The manifest's `domain_tables` covers eight relations, not all 49 Catalog/Measurement tables; `900_verify.sql` has no sequence denied-kind using `has_sequence_privilege`; and it does not globally enumerate public Catalog/Measurement routine EXECUTE or default PUBLIC ACL drift.

The disposable post-0050 PostgreSQL capture reports Runtime 0/49 effective table privileges and 0/49 effective sequence privileges, but 93/93 routine EXECUTE via default PUBLIC behavior. This is not evidence of broad table DML in that capture; it is proof that direct ACL census and effective privilege closure are different checks. The real-schema Product Create negative tests cover selected Product/authority/ledger objects, not all 49 tables, 49 sequences and 93 routines.

Three scalar routines are nested helpers called by invoker-security triggers and require careful EXECUTE treatment; two residual routines are orphaned legacy trigger functions with reverse-migration concerns. Do not blanket-revoke PUBLIC EXECUTE until those dependencies are proven. See [the full verifier-gap report](reports/CATALOG_C8_1_RUNTIME_EFFECTIVE_PRIVILEGE_VERIFIER_GAP_2026-12-07.md).

No code, SQL, manifest, test, role, grant, ACL, key, flag, database or deployment changed; no tests were run in this source-only pass. `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`.

**Current gate:** C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked. **Next:** implement manifest-driven effective table/sequence/routine privilege verification and PUBLIC/default-ACL drift tests without applying privilege changes.
