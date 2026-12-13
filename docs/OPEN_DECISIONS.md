# PinMarket Product Catalog — Open Decisions and Gates

**Purpose:** One concise register of unresolved decisions, acceptance gates, dependencies, and deferred work. Detailed evidence and acceptance criteria remain in the linked specialist documents.

## 1. Active blocking gate — C8.1

**OPEN / BLOCKING — NO-GO**

C8.1 (global lock graph, Runtime privilege boundary, and verifier safety) is not accepted. **C8.2 Category Transfer adapter/service implementation must not start until C8.1 is formally accepted.**

Remaining evidence/work:
1. Complete the source-level transaction-path matrix for all 11 FK SCCs, then reconcile every FK constraint/column and deferred constraint-trigger/key-share timing; include both inbound Commerce-to-Catalog foreign keys. SCC membership is not deadlock evidence.
2. Reconcile remaining unique/partial-index, trigger, and sequence waits without repeating already-passing schedules.
3. Freeze per-object Runtime DML/DDL/EXECUTE dispositions, including the PUBLIC EXECUTE routine surface.

**Owner decision recorded 2026-12-08 (final, no re-approval needed):** the normal verifier is fail-closed; open Runtime effective access keeps C8.1 `OPEN / BLOCKING — NO-GO` (CLI `verify` exits 4); the table/sequence DML policy and the routine EXECUTE policy are separate; the helper design must be compatible with DQ-10-B; orphans are not removed without reverse-migration and restore evidence; Installer v6 is extended in place.

**Open decisions that remain (none is taken here):**
1. The owner-approved Installer-managed ACL change that closes the 87 trigger-function and 2 orphan-function findings (functionally safe to close; six are also pinned by the function-ACL census, which must change in the same reviewed change).
2. The DQ-10-B coordinator inventory and per-operation EXECUTE surface, including the helper ACL (no PUBLIC / Runtime EXECUTE; EXECUTE for coordinator owners) — applicable only after the coordinators replace the legacy Runtime DML path.
3. The approved Runtime procedure `staging/provision_runtime_v1.sql` grants `SELECT` on 6 in-scope tables (measured: 98 findings, exit 4): decide how it is reconciled with the table policy.
4. Orphan fate: removal needs reverse-migration and restore evidence that does not exist.
**DQ-10-B reconciliation:** DQ-10-B is APPROVED (2026-11-22) in `docs/decisions/CATALOG_COMMERCE_DECISION_REGISTER.md` ([authority reconciliation](reports/CATALOG_C8_1_DQ10_B_AUTHORITY_RECONCILIATION_2026-12-07.md)). Earlier entries that say "DQ-10 unresolved" are superseded for the architecture selection only; coordinators, per-operation EXECUTE surface and workflow proof remain open, so approval does not close C8.1.
4. Complete the actual-schema fixed verifier contract and prerequisites: operation 1, signed Scope operations 4/5, signer/Actor binding, replay/atomicity/rollback, and owner/migrator-only bootstrap.
5. Prove denied direct DML and successful ordinary application workflows under the intended actual non-owner Runtime identity.
6. Reconcile current ORM row-lock targets with the Runtime design; a SELECT-only principal cannot execute current `select_for_update()` paths, while broad UPDATE grants remain prohibited absent explicit approval.
7. Reconcile invoker-security trigger writes for Product initial Category history, Category Transfer decision aggregation, and MeasurementUnit revision counter/current-pointer updates.
8. Trace all Commerce writer callsites, map all 45 partial-unique predicates to exact service/test/run evidence, and reconcile the 49 source-mapped sequence consumers and per-operation privilege requirements before proposing any new COMMIT/ROLLBACK schedule.

Authoritative evidence:
- [C8.1 final gate disposition](reports/CATALOG_C8_1_FINAL_GATE_DISPOSITION_2026-12-05.md)
- [Post-0050 evidence reconciliation](reports/CATALOG_C8_1_POST_0050_EVIDENCE_2026-12-06.md)
- [Post-0050 lock-graph inventory](reports/CATALOG_C8_1_POST_0050_LOCK_GRAPH_INVENTORY_2026-12-06.md)
- [Lock-order reconciliation plan](design/CATALOG_LOCK_ORDER_RECONCILIATION_PLAN_V1.md)
- [Schedule coverage matrix](reports/CATALOG_LOCK_ORDER_SCHEDULE_COVERAGE_2026-12-05.md)
- [C8.1 Runtime / lock-path source reconciliation (2026-12-07)](reports/CATALOG_C8_1_RUNTIME_LOCK_PRIVILEGE_SOURCE_RECONCILIATION_2026-12-07.md)
- [C8.1 FK / transaction-path matrix (2026-12-07)](reports/CATALOG_C8_1_FK_TRANSACTION_PATH_MATRIX_2026-12-07.md)

## 2. C8.2 — blocked

Category Transfer application integration (SUBMIT/DECIDE/REJECT/STALE/APPLY) remains blocked by C8.1 and the signed verifier/Scope/bootstrap prerequisites. The existing synthetic proof is not a substitute for actual Django schema and Runtime-login acceptance. Do not implement an ORM fallback or a second Audit/Outbox append.

## 3. F1 Stage 8 B9 — Phase B not closed

The B9 architecture baseline is approved, but Phase B implementation-level design is not closed. PB-01/PB-03/PB-07 cross-contract gaps, AR-01…AR-06 adversarial findings, trust/bootstrap, lease/replay, least-privilege database capabilities, lock-order integration, and failure/failover evidence remain open. Phases C–J have not started and require their own gates.

Authoritative contracts and evidence:
- [B9 final execution-readiness and acceptance package](design/F1_STAGE8_B9_FINAL_EXECUTION_READINESS_AND_ACCEPTANCE_PACKAGE.md)
- [B9 Phase B implementation-level design](design/F1_STAGE8_B9_PHASE_B_IMPLEMENTATION_LEVEL_DESIGN.md)
- [B9 Phase B cross-contract reconciliation](design/F1_STAGE8_B9_PHASE_B_CROSS_CONTRACT_RECONCILIATION_v1.md)
- [B9 Phase B review findings](design/F1_STAGE8_B9_PHASE_B_DESIGN_REVIEW_FINDINGS_v1.md)

## 4. Wholesale / B2B party and offer design — OPEN

The shared Retail/Wholesale requirement is approved, but authoritative seller/buyer identity, typed party references, wholesale offer aggregate, pricing terms, and its relationship to StoreProduct/StoreOffer remain detailed-design decisions. Do not implement a generic wholesale model before these are resolved.

See [Project Architecture](PROJECT_ARCHITECTURE.md), [Decision Register](decisions/CATALOG_COMMERCE_DECISION_REGISTER.md), and [Dependency Contract](design/CATALOG_COMMERCE_DEPENDENCY_CONTRACT_v1.md).

## 5. Deferred work — not authorized by the current Catalog gate

- **Inventory implementation:** target ownership is approved by DM-117, but detailed schema, data-preservation/migration plan, transaction contracts, and a separate implementation gate remain. Do not start it in parallel with current Catalog completion.
- **Stores / Cart / Orders / Logistics integration:** deferred to controlled integration; preserve existing canonical implementations and protected source boundaries. The historical main-branch reconciliation records the prospective delivery boundary, confirmed post-dispatch stock-restoration blocker, and Stores source-contract gaps; none is an authorization to begin integration. See [Product–Logistics reconciliation](reports/PRODUCT_LOGISTICS_MAIN_BRANCH_RECONCILIATION_2026-11-30.md).
- **C9 Catalog acceptance and Commerce integration:** follow only after the current C8 critical gates close.
- **F1 rollout and production operations:** feature flag, production provisioning, migrations, roles/grants, key/secret operations, deployment, and restore remain separately gated. No approval is implied by documentation or CI evidence.

## 6. Closing an item

Close an item only when its own acceptance criteria and evidence are met and the authoritative source is updated. Update this register, PROJECT_STATE.md, and PRODUCT_ROADMAP.md in the same documentation batch. Do not convert a proposal, synthetic proof, or focused test into broader acceptance than it demonstrates.


## 1.1 C8.1 bounded Commerce writer / sequence audit — 2026-12-07

Confirmed: `commerce/admin.py` registers `StoreProduct` and `CommercialPackage`; these are concrete Django Admin write surfaces for the two inbound Commerce→Catalog FK columns. `CommercialPackage.save()` performs `full_clean()` before persistence. Correction: `stores.views.add_product` writes the distinct `stores.Product` model and is not a writer for `commerce_storeproduct.product_variant_id`.

Still OPEN: repository-wide writer closure (including generic/admin, raw SQL, fixtures and external callers), actual Admin transaction/lock prefix, exact 49 post-0050 sequence names/owners/consumers/privileges, all 171 FK constraint/column mappings, and exact 45 partial-index predicate-to-test/run mapping. The raw post-0050 sequence rows were not available in the reviewed docs; no sequence names or dispositions are inferred. See [bounded source audit](reports/CATALOG_C8_1_COMMERCE_WRITER_SEQUENCE_SOURCE_AUDIT_2026-12-07.md).

No tests/workflows or database access occurred. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked. This is evidence refinement only, not architecture approval.


## 1.2 Current-repository schema inventory execution — 2026-12-07

A push-triggered run of the active current-repository inventory workflow is in progress on an isolated branch: [run 47700786121](https://github.com/a7367reza/Catalog/actions/runs/47700786121). The checkpoint was taken during disposable PostgreSQL service initialization; no artifact or result was yet available. The old artifact in `reza-7367/pinmarket-product` is legacy evidence and is not treated as a current-repository artifact.

**Open until artifact verification:** exact 49-sequence rows and ownership, exact 171-FK constraint/column rows, and corresponding privilege/consumer mapping. Do not assert results before the artifact is successfully downloaded and parsed. See [run checkpoint](reports/CATALOG_C8_1_POST_0050_INVENTORY_RUN_CHECKPOINT_2026-12-07.md).

## 1.3 Current-repository inventory workflow failure — 2026-12-07

Run [47700786121](https://github.com/a7367reza/Catalog/actions/runs/47700786121) failed at the Runtime capture because the workflow references absent file `devtools/postgres_privilege_proof/inspect_actual_schema.sql`. The disposable PostgreSQL service, principal/database setup, dependency installation and migration bootstrap succeeded; subsequent identity captures and artifact upload were skipped. README and `run.sh` also reference this missing file.

**Open blocker:** create and review the read-only inventory SQL, preserving the four identity captures and exact Catalog/Measurement vs whole-public-schema scope; then rerun in a disposable branch. No inventory facts are claimed from this failed run. See [failure analysis](reports/CATALOG_C8_1_POST_0050_INVENTORY_RUN_FAILURE_2026-12-07.md).
## 1.4 Inventory SQL repair — retry pending

The missing `inspect_actual_schema.sql` was added in PR #7 and merged to main. Retry run [47701464534](https://github.com/a7367reza/Catalog/actions/runs/47701464534) is in progress. Until the four identity captures and artifact upload succeed, exact 49-sequence/171-FK maps remain open and no inventory result is claimed. See [repair checkpoint](reports/CATALOG_C8_1_INVENTORY_QUERY_REPAIR_CHECKPOINT_2026-12-07.md).
## 1.5 Post-0050 inventory evidence — 2026-12-07

Current-repository disposable inventory run [47701464534](https://github.com/a7367reza/Catalog/actions/runs/47701464534) passed all four identity captures and uploaded artifact 16009387090. The exact filtered object counts, 49 sequence ownership map, 45 partial unique predicates, and privilege matrix are recorded in [C8.1 exact post-0050 inventory](reports/CATALOG_C8_1_POST_0050_EXACT_OBJECT_INVENTORY_2026-12-07.md).

Confirmed: all 216 public FKs are validated DEFERRABLE INITIALLY DEFERRED and NO ACTION; 171 originate from Catalog/Measurement, plus two Commerce→Catalog inbound edges. Runtime/Migrator have no effective table or sequence privileges; Owner has all; Verifier has none. All 93 Catalog/Measurement routines remain effectively EXECUTE by PUBLIC for all identities.

Still OPEN: durable row-by-row 171 FK map; per-index writer and test/run trace for 45 partial predicates; direct-call classification of five routines not attached to non-internal triggers; deferred/trigger/unique wait graph closure; Runtime `select_for_update()` privilege model; fixed verifier contract and signed acceptance. No architecture choice is approved.

## 1.6 C8.1 durable FK source map — 2026-12-07

The 171 exact Catalog/Measurement-source FK rows from artifact 16009387090 are now persisted in [the compressed FK source map](reports/data/CATALOG_C8_1_FK_SOURCE_MAP_2026-12-07.csv.gz), with SHA-256 `e618a462b1fc3c40c340d3d9340daf8854f9a4d15890dffc64c1131fe3a013d9`. This closes the row-level extraction task, not transaction-path acceptance. Remaining: 45 partial-index writer/test mapping, trigger/deferred wait proof, five unattached routine classification, Runtime privilege/row-lock model, verifier safety and DQ-10. C8.1 stays OPEN / BLOCKING — NO-GO; C8.2 stays blocked. No architecture/security decision is inferred.


## 1.7 C8.1 partial unique index writer/test map — 2026-12-07

A first-pass source-level reconciliation now represents all 45 partial unique indexes individually in [the 45-row evidence map](reports/data/CATALOG_C8_1_PARTIAL_UNIQUE_INDEX_WRITER_TEST_MAP_2026-12-07.csv), with method and coverage limitations in [the report](reports/CATALOG_C8_1_PARTIAL_UNIQUE_INDEX_WRITER_TEST_MAP_2026-12-07.md). Five exact concurrent wait/reject tests were identified (GTIN pending identifier, active role assignment, category scope, review category target, Measurement base unit). This is not 45-index acceptance. Media/Review sibling predicates and GTIN pending-prior/target remain without exact concurrent tests; category-transfer writers remain incomplete/unproven. No tests ran. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved.

## 1.8 C8.1 Product Category Assignment / Transfer writer trace — 2026-12-07

Confirmed from current source: migration 0038's `catalog_product_category_initial_assignment` AFTER INSERT trigger writes an INITIAL assignment row through a SECURITY INVOKER function. The ordinary `create_product()` service relies on this dependent write; the signed adapter is a separate verifier-backed path whose SQL body was not re-audited.

Transfer submission/decision triggers exist, but the two-sided approval trigger only moves the aggregate to APPROVED (or REJECTED). Migration 0050's TRANSFER assignment guard orders locks as Category endpoints → Product → Transfer and validates the approved transfer; it does not itself insert assignment history, update Product.category, or mark the aggregate COMMITTED. No complete application submit/decide/apply service was found in the reviewed Catalog app paths. Direct model writes in `catalog/test_category_transfer.py` are test fixtures and not production writer evidence.

Detailed evidence: [Product Category Assignment / Transfer writer trace](reports/CATALOG_C8_1_PRODUCT_CATEGORY_ASSIGNMENT_TRANSFER_WRITER_TRACE_2026-12-07.md). The initial assignment partial index has functional-only concurrency evidence; transfer assignment and open-transfer partial indexes remain WRITER_GAP. No tests/workflows/DB operations ran. No architecture decision or implementation authorization is inferred.

**Next:** incorporate the trigger-dependent Product→Assignment write into the Runtime per-object capability/implicit-wait matrix; separately review the signed Product-create verifier SQL contract. Keep C8.2 blocked; DQ-10 unresolved.

## 1.9 C8.1 Signed Product-create verifier / trigger boundary — 2026-12-07

Source reconciliation against `d6c770491f1d392146767b58f3458835ddf9f6a0` establishes the repository's intended installed boundary:
- Runtime calls only `catalog_security.consume_signed_command(bytea,bytea)` for signed PRODUCT_CREATE.
- The consume API is SECURITY DEFINER, owned by `pinmarket_verifier`; it performs command/nonce advisory locking, key re-verification, Category → Actor → RoleAssignment authority locking, and the atomic Product/ledger/outcome transaction.
- The migration's history trigger is raw SECURITY INVOKER, but the Installer manages its installed state as SECURITY DEFINER owned by separate NOLOGIN `pinmarket_initial_history_writer`; exact body hash, `pg_catalog, public, pg_temp` search_path, owner-only ACL and narrow SELECT Product / INSERT history / sequence usage are pinned in the manifest.
- The Django adapter takes no locks and calls no helper other than the consume API. The database is the authorization authority; the Python Scope resolution is a hint only.

The former Runtime Write Matrix §8.1 claims that the adapter acquires locks and that the trigger should be verifier-owned are corrected. This is a source reconciliation, not a new architecture approval. Real-schema SQL and Django adapter test definitions exist; the manual workflow includes them, but no current-repository PASS was retrieved or executed here. Target DB installation/grants and feature-flag state remain unverified.

Detailed report: [Signed Product Create verifier / trigger trace](reports/CATALOG_C8_1_SIGNED_PRODUCT_CREATE_VERIFIER_TRIGGER_TRACE_2026-12-07.md).

**Open acceptance:** obtain current real-schema signed-command and Django adapter test results against the current commit; verify installed role/function/ACL/search_path state; retain the disabled feature flag until acceptance and separate authorization. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved.


## 1.10 C8.1 signed Product-create acceptance dispatch blocker — 2026-12-07

The active manual F1 Provisioning Installer workflow contains the required real-schema signed-command and Django adapter E2E tests. The connected GitHub actions available to this session do not include workflow dispatch; rerun actions cannot start a new run. No current-main acceptance run or PASS is established. This is an execution-tool limitation, not a workflow failure.

**Owner action:** manually dispatch [the workflow](https://github.com/a7367reza/Catalog/actions/workflows/f1-provisioning-installer.yml) on `main`, confirm the tested SHA equals current `main`, and inspect/preserve the real-schema and Django adapter job logs. See [dispatch blocker report](reports/CATALOG_C8_1_SIGNED_PRODUCT_CREATE_ACCEPTANCE_DISPATCH_BLOCKER_2026-12-07.md).

C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved. Feature flag stays disabled; no target database or deployment authorization is implied.


## 1.11 C8.1 F1 acceptance blockers — 2026-12-07

Run [47775733191](https://github.com/a7367reza/Catalog/actions/runs/47775733191) on exact current-main SHA `1178f1268056ecb0d3a86c235e7fc185f3711c91` failed. Two independent blockers prevent signed Product-create acceptance:

1. Installer manifest drift: manifest expects body hash `58145e0b...` for `catalog_product_category_assignment_insert_guard_fn`, while migration 0050 source yields `d0ca0f38...`. Static manifest tests and real-schema Installer Verify fail; the signed-command test suite is skipped. Because Installer checksum is persisted in `catalog_security.installer_state`, do not change the v5 manifest in place until the existence of any installed v5 estate is established. If v5 may exist, preserve v5 as immutable and design a pinned forward version/upgrade (likely v6). If no v5 install is proven, owner must still approve the package correction under release policy.
2. Django System Check: five Commerce index names exceed Django's 30-character cross-database `Index` limit. Add a forward Commerce migration to rename them and align model state; do not edit `commerce/migrations/0001_initial.py`.

No code changes or target DB inspection occurred in this pass. See [F1 acceptance failure analysis](reports/CATALOG_C8_1_F1_ACCEPTANCE_FAILURE_ANALYSIS_2026-12-07.md). Required: owner decision on v5 installation/versioning, then reviewed implementation of both blockers and full acceptance rerun. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved.

## 6. F1 Stage 7 acceptance remediation — v5 immutable / v6 forward path

**BLOCKED — predecessor compatibility design required before v6 implementation.**

The owner does not know whether Installer v5 has been installed in any target environment. Preserve v5 as immutable and use a forward v6 direction. Do not regenerate `manifest.json` in place or change the v5 checksum.

A v6 predecessor check cannot simply run the frozen v5 verifier unchanged: Catalog migration 0050 changes the body hash of `catalog_product_category_assignment_insert_guard_fn` from the v5-pinned `58145e0b...` to the current migration-defined `d0ca0f38...`. An estate with a previously healthy v5 installation that later applied migration 0050 would fail strict v5 verification. V6 must first verify the persisted version-5 state and exact v5 manifest checksum, then allow only this exact migration-0050 body as a one-time compatibility exception; every other v5 object must remain strictly verified. Migration 0050 must be present, and final verification must use the v6 manifest with no exception. The entire transition must remain atomic and fail closed.

Separate blocker: rename the five overlength Commerce indexes in a new reversible forward migration and update model state. Never edit `commerce/migrations/0001_initial.py`.

Detailed mandatory contract and test matrix: [F1 Installer v6 versioning design review](reports/CATALOG_F1_INSTALLER_V6_VERSIONING_DESIGN_REVIEW_2026-12-07.md). No v6 implementation, manifest update, migration, DB action, or tests are authorized by this design checkpoint. C8.1 remains NO-GO; C8.2 blocked; DQ-10 unresolved.

## 7. F1 Installer v6 implementation authorization

The v5 predecessor compatibility design is now specified in [F1 Installer v6 Pre-upgrade Compatibility Contract](design/F1_INSTALLER_V6_PREUPGRADE_COMPATIBILITY_CONTRACT.md). The contract requires immutable v5 artifacts; exact v5 installer-state checksum and supported history; Catalog migration 0050 and exact current trigger-body hash; a transaction-local compatibility overlay changing exactly one body-hash leaf; strict verification of every other v5 property; final verification against v6; and rollback tests for every object-phase mutation boundary.

A key implementation hazard is now explicit: `install(phase="all")` runs roles and objects in separate transactions. To avoid role mutations surviving a failed object upgrade, v6 must have no role/membership delta unless the runner transaction model is separately redesigned and approved. Also correct `900_verify.sql` to use the selected manifest variable for restore-equivalent constraint allow-list evaluation.

**Decision status:** design analysis complete; security-sensitive SQL/Installer implementation has not yet been authorized. No code or tests were changed/run. Obtain explicit owner approval before modifying Installer SQL, Python runner, manifest or security behavior. The five Commerce index renames remain a separate reversible schema-migration change and must not be bundled into the Installer PR.


## 8. F1 Installer v6 implementation — acceptance pending

The owner-approved implementation is underway on isolated branch `f1/installer-v6-implementation`. The v5 package is retained as the immutable predecessor; v6 adds the exact migration-0050 one-function compatibility preflight, strict verification of the remaining v5 state, selected-manifest allow-list handling, v6 append/final verification, and no roles/membership delta. Disposable PostgreSQL tests and workflow coverage have been added.

Run [47793461385](https://github.com/a7367reza/Catalog/actions/runs/47793461385) failed on the first implementation attempt; its artifacts were inspected and fixture/harness corrections committed. Follow-up run [47798720189](https://github.com/a7367reza/Catalog/actions/runs/47798720189) has completed: static, synthetic PostgreSQL, and real migrated-schema Installer suites passed, while the Django job failed at the five Commerce `models.E034` checks. The signer, signed-command and Runtime adapter E2E steps were skipped. The current result and remaining gate are recorded in §9 below.

Draft Commerce PR #19 implements the separate reversible index rename and its scoped workflow runs passed, but the PR remains unmerged and the changes are not integrated into the Installer branch. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved; feature flag OFF. No target DB or deployment action is authorized. See [implementation checkpoint](reports/CATALOG_F1_INSTALLER_V6_IMPLEMENTATION_CHECKPOINT_2026-12-07.md).


## 9. F1 Installer v6 acceptance gate update — 2026-12-07

Follow-up run [47798720189](https://github.com/a7367reza/Catalog/actions/runs/47798720189) completed: static tests, synthetic PostgreSQL Installer tests and real Django-migrated-schema Installer tests passed. The real-schema job completed the CLI smoke sequence and Phase 4 integration suite. The Django job failed at `manage.py check` on the five known Commerce overlength index names (`models.E034`), so the independent signer and Runtime adapter E2E steps were skipped. See the [implementation checkpoint](reports/CATALOG_F1_INSTALLER_V6_IMPLEMENTATION_CHECKPOINT_2026-12-07.md).

**Open gate:** PR #19 (Commerce reversible index rename) remains Draft/unmerged. Its scoped checks passed, but its changes are not integrated. No system-check suppression or exception is acceptable. After normal review/integration, rerun full F1 acceptance on the exact combined SHA, including Django, independent signer, signed-command and Runtime adapter tests. PR #21 remains Draft; overall F1 acceptance is BLOCKED / NOT ACCEPTED. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved; feature flag OFF. No target DB or deployment action occurred.

## 10. Commerce PR #19 review gate — 2026-12-07

The five-index reversible Commerce migration has passed its focused PostgreSQL CI runs and PR #19 is now Ready for owner review, open and unmerged. `commerce/migrations/0001_initial.py` is not among the changed files. The remaining decision is owner review/merge; no target database operation is implied. After merge, integrate the reviewed change and rerun the full Installer v6 acceptance workflow. Until then F1 remains BLOCKED / NOT ACCEPTED and PR #21 remains Draft.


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


## 1.10 C8.1 sequence consumer and routine reconciliation — 2026-12-07

The earlier Commerce audit's statement that raw post-0050 sequence rows were unavailable is superseded by the successfully captured current-repository inventory [47701464534](https://github.com/a7367reza/Catalog/actions/runs/47701464534), artifact 16009387090, and the exact inventory report. All 49 identity sequence names and owning table/columns are now recorded. A source-level consumer map for all 49 sequences is persisted at [sequence consumer reconciliation CSV](reports/data/CATALOG_C8_1_SEQUENCE_CONSUMER_RECONCILIATION_2026-12-07.csv), with evidence and limits in [Runtime Sequence and Routine Reconciliation](reports/CATALOG_C8_1_RUNTIME_SEQUENCE_ROUTINE_RECONCILIATION_2026-12-07.md).

The sequence map identifies current Django service writers, trigger writers, migration/fixture-only rows, and the Category Transfer lifecycle gaps. It does not approve sequence privileges. The disposable inventory reports Runtime/Migrator/Verifier 0/49 and Owner 49/49 for sequence USAGE/SELECT/UPDATE. The F1 Installer separately grants USAGE on the ProductCategoryAssignment identity sequence only to pinmarket_initial_history_writer; the integrated Product-create workflow passes at its tested source scope. No blanket sequence grant is approved.

The five functions outside the 88 attached trigger-function set were source-reviewed:
- catalog_category_is_valid_published_leaf_fn(bigint), catalog_effective_category_attribute(bigint,bigint), and catalog_normalize_brand_alias_fn(text) are helper functions called from attached trigger functions.
- catalog_gtin_event_immutable_fn() is a residual function superseded by the active catalog_gtin_event_guard_fn() in migration 0016.
- measurement_sale_unit_identity_guard_fn() is residual after Measurement SaleUnit is removed in migration 0004 following ownership transfer in Catalog 0046.

All 93 routines were observed with NULL proacl, hence effective PUBLIC EXECUTE in the disposable inventory. No routine ACL was changed; trigger helper execution must be preserved if PUBLIC is narrowed, and orphan cleanup must account for reverse migrations.

The current F1 v6 manifest implements a narrow Product-create boundary: Runtime EXECUTE on the fixed signed command, a NOLOGIN verifier with operation-specific column privileges, and a separate NOLOGIN initial-history writer with a single explicit sequence USAGE grant. Workflow [47805569218](https://github.com/a7367reza/Catalog/actions/runs/47805569218) passed all three jobs on tested code SHA 31435d741c205c68a2c12af369c26033e4314220. This is not a general Runtime grant decision.

Open architecture: F-01 in POSTGRES_RUNTIME_PRIVILEGE_PROOF_REVIEW_v1.md documents the conflict between a Runtime-callable signed API and a separate Governance executor. docs/decisions/ has no dedicated DQ-10 record in the reviewed branch; do not assume DQ-10 and F-01 are the same decision ID. Locate/reconcile the canonical DQ-10 record before final selection.

Next: complete operation-to-column and lock-target mapping, verify identity-sequence behavior under each intended principal, reconcile all trigger helper ACLs and the two orphan functions, then present F-01/DQ-10 options for owner decision. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked. No tests ran for this source/document pass; no code, SQL, role, grant, revoke, key, flag or database changed.


## 1.11 C8.1 ORM row-lock callsite inventory — 2026-12-07

A read-only scan of the active branch found 73 explicit Django select_for_update() callsites across 12 service modules. The exact source rows are recorded in [the 73-row CSV](reports/data/CATALOG_C8_1_ORM_SELECT_FOR_UPDATE_CALLSITE_MAP_2026-12-07.csv), with interpretation and limitations in [the ORM Row-Lock Callsite Inventory](reports/CATALOG_C8_1_ORM_ROW_LOCK_CALLSITE_INVENTORY_2026-12-07.md).

This establishes that the SELECT-only Runtime incompatibility spans Revision, Authorization, GTIN, Publication, Review, Media, Relationships, Variant Packages, Attribute Values, Lifecycle, Category Transfer helpers and Measurement. It is a base-queryset inventory only: dynamic revision/owner/value model families, select_related joined-row locks, trigger/raw SQL locks, advisory locks, unique-index waits and deferred FK/key-share work still require expansion. MediaAsset and MediaDerivative add cross-app lock targets outside the 49 Catalog/Measurement table inventory.

Do not convert 73 callsites into a broad UPDATE grant. For each target, identify the actual caller (Runtime vs fixed verifier vs trigger owner vs owner/migrator), exact relation and columns, and whether joined rows are also locked. Any lock-only column grant requires a database-enforced immutability proof and negative direct-DML test. The existing F1 verifier's narrow column UPDATE privileges are not inherited by Runtime.

No tests/workflows were run; no code or privilege changes occurred. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked. Next: expand dynamic/joined/trigger lock targets and attach the required capability to each actual caller identity.


## 1.12 C8.1 ORM / trigger lock-target expansion — 2026-12-07

The source expansion checkpoint [C8.1 Lock-Target Expansion Checkpoint](reports/CATALOG_C8_1_LOCK_TARGET_EXPANSION_CHECKPOINT_2026-12-07.md) identifies concrete dynamic AttributeValue and publication/authorization families, direct MediaAsset/MediaDerivative row locks, Catalog trigger locks in migrations 0038–0050, MeasurementUnit revision trigger writes, and fixed Installer SECURITY DEFINER locks. This is not an approved grant matrix.

**Still open:** caller identity and exact UPDATE/SELECT requirements per relation; query-level joined-row capture for default FOR UPDATE paths; all trigger entrypoint/effective invoker combinations; Commerce inbound transaction paths; and proof that any proposed lock-only UPDATE column cannot be changed directly. The F1 signed verifier lock privileges are operation-specific and must not be generalized to normal ORM workflows.

No code, SQL, roles, grants, revokes, ACLs or database changed; no tests ran. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked. DQ-10 remains unresolved and must not be conflated with F-01. No Runtime privilege architecture is selected by this evidence.


## 1.13 C8.1 dynamic registry and Commerce FK expansion — 2026-12-07

The source-level dynamic registries are now enumerated: Publication's nine revision targets, Relationship's three typed endpoint levels, and Authorization's explicit target allowlist. Commerce adds FK integrity edges from StoreProduct to ProductVariant and CommercialPackage to VariantPackage (PROTECT). These may introduce key-share waits but are not themselves explicit ORM `select_for_update()` calls. CommercialPackage's same-variant check is implemented through `full_clean()`; concurrency safety remains unproven. See [the evidence checkpoint](reports/CATALOG_C8_1_DYNAMIC_REGISTRY_COMMERCE_FK_EXPANSION_2026-12-07.md).

**Open:** generated SQL for joined/default row locks; Commerce writer transaction boundaries and concurrent FK tests; same-variant race proof; full cross-app lock/wait graph; caller-specific privileges and negative direct-DML tests. Inventory remains deferred. No grants or architecture are approved.

**PR #21:** do not merge until exact current HEAD has relevant CI and review evidence. The successful integrated workflow is tied to the earlier tested source SHA, while the current Draft head has no check runs and no review records. Owner has delegated timing; no further authorization is required when these objective gates are satisfied.


## 1.13 DQ-10-B authority reconciliation — 2026-12-07 (supersedes stale status notes)

The canonical consolidated decision register `decisions/CATALOG_COMMERCE_DECISION_REGISTER.md` records **DQ-10-B — APPROVED (2026-11-22)**. It selects operation/table-specific typed SECURITY DEFINER lock coordinators and signed write operations, fixed safe search_path, non-login verifier ownership, in-transaction locks, post-lock revalidation, exact Runtime EXECUTE grants, and verifier-owned trigger-maintained writes. Broad table UPDATE grants must not be added merely to support ORM `select_for_update()`.

This supersedes prior entries in this register that say DQ-10 is unresolved or that no canonical DQ-10 record exists. DQ-10-B is not the same identifier as F-01. Where F-01's earlier candidate alternatives conflict, the later approved DQ-10-B register entry governs; any remaining F-01 task is contract-to-implementation reconciliation, not an outstanding owner choice between superseded architectures. See [DQ-10-B authority reconciliation](reports/CATALOG_C8_1_DQ10_B_AUTHORITY_RECONCILIATION_2026-12-07.md).

C8.1 remains OPEN / BLOCKING — NO-GO because implementation and acceptance evidence is incomplete: per-operation coordinator coverage, trigger side effects, positive Runtime workflows, negative direct-DML proof, deferred-FK/unique waits, sequence/routine ACLs and verifier safety. C8.2 remains blocked. No grant, role, target DB, key, feature-flag or deployment change is authorized by this correction.


## 1.14 C8.1 operation-to-coordinator coverage — 2026-12-07

The 73 ORM row-lock callsites are grouped into 12 logical operation families in [the Operation-to-Coordinator Coverage Matrix](reports/CATALOG_C8_1_OPERATION_COORDINATOR_COVERAGE_MATRIX_2026-12-07.md). Product Create through `catalog_security.consume_signed_command(bytea,bytea)` is the only fixed Runtime signed domain operation evidenced in the current Installer. Do not infer coverage for ordinary authorization, revisions, publication, review, media, lifecycle, Measurement, AttributeValue, relationship, VariantPackage, or Category Transfer services.

The matrix's AUTH/CATEGORY/etc. labels are descriptive coverage IDs, not SQL function names. Each actual operation requires a fixed typed contract and exact verifier EXECUTE surface under DQ-10-B. No broad UPDATE grants, generic caller-selected lock API, or new roles are approved. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked. Preserve existing passing concurrency schedules; rows 6 and 12 remain blocked as documented.


## 1.15 C8.1 typed AUTH / Revision / Publication contracts — 2026-12-07

See [C8.1 Typed Operation Contract Freeze — AUTH, Scope, Revision and Publication](reports/CATALOG_C8_1_TYPED_OPERATION_CONTRACTS_AUTH_REVISION_PUBLICATION_2026-12-07.md). The source-level decomposition covers Scope create, Role grant/revoke, internal authorization checks, 12 distinct Revision mutations, and Publication Group create/publish. These are semantic operation contracts, not existing PostgreSQL coordinators or approved routine names.

Priority gaps: reconcile Role grant's lock order with revoke's combined ascending-PK Assignment lock; prove missing-Scope and authority-change races; normalize Revision lock/discovery order including BrandRevision and MeasurementUnit; define per-operation Audit/Outbox semantics; and prove verifier-owned Publication pointer/trigger writes. Capture generated SQL for joined/default FOR UPDATE querysets and run only missing two-connection schedules on the real migrated schema. Do not add broad UPDATE grants or expose generic lock APIs.

No tests or generated SQL capture ran in this documentation-only stage. No code, SQL, roles, grants, ACLs, keys, flags, database or deployment changed. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked. PR #21 remains OPEN / DRAFT pending exact-head CI and review.


### Audit / Outbox clarification — 2026-12-07

Source review of `catalog/services/audit.py` confirms `record_catalog_event` is atomic and creates/reuses both `CatalogAuditEvent` and `CatalogOutboxEvent`. Scope create, Role grant/revoke and Publication Group create/publish invoke it. The open question is operation coverage and database ownership: reviewed Revision creation functions do not uniformly emit events, and the paired write path must be reconciled with verifier-owned trigger/privilege boundaries. The typed-contract report records this distinction. No tests ran; no code or security behavior changed.


## C8.1 AUTH / Scope lock graph — evidence correction and remaining tests (2026-12-07)

See [C8.1 AUTH / Scope Lock-Graph Reconciliation and SQL Capture](reports/CATALOG_C8_1_AUTH_SCOPE_LOCK_GRAPH_RECONCILIATION_2026-12-07.md). The earlier claim that Grant's different Assignment acquisition sequence may conflict with Revoke's sorted union was too strong: both operations lock the target Scope first, so same-Scope operations serialize; the Grant target belongs to the grantee and selected authority belongs to the grantor. No Grant/Revoke deadlock is established from that difference alone. Cross-scope Grant-versus-authority-Revoke still needs a two-connection post-wait authorization test.

Existing PostgreSQL source tests already cover Scope identity-before-authority, Scope lookup vs authority revoke, same-target Scope creation/idempotency, unique-index waits, multi-permission sorted locks, and the historical Revoke deadlock schedule. Most are not in the current F1 workflow's explicit Django test selection. Two generated-SQL capture tests were added for authority and multi-permission joined querysets; they assert Assignment-only `FOR UPDATE OF` targets, but remain unexecuted and are not yet in CI selection.

Remaining: cross-scope Grant/revoke linearization; Actor/grantee active-state semantics (Grant currently reads grantee `is_active` before locks); add these tests; wire existing Scope/Batch/Attribute and generated-SQL tests into PostgreSQL CI; run exact-head acceptance. No tests or live SQL capture ran in this stage. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked. No runtime/security/database behavior changed.
## C8.1 Authorization / Scope PostgreSQL CI selection — 2026-12-07

The active F1 PostgreSQL Django job now selects the generated-SQL capture tests and the existing Batch Permission, Scope Assignment, Attribute Scope, and Revoke lock-order suites, alongside the signed Product-create tests. Exact run [47826406190](https://github.com/a7367reza/Catalog/actions/runs/47826406190) is tied to commit `aa895b0b4c8800d2e71a280606e8250cc8cdd46c); at checkpoint authoring it was still running, so acceptance remains PENDING. Details: [CI coverage checkpoint](reports/CATALOG_C8_1_AUTH_SCOPE_POSTGRES_CI_COVERAGE_2026-12-07.md).

Still open:
- Add a two-connection cross-Scope Grant-versus-authority-Revoke test that asserts both lock-linearization orders and Audit/Outbox/database state.
- Define whether Grant's pre-lock grantee `is_active` check is an intentional precondition boundary or requires a lifecycle-coordinated revalidation. No User row lock or behavior change is authorized by this test-selection update.
- Inspect exact-run job conclusions and test logs before recording acceptance.

C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked. No runtime/security/database behavior changed.
## C8.1 PostgreSQL CI fixture correction — 2026-12-07

Run [47826406190](https://github.com/a7367reza/Catalog/actions/runs/47826406190) exposed a test-only NameError in `CatalogAuthorizationGeneratedSqlTests.setUpTestData` (`CatalogScopeType` was not imported). Installer synthetic and real-migrated-schema jobs passed; the selected Django suite had 44 passing tests but failed class setup. Corrected the fixture to use `"GLOBAL"` and added source-file paths to the workflow trigger filter. Rerun attempt 2 and a new full exact-HEAD run [47830617995](https://github.com/a7367reza/Catalog/actions/runs/47830617995) were pending/running at checkpoint authoring. See [diagnosis](reports/CATALOG_C8_1_POSTGRES_CI_FAILURE_DIAGNOSIS_2026-12-07.md). Do not record CI acceptance until the rerun and exact-head full workflow finish successfully.


## C8.1 cross-Scope Grant / authority-Revoke test implementation — 2026-12-07

Two PostgreSQL TransactionTestCase schedules are now implemented in CatalogScopeAssignmentLockOrderTests on source commit 63e4c123bb6dfbe8db6ed58d81aaa2cffef36f10. One proves a Category-scope Grant is denied after it waits for and re-resolves a revoked Global Admin authority Assignment; the other proves a Grant that locks authority first commits before the waiting authority Revoke. Both assert resulting Assignment state and transactional Audit/Outbox effects, and use separate connections plus pg_stat_activity lock-wait observation.

These tests are not yet executed. Exact source-SHA workflow [47832042085](https://github.com/a7367reza/Catalog/actions/runs/47832042085) was PENDING at the latest poll. The preceding retry exposed a second test-only NameError (the fixture's CATEGORY enum reference); both GLOBAL and CATEGORY fixture values are now literals, and a source scan shows no remaining CatalogScopeType references in the test module.

**Still open — grantee active-state contract:** grant_catalog_role currently checks grantee is_active before taking Scope and authority Assignment locks and does not lock/revalidate the User row. Do not add a User row lock or change behavior until the User deactivation/reactivation lifecycle writers, their lock order, and any existing security contract are traced. Decide whether is_active is intentionally a request-start precondition or must be linearized with the grant transaction. DQ-10-B remains binding; no broad Runtime grants or ad hoc lock architecture.

C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked. No runtime authorization behavior changed.


## C8.1 — Grant grantee User.is_active linearization contract (OPEN) — 2026-12-07

Source review found User.is_active is a plain BooleanField with no custom account lifecycle service. The standard UserAdmin change form can update it through the inherited ModelAdmin save path; accounts.management.commands.make_superuser can reactivate a user and saves the field without an explicit User row lock. UserManager has no active-state mutation API. The Catalog bootstrap command uses select_for_update() for its separate initial-admin validation, not as a general User lifecycle contract. Reviewed profile/authentication views do not mutate the field.

Grant currently checks grantee.is_active before taking Scope and authority Assignment locks and does not re-read or lock the User row. The repository therefore has no single coordinated lifecycle writer/lock protocol from which to derive a safe cross-domain lock order. Keep this decision OPEN: determine whether is_active is a request-start precondition or must be linearized against concurrent deactivation/reactivation; if linearization is required, first define and test the lifecycle write protocol and lock order. Do not introduce a User row lock or runtime behavior change by inference. DQ-10-B remains binding for protected Catalog/Measurement writes.

The cross-Scope Grant/Revoke tests are implemented but not yet executed. Exact workflow [47832412144](https://github.com/a7367reza/Catalog/actions/runs/47832412144) was PENDING at latest poll. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked.


## C8.1 cross-Scope Grant / authority-Revoke tests — execution result (2026-12-07)

The two PostgreSQL two-connection linearization tests now pass in full workflow [47832412144](https://github.com/a7367reza/Catalog/actions/runs/47832412144), tested SHA 3775c29f9b233e8d871c54f8b9b8688e1e4491e6 (containing source/test commit 63e4c123bb6dfbe8db6ed58d81aaa2cffef36f10). The Django selected suite reports 48 tests OK; both cross-Scope orders pass. The same successful workflow also reports 2 real-schema adapter E2E tests OK, 318 real-migrated-schema Installer tests with job SUCCESS, and 368 synthetic-schema Installer tests with job SUCCESS.

The execution gap for these tests is closed. The separate Grant grantee User.is_active contract remains OPEN: no coordinated User lifecycle writer/lock order has been found. Do not add a User row lock or change runtime behavior by inference. C8.1 remains OPEN / BLOCKING — NO-GO until all remaining acceptance gates are met; C8.2 remains blocked.


## C8.1 Audit / Outbox implementation acceptance — OPEN

The current Django helper `record_catalog_event` is transaction-atomic and pairs immutable Audit with idempotent Outbox using one event UUID. This is not yet a verifier-owned Runtime boundary.

Open acceptance items:
1. Map every domain mutation to its required action, event type, aggregate/revision identity, typed payload and exact service callsite; explicitly resolve Revision-create event omissions/non-uniformity.
2. Prove Audit/Outbox append under the intended non-owner Runtime identity through fixed DQ-10-B operations, with direct INSERT/UPDATE/DELETE denied outside those operations.
3. Add two-connection duplicate-event and conflicting-event-ID schedules, plus rollback-after-append proof under the intended identity.
4. No Outbox delivery worker/dispatcher was found in the current branch. If delivery processing is required, define its claim/lease/retry/ack protocol and exact worker identity/column privileges as a separate owner decision. Do not infer a worker role or table-wide UPDATE permission.
5. Preserve immutable event identity/payload, terminal-state behavior, and same-outer-transaction atomicity.

Evidence: [C8.1 Audit / Outbox Typed Coordinator Contract Reconciliation](reports/CATALOG_C8_1_AUDIT_OUTBOX_TYPED_COORDINATOR_CONTRACT_2026-12-07.md).

**Status:** OPEN; does not change the overall C8.1 OPEN / BLOCKING — NO-GO gate. DQ-10-B remains approved. No SQL, migration, grant, role, ACL, key, flag or deployment is authorized by this entry.

 
## C8.1 Audit boundary for draft mutations and remaining domains — OPEN

The source-level mapping in [C8.1 Domain Mutation Audit / Outbox Coverage Matrix](reports/CATALOG_C8_1_DOMAIN_MUTATION_AUDIT_OUTBOX_COVERAGE_2026-12-07.md) found event coverage gaps and registry-only contracts. The approved DQ-10-B decision specifies the protected write/coordinator architecture, but the reviewed decision register does not define whether every draft construction/value mutation must produce an Audit/Outbox event.

Owner/product policy is required before implementation:
1. Define whether audit history begins at draft identity/revision/value creation or at submission/review/publication; enumerate explicit exclusions if not every draft write is audited.
2. Decide whether MediaAsset ingestion and media-rights review/approval/rejection are separate auditable governance events.
3. Decide whether Attribute Value upsert and choice-set replacement are auditable; payload must not expose raw values without explicit approval.
4. Classify the signed Product Create SQL ledger/outcome as audit-equivalent or require a distinct Audit/Outbox append; do not infer from the Python adapter.
5. Keep Category Transfer's five registry entries classified as registry-only until a real submit/decision/commit operation exists.
6. Keep Outbox delivery worker design separate from domain event append and require a separate exact privilege contract.

No event types or callsites are authorized by this open entry. DQ-10-B remains approved. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.


## C8.1 Signed Product Create SQL ledger versus Catalog Audit / Outbox — CLASSIFIED; domain-event policy OPEN

The source reconciliation in [C8.1 Signed Product Create SQL Audit / Outcome Reconciliation](reports/CATALOG_C8_1_SIGNED_PRODUCT_CREATE_SQL_AUDIT_OUTCOME_RECONCILIATION_2026-12-07.md) confirms that the successful signed Product Create operation already records an append-only command, nonce and outcome triplet in one transaction. The records bind actor, operation, target Category, request digest, signer key, envelope digest, signed scope/window, transaction/session metadata, and the resulting Product plus exact INITIAL Category-history ID. A deferred constraint prevents incomplete command commits. Runtime has only the exact signed consume EXECUTE entry point and no direct ledger table/API privileges.

**Classification:** this is the authoritative security-command audit trail for successful Signed Product Create. It is not a Catalog domain Audit/Outbox event: there is no `CatalogAuditEvent`, `CatalogOutboxEvent`, Product-created event type, or delivery worker on this path. The Product-create payload contains only a correlation UUID; the target Category is a separate command field. Failed/aborted commands do not leave committed ledger rows.

**Open owner/product policy:** decide whether Product creation additionally requires a business/domain event for Catalog audit consumers or downstream subscribers. Recommendation: do not duplicate command metadata in a generic second Audit row. Add a typed Product-created domain event only if a concrete business-audit or downstream-consumer requirement exists; if required, append it within the same verifier-owned transaction through a narrowly typed writer path, never as a post-return Django append. Failed-attempt telemetry and Outbox delivery-worker design remain separate requirements.

No event type, SQL writer, grant, worker, or rollout is authorized by this classification. DQ-10-B remains approved. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked; `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`.


## C8.1 Runtime effective privilege / PUBLIC ACL verifier closure — OPEN

The current Installer v6 verifier compares direct Runtime ACL entries and PinMarket role memberships, but its effective deny checks are object-specific. The `domain_tables` list covers only eight relations; the post-0050 Catalog/Measurement inventory has 49 tables and 49 identity sequences. The verifier has no sequence denied-kind using `has_sequence_privilege`, and no complete effective Runtime EXECUTE allowlist/deny check for all 93 Catalog/Measurement routines or global public-schema default ACL closure.

The disposable post-0050 capture found Runtime 0/49 table privileges and 0/49 sequence privileges, but 93/93 routines EXECUTE through default PUBLIC behavior. This is not proof of a broad table DML grant; it is an acceptance gap in the Installer's drift-verification coverage.

Required owner-reviewed implementation scope:
1. Add a complete, versioned manifest inventory for the 49 tables, 49 sequences and 93 routines.
2. Add read-only effective privilege checks for table privileges, sequence USAGE/SELECT/UPDATE and routine EXECUTE, including PUBLIC and role-membership effects.
3. Define an explicit routine allowlist only after tracing nested trigger helper requirements. Three scalar helpers are called by invoker-security trigger functions; two orphan functions require reverse-migration compatibility review.
4. Add disposable drift tests that inject PUBLIC table, sequence, function and default-ACL grants and require verify to fail closed without repairing them.
5. Re-run real-schema signed Product Create and trigger regressions after any later ACL tightening.

Do not blanket-revoke PUBLIC EXECUTE, add broad grants, alter role membership, or change target ACLs under this open item. No SQL/manifest/test change is authorized by the source report alone. DQ-10-B remains approved. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.
