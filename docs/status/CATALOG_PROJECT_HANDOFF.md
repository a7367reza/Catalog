> **Canonical location:** `docs/status/CATALOG_PROJECT_HANDOFF.md`. Always verify the live branch HEAD before using this historical checkpoint.

# Catalog Project Handoff — 2026-12-07 (provenance-aligned)

## Purpose and authority

This file is a transfer checkpoint for continuing the PinMarket Product Catalog work in a dedicated ChatGPT Project. It is a navigation and handoff record, not a replacement for the detailed roadmap, decision register, implementation status, or gate evidence.

- Official repository: `a7367reza/Catalog`
- Official branch: `main`
- Snapshot baseline: `6b3a3679f6cb15c7c270d6f660a44c1c2bbb66f0`
- Legacy source repository: `reza-7367/pinmarket-product`; legacy continuation branch: `feature/f1-provisioning-installer` (historical provenance only; not active).
- The new repository is a snapshot and does not carry the legacy Git history. Legacy HEADs, commits, branch comparisons, and Actions run links are historical and are not independently verified against this repository's `main` snapshot.

**Historical evidence from the legacy repository. Not independently verified against the current `a7367reza/Catalog` main snapshot.** All legacy run IDs, artifact IDs, and tested commit SHAs in this handoff retain historical scope only.

GitHub API inspection verifies committed refs; no local Working Tree was inspected for this task.

Before every new implementation step, re-read the current branch HEAD and the canonical documents below. If HEAD has moved, revalidate this handoff against the new state.

## Current gate

**C8.1 — Global Lock Graph / Runtime Privilege / Verifier Safety: OPEN / BLOCKING — NO-GO.**

**C8.2 remains blocked.** Do not start C8.2 adapter/service implementation until C8.1 is formally accepted against its documented exit criteria.

**Implementation checkpoint (2026-12-08):** The effective-privilege verifier is implemented in Installer v6 (v5 frozen; no v7). **Owner decision (2026-12-08): the normal verifier is fail-closed.** Any effective Runtime access not yet compatible with the approved policy (direct grants, PUBLIC, role membership / inheritance, column-level grants; tables, sequences, routines) keeps the security result at `OPEN / BLOCKING — NO-GO`: `verify` prints that banner and exits 4, never prints a security pass (`--integrity-only` prints NOT EVALUATED), and needs no GUC; PUBLIC / membership / column-level access is also an integrity failure. Today there are **92 open findings** (87 trigger functions + 3 nested helpers + 2 orphans; 1 of the 88 attached trigger functions is closed by the Installer); direct Runtime grants add more (the approved `provision_runtime_v1.sql` adds 6 table findings → 98). Table/sequence DML policy and routine EXECUTE policy are separate manifest sections. Proven on PostgreSQL 18.6: a trigger function cannot be invoked directly and needs no EXECUTE to fire; a nested helper needs EXECUTE for the role that fires the trigger; the target helper design (no PUBLIC / Runtime EXECUTE, explicit EXECUTE for SECURITY DEFINER coordinator owners) works on the real schema but cannot be applied before the DQ-10-B coordinators exist ([design](../design/CATALOG_C8_1_HELPER_EXECUTE_ARCHITECTURE_v1.md)). The two orphans were not removed. Nothing was revoked, granted or deployed. Local evidence only (PG 18.6 built from source); not pushed; no GitHub Actions run. Details: [gap report §11](../reports/CATALOG_C8_1_RUNTIME_EFFECTIVE_PRIVILEGE_VERIFIER_GAP_2026-12-07.md); [93-routine reconciliation](../reports/CATALOG_C8_1_ROUTINE_RECONCILIATION_2026-12-08.md). **C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.**

**DQ-10-B reconciliation:** DQ-10-B is APPROVED (2026-11-22) in `docs/decisions/CATALOG_COMMERCE_DECISION_REGISTER.md` ([authority reconciliation](../reports/CATALOG_C8_1_DQ10_B_AUTHORITY_RECONCILIATION_2026-12-07.md)). Earlier entries that say "DQ-10 unresolved" are superseded for the architecture selection only; coordinators, per-operation EXECUTE surface and workflow proof remain open, so approval does not close C8.1.

**Next action:** independent architecture review of the local commit chain; **nothing is pushed to GitHub until the architecture is approved and an independent review is done**. Then push to `f1/installer-v6-implementation`, run the PostgreSQL 18 jobs of `f1-provisioning-installer.yml` on the exact pushed SHA, record the run URLs and take the open decisions in `OPEN_DECISIONS.md`. PR #21 stays OPEN / DRAFT / NOT MERGED; `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`.

No authorization is given by this handoff for:
- production verifier DDL or production role/grant changes;
- signing-key provisioning, production deployment, or merge;
- broad Runtime table DML grants merely to make a synthetic CI harness pass;
- skipping unresolved lock-graph, direct-DML, deferred-FK, sequence, verifier, or actual Runtime privilege requirements.

## What was recorded as complete at the legacy checkpoint (historical evidence)

1. Catalog migration 0050, `0050_product_category_assignment_lock_order.py`, is integrated on the legacy feature branch. It changes the TRANSFER assignment trigger to lock sorted Category endpoints, then Product, then Transfer, and revalidates the transfer identity.
2. A focused PostgreSQL 18 trigger lock-order test passed in Actions run [47568137455](https://github.com/reza-7367/pinmarket-product/actions/runs/47568137455) (1 test).
3. Five focused partial-unique-index concurrency tests passed in Actions run [47568363254](https://github.com/reza-7367/pinmarket-product/actions/runs/47568363254) (5 tests).
4. A disposable PostgreSQL 18.6 / PostGIS 3.6.4 inventory workflow applied Catalog migrations 0001–0050 and Measurement 0001–0004 and captured inventories in run [47568479854](https://github.com/reza-7367/pinmarket-product/actions/runs/47568479854), artifact `15952798672`.
5. The post-0050 structural FK inventory found 171 Catalog/Measurement-source deferred FKs and 11 non-trivial referential SCCs. These SCCs are not, by themselves, proof of deadlocks. Two inbound deferred FKs from Commerce into Catalog identities must be included in the global wait analysis.
6. The synthetic Runtime inventory has no effective table or sequence privileges, while 93 Catalog/Measurement routines are effectively executable through PUBLIC EXECUTE. This is not proof of a deployable Runtime model or actual target database grants.

**Scope caveat:** the focused test runs above used isolated disposable branches based on legacy active-branch code, not the active branch itself. The inventory workflow used its own isolated inventory branch and its manifest identifies migration snapshot `697fba3b74f327975cf08e0a636302e10a5e3ece`. Preserve these evidence boundaries.

## Next authorized work

Continue C8.1 only:

1. Map the 11 FK strongly connected components to concrete ORM/service/direct-DML transaction paths, with priority on Category/CategoryRevision, Product/ProductRevision, ProductVariant/ProductVariantRevision, VariantPackage/VariantPackageRevision, MeasurementUnit/MeasurementUnitRevision, and GTINAssignment/GTINChangeRequest.
2. Include the two Commerce-to-Catalog inbound FKs and determine deferred constraint-trigger/key-share lock timing at commit.
3. Reconcile the 45 partial unique indexes with their owning write paths and existing concurrency evidence. Do not repeat already-passing schedules without a relevant code/schema change.
4. Classify the 49 Catalog/Measurement sequences separately for ownership, nextval/identity usage, and privilege requirements.
5. Classify the 93 effectively executable routines: 88 attached trigger functions and 5 other helper functions. Determine whether PUBLIC EXECUTE is required or should be restricted, without changing production ACLs.
6. Design the intended Runtime read/write execution model and prove both denials and successful ordinary application workflows under the actual intended non-owner Runtime identity. The synthetic inventory alone is insufficient.
7. Update the roadmap, implementation status, gate disposition, lock-order plan, schedule matrix, and this handoff after each meaningful checkpoint.

**Additional unresolved C8.1 blocker:** PostgreSQL requires `UPDATE` privilege on the target relation for `SELECT ... FOR UPDATE`; a SELECT-only Runtime principal cannot execute current Django ORM row-lock paths. Some `SECURITY INVOKER` triggers also perform dependent writes. Record and resolve this conflict within C8.1; do not infer approval for broad DML or a new security architecture. See `../design/CATALOG_MEASUREMENT_RUNTIME_WRITE_MATRIX_v1.md`, §9. DQ-10 remains unresolved.

Do not run the Full Suite merely to refresh documentation. Add only targeted tests justified by a newly identified unresolved edge.

## Canonical document hierarchy

For every new chat, follow the root [ChatGPT Working Agreement](../../CHATGPT_WORKING_AGREEMENT.md), then read [DOCUMENT_INDEX.md](../DOCUMENT_INDEX.md) and all eight core documents listed there. The index is the canonical navigation map; do not use the old docs/README or docs/WORKING_AGREEMENT copies as separate sources.

For technical continuation of the current C8.1 stage, also read:

1. [Product Roadmap](../PRODUCT_ROADMAP.md) — stage sequencing and next authorized action.
2. [C8.1 final gate disposition](../reports/CATALOG_C8_1_FINAL_GATE_DISPOSITION_2026-12-05.md) — definitive NO-GO and exit criteria.
3. [Catalog implementation status](CATALOG_IMPLEMENTATION_STATUS.md) — integrated implementation and evidence history.
4. [Post-0050 evidence reconciliation](../reports/CATALOG_C8_1_POST_0050_EVIDENCE_2026-12-06.md) — migration/inventory evidence and limitations.
5. [Post-0050 lock-graph inventory](../reports/CATALOG_C8_1_POST_0050_LOCK_GRAPH_INVENTORY_2026-12-06.md) — structural inventory and FK SCCs.
6. [Lock-order reconciliation plan](../design/CATALOG_LOCK_ORDER_RECONCILIATION_PLAN_V1.md) — bounded technical analysis plan.
7. [Lock-order schedule coverage](../reports/CATALOG_LOCK_ORDER_SCHEDULE_COVERAGE_2026-12-05.md) — existing coverage; preserve passing evidence.
8. [Catalog / Commerce decision register](../decisions/CATALOG_COMMERCE_DECISION_REGISTER.md) — owner-approved decision index.

Detailed decisions in ../decisions/ and approved contracts in ../design/ remain authoritative within their scope. Historical proposals/audits under ../archive/ are provenance only unless explicitly reinstated. Do not rewrite historical records merely to make their dates look current; add explicit superseding checkpoints to canonical documents.

## Historical branch and transfer assessment — legacy repository

The following branch topology and transfer notes describe the legacy repository at the recorded checkpoint only. They are superseded for current development by `a7367reza/Catalog` on `main`.

At this checkpoint the repository reports 19 branches. The only branch designated for continuing current Catalog work is `feature/f1-provisioning-installer`. Several `catalog-test-run/*` and `catalog-inventory-run/*` refs are isolated test/inventory snapshots; their evidence is linked above and in the reports. They are not separate ongoing product workstreams.

The branch comparison shows:
- `feature/f1-provisioning-installer` is 629 commits ahead of `main` and 8 commits behind it; the refs have diverged.
- The 8 commits unique to `main` modify four documentation files: `DECISION_LOG_EN_final.md`, `DELIVERY_RESPONSIBILITY_AND_FULFILLMENT_DESIGN_v1.md`, `README.md`, and `VENDOR_STATUS_AND_ORDER_LIFECYCLE_REMEDIATION_DESIGN_v1.md`. Their commit subjects concern Logistics V1 cross-domain release and Stores source gaps. These files are absent from the active branch and must not be merged blindly into the Catalog handoff; review separately only if their Product-side contract remains in scope.
- `ci/main-and-pr-triggers` has two commits not on the active branch, including an earlier Product audit baseline. It is not the continuation branch.
- The old `design/f1-signed-product-create` and `fix/logistics-post-dispatch-stock-safety` refs are behind the active branch and have no commits ahead of it in the branch comparison.

For a clean move to another GitHub account, use the archive of the exact active branch, not the default-branch archive. The ZIP archive carries the repository files but not the Git commit history or branch refs. Keep this original repository intact as the provenance/evidence source. A clean new repository should start from the extracted active-branch files on its default branch; do not migrate the temporary test branches unless a later forensic requirement specifically calls for them.

Active branch archive URL:
https://github.com/reza-7367/pinmarket-product/archive/refs/heads/feature/f1-provisioning-installer.zip

## Update rule

After every completed stage, update this handoff and the relevant canonical project documents in the same active branch, commit/push, then verify the resulting branch HEAD and file contents. Never report a GitHub update as complete without verifying it.


## 2026-12-07 — Current-source Runtime / lock-path reconciliation

Current `main` was reviewed at `0b614ec5d799591e97abfefd9e4bf0d7f364f89b`. This read-only pass confirmed ORM row-lock calls across Authorization, GTIN, Revisions, Publication, Review, Category Transfer helper, and Measurement services. Migration source confirmed invoker-security dependent writes for Product initial Category assignment history, Category Transfer decision → transfer aggregate status, and MeasurementUnitRevision → MeasurementUnit counter/current pointer.

The SELECT-only Runtime candidate cannot execute current ORM `select_for_update()` paths. No broad UPDATE grant or alternative lock architecture is approved. The post-0050 FK/SCC/unique-index/trigger/sequence/routine figures remain historical disposable-CI artifact evidence, not a fresh live-database inventory. The 11 SCCs are not deadlock proof; both inbound Commerce FKs remain in scope.

Category Transfer still has only lock/validation helpers, not the full Django lifecycle. DQ-10 remains unresolved. No tests, workflows, SQL, database operations, migrations, application code, grants, keys, or deployment actions were performed.

Detailed findings and source blob SHAs: [C8.1 Runtime / lock-path source reconciliation](../reports/CATALOG_C8_1_RUNTIME_LOCK_PRIVILEGE_SOURCE_RECONCILIATION_2026-12-07.md).

**Next action:** complete the concrete transaction-path matrix for the 11 SCCs and inbound Commerce edges, plus the per-object Runtime capability matrix. Preserve prior PASS evidence and do not start C8.2.

## 2026-12-07 — C8.1 FK / transaction-path matrix

Current `main` was reviewed at `2949c93bd1d90b16623a3de9ba949e3dad8e42a7`. The source-level matrix maps all 11 post-0050 FK SCCs to their identity/revision FK cycle, current service writers, relevant trigger dependencies, and deferred/implicit wait questions. Both Commerce inbound edges remain in scope: StoreProduct → ProductVariant and CommercialPackage → VariantPackage.

The report explicitly does not equate SCCs with deadlocks. A database wait-for graph and commit/rollback schedules have not been captured or executed. Existing service-level PASS/structural evidence and the aggregate five-test partial-unique PASS record are preserved only within their proven scope; the five-test aggregate is not generalized to every one of the 45 partial unique predicates.

Detailed matrix and source SHAs: [C8.1 FK / transaction-path matrix](../reports/CATALOG_C8_1_FK_TRANSACTION_PATH_MATRIX_2026-12-07.md).

**Tests/workflows:** none run. **Database/runtime:** not accessed. **Local Working Tree:** not inspected. No application code, SQL, migration, grants, keys, or verifier changes.

**Next action:** complete per-FK constraint/column inventory, Commerce writer callsites, exact partial-index predicate-to-test mapping, and 49-sequence classification. Then propose only justified COMMIT/ROLLBACK schedules and prepare the per-object Runtime capability matrix. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked; DQ-10 unresolved.

## C8.1 Commerce writer / sequence source audit — 2026-12-07

A bounded source audit confirmed Django Admin write entry points for `commerce.StoreProduct` and `commerce.CommercialPackage`. `CommercialPackage.save()` calls `full_clean()`. The apparent `stores.views.add_product` path was corrected: it writes `stores.Product`, not Commerce StoreProduct. No repository-wide writer closure or Admin transaction/lock proof is claimed.

The 49 post-0050 sequence names, owning columns, consumers and privilege dispositions remain open because raw sequence inventory rows were not available in the reviewed docs. The stale 74-sequence figure remains unreconciled. See [C8.1 Commerce writer and sequence source audit](../reports/CATALOG_C8_1_COMMERCE_WRITER_SEQUENCE_SOURCE_AUDIT_2026-12-07.md).

**Tests/workflows:** none. **Database/runtime:** not accessed. **Local Working Tree:** not inspected. No code, SQL, migration, grants, triggers, keys or verifier changed.

**Next action:** obtain exact post-0050 sequence rows; complete repository-wide Commerce writer scan and exact FK/partial-index mappings. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked; DQ-10 unresolved.


## C8.1 current-repository inventory workflow — 2026-12-07

Current repo workflow run [47700786121](https://github.com/a7367reza/Catalog/actions/runs/47700786121) was triggered on an isolated branch `catalog-inventory-run/c8-1-exact-sequence-inventory-2026-12-07` at head `42e92baca17e48dc666404ecf3ecb67ad7d39953`. At checkpoint it remained in progress while initializing disposable PostgreSQL; no artifact/result was available. Do not substitute the historical artifact from `reza-7367/pinmarket-product`.

After completion, retrieve the current artifact and classify the exact 49 sequences and 171 FK constraints/columns. See [inventory run checkpoint](../reports/CATALOG_C8_1_POST_0050_INVENTORY_RUN_CHECKPOINT_2026-12-07.md). No live target DB, application code, migration, grants, verifier, or deployment changed. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved.

## C8.1 current-repository inventory workflow failure — 2026-12-07

Run [47700786121](https://github.com/a7367reza/Catalog/actions/runs/47700786121) failed at Runtime inventory capture: the referenced `devtools/postgres_privilege_proof/inspect_actual_schema.sql` file is absent from the current repository tree. PostgreSQL service startup, role/database setup, dependencies and migrations passed (Catalog 0001–0050, Measurement through 0004, and the other installed apps). The other three identity captures and artifact upload were skipped. No inventory artifact exists from this run.

The workflow, README and `run.sh` all reference the missing file. See [failure analysis](../reports/CATALOG_C8_1_POST_0050_INVENTORY_RUN_FAILURE_2026-12-07.md).

**Next action:** add/review a strictly read-only schema inventory SQL query; retain all four identity captures and scoped totals; rerun the disposable workflow; then derive exact sequence/FK maps from the resulting artifact. No live target DB, migration, grants, verifier, or deployment changed. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved.
## C8.1 inventory SQL repair and retry — 2026-12-07

The missing `devtools/postgres_privilege_proof/inspect_actual_schema.sql` was added and merged through PR #7 (commit `05c5e83d9aaf60da3e627cc0588b4dbf7c6b58fd`). Retry run [47701464534](https://github.com/a7367reza/Catalog/actions/runs/47701464534) is in progress on isolated branch `catalog-inventory-run/c8-1-readonly-query-retry-2026-12-07`; no artifact/result is yet available. The SQL is explicitly READ ONLY. See [repair checkpoint](../reports/CATALOG_C8_1_INVENTORY_QUERY_REPAIR_CHECKPOINT_2026-12-07.md).
## C8.1 post-0050 exact inventory — 2026-12-07

Current-repository run [47701464534](https://github.com/a7367reza/Catalog/actions/runs/47701464534) passed all steps; artifact 16009387090 uploaded (expires 2027-01-05). PostgreSQL 18.6 / PostGIS 3.6.4; Catalog 0001–0050 and Measurement 0001–0004 applied.

Exact filtered counts: 49 tables, 440 columns (285 not-null), 171 Catalog/Measurement-source FKs, 134 unique/primary indexes (45 partial unique), 123 enabled non-internal triggers / 88 attached functions, 93 routines, 49 identity sequences. All 216 public FKs are validated DEFERRABLE INITIALLY DEFERRED NO ACTION. Two inbound Commerce FKs are present.

Runtime/Migrator zero effective table/sequence privileges; Owner all; Verifier none. All 93 routines are PUBLIC EXECUTE and SECURITY INVOKER. See [exact inventory report](../reports/CATALOG_C8_1_POST_0050_EXACT_OBJECT_INVENTORY_2026-12-07.md).

Next: persist 171 FK rows as durable map; complete 45 partial-index writer/test mapping; classify five unattached routines; finish trigger/deferred wait and Runtime/verifier proof. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved.

## 2026-12-07 — Durable 171-FK source map

Re-downloaded current-repository artifact 16009387090 from successful run 47701464534 and independently extracted 171 Catalog/Measurement-source FK rows from the Runtime capture. Persisted the sorted, compressed CSV map at [FK source map](../reports/data/CATALOG_C8_1_FK_SOURCE_MAP_2026-12-07.csv.gz); SHA-256 `e618a462b1fc3c40c340d3d9340daf8854f9a4d15890dffc64c1131fe3a013d9`. Rows include exact constraint names, source/target columns, deferrability, initially-deferred, validation and action codes. All 171 are validated DEFERRABLE INITIALLY DEFERRED NO ACTION on UPDATE/DELETE.

This closes only durable FK extraction. No test/workflow/DB schedule was run in this pass. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved. Next: map all 45 partial unique indexes to writer callsites and exact test/run evidence.


## 2026-12-07 — Partial unique index writer/test reconciliation

Added a 45-row source map and report. Five indexes have exact concurrent wait/reject test references; other rows explicitly show functional-only evidence, no direct concurrency test, or writer gaps. No test/workflow was run. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved. Next: resolve ProductCategoryAssignment/Transfer writer and trigger paths and complete repo-wide source scan.

## 2026-12-07 — Product Category Assignment / Transfer writer trace

Current `main` source at base `c3102673f25843a7588b0551c50240c0d6da5ae7` was reviewed through GitHub API. Migration 0038 installs `catalog_product_category_initial_assignment` AFTER INSERT on Product; `catalog_product_category_initial_assignment_fn()` inserts the INITIAL assignment row. The ordinary `catalog/services/revisions.py::create_product()` path creates Product and relies on the SECURITY INVOKER trigger's dependent INSERT. The signed Product-create adapter is separate; its verifier SQL body was not re-audited.

Migrations 0039/0041 install transfer request/decision guards and an AFTER INSERT decision trigger. Two valid distinct side approvals set status APPROVED; rejection sets REJECTED. No trigger in that path applies Product.category. Migration 0050's TRANSFER assignment guard acquires Category endpoints in ascending PK order, then Product, then Transfer, and validates the approved transfer/source; it does not create the assignment, change Product.category, or mark COMMITTED. No complete application submit/decide/reject/stale/apply service was found in the reviewed Catalog service/model/admin/management-command paths.

`catalog/test_category_transfer.py` directly creates transfer aggregates, decisions and a TRANSFER assignment in tests. The lock-order test proves trigger ordering under its test transaction, not a production writer path. `catalog/admin.py` registers only SaleUnit; Catalog management commands are bootstrap/inventory only. Product model save and migration 0036 also prohibit ordinary Category mutation.

Detailed report: [Product Category Assignment / Transfer writer trace](../reports/CATALOG_C8_1_PRODUCT_CATEGORY_ASSIGNMENT_TRANSFER_WRITER_TRACE_2026-12-07.md).

**Tests/workflows:** none. **Database/runtime:** not accessed. **Local Working Tree:** not inspected. No code, SQL, migration, trigger, role/grant, verifier, key or deployment changed. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved.

**Next action:** integrate Product-trigger dependent write into the per-object Runtime capability/implicit-wait matrix and review the signed Product-create verifier SQL contract. Transfer lifecycle/application implementation remains blocked.

## 2026-12-07 — Signed Product-create verifier / trigger boundary reconciliation

Current `main` base `d6c770491f1d392146767b58f3458835ddf9f6a0` was reviewed through GitHub API. The signed Django adapter takes no locks; it builds a fixed PRODUCT_CREATE envelope, asks the isolated signer, and calls only `catalog_security.consume_signed_command` inside the caller's transaction. The SECURITY DEFINER consume function is owned by `pinmarket_verifier`; its SQL performs advisory command/nonce locks, key re-verification, Category → Actor → RoleAssignment authority locks, then ledger/nonce, Product, trigger-created INITIAL history and outcome writes atomically.

The migration 0038 trigger is raw SECURITY INVOKER, but the installed F1 Installer state manages it as SECURITY DEFINER owned by separate NOLOGIN `pinmarket_initial_history_writer`, with fixed `pg_catalog, public, pg_temp` search_path, owner-only EXECUTE ACL, pinned body hash, and only public schema USAGE, history sequence USAGE, Product SELECT and assignment INSERT. Runtime is not granted Product or history INSERT; it receives only the consume API EXECUTE for this path. The INITIAL guard remains INVOKER; TRANSFER remains table-owner-only.

The Runtime Write Matrix §8.1 was corrected. Detailed source SHAs, function roles, tests and evidence boundaries: [Signed Product Create verifier / trigger trace](../reports/CATALOG_C8_1_SIGNED_PRODUCT_CREATE_VERIFIER_TRIGGER_TRACE_2026-12-07.md).

Test source exists for the real-schema signed SQL path and real Django adapter, and the manual F1 workflow includes both. **No tests/workflows were run or current PASS retrieved in this pass.** Target database state was not accessed; local Working Tree not inspected; no code, migration, SQL, Installer manifest, roles/grants, trigger, keys, feature flag or deployment changed.

**Current gate:** C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved. **Next:** obtain current-repository real-schema signed-command and Django adapter acceptance evidence, then continue global per-object Runtime capability/wait analysis. Do not enable the flag or start Category Transfer implementation.


## 2026-12-07 — Signed Product-create acceptance run dispatch blocker

Verified live official `main` at `2cb1810e69cd12f45db3b1b0c7f876e6e2c404c7`. The F1 Provisioning Installer workflow is active and manual-dispatch; its source includes real migrated-schema signed-command acceptance and the Django adapter E2E as Runtime. This session's connected GitHub actions do not expose workflow dispatch; available rerun operations cannot start a new run. No tests/workflows were run and no PASS is claimed. This is a tool-capability blocker, not a failing workflow.

**Required next action:** owner manually dispatches [the workflow](https://github.com/a7367reza/Catalog/actions/workflows/f1-provisioning-installer.yml) on `main`; confirm exact tested SHA against current main; inspect all relevant jobs and preserve logs/artifacts. Then continue the C8.1 per-object Runtime capability/global wait graph. Do not enable the feature flag or start Category Transfer.

No DB access, local Working Tree inspection, code/SQL/migration/Installer/role/grant/trigger/key/flag/deployment changes. C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved.


## 2026-12-07 — F1 acceptance run failed; remediation gates identified

Owner dispatched [F1 run 47775733191](https://github.com/a7367reza/Catalog/actions/runs/47775733191) on exact main SHA `1178f1268056ecb0d3a86c235e7fc185f3711c91`. All three jobs failed: (1) synthetic Installer static suite 6/8 passed, with manifest stale for migration-0050's `catalog_product_category_assignment_insert_guard_fn` body (manifest 58145..., source d0ca...); (2) Django `manage.py check` rejected five Commerce Index names over Django's 30-character limit, so signed tests did not run and real-schema adapter E2E was skipped; (3) real migrated-schema migrations completed through Catalog 0050 but Installer Verify failed on the same hash mismatch, so real signed-command suite skipped. No run artifacts were uploaded.

Next: establish whether any v5 Installer estate exists before altering its manifest checksum. If v5 may exist, preserve its package and design a pinned forward upgrade (likely v6); do not silently replace v5 in place. Add a new Commerce migration to rename the five indexes; never edit 0001. Then rerun and inspect complete signed SQL + Django Runtime adapter E2E evidence. Detailed report: [F1 acceptance failure analysis](../reports/CATALOG_C8_1_F1_ACCEPTANCE_FAILURE_ANALYSIS_2026-12-07.md).

No implementation/DB/security changes or tests in this review pass; C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved. Feature flag remains disabled.

## 2026-12-07 — F1 Installer v6 versioning checkpoint

The latest current-main F1 acceptance run `47775733191` failed: v5 manifest/source drift for the migration-0050 trigger body and five Commerce Django Index names exceeding 30 characters. The signed-command SQL tests and Django Runtime adapter E2E were skipped/not reached.

Owner approved the conservative v6 direction because installed-v5 estate status is unknown. Preserve the entire v5 package as immutable. Critical source finding: a naïve v6 predecessor verification against frozen v5 will fail on a legitimate v5 estate after migration 0050 has replaced `catalog_product_category_assignment_insert_guard_fn`. V6 needs a one-time exact compatibility preflight for that single known body replacement, strict checks for every other v5 object, and final v6 verification without a legacy exception. See [v6 versioning design review](../reports/CATALOG_F1_INSTALLER_V6_VERSIONING_DESIGN_REVIEW_2026-12-07.md).

The Commerce names must be fixed through a new reversible migration and model-state update; do not edit `commerce/migrations/0001_initial.py`. No implementation/tests/DB access occurred in this checkpoint. GitHub API-only; local Working Tree not inspected. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved; feature flag OFF.

**Next action:** close the exact v5 predecessor compatibility contract and its acceptance matrix before changing Installer SQL or manifest. Then implement/test the Commerce migration separately.

## 2026-12-07 — v6 predecessor contract completed

Detailed design: [F1 Installer v6 Pre-upgrade Compatibility Contract](../design/F1_INSTALLER_V6_PREUPGRADE_COMPATIBILITY_CONTRACT.md). The design now specifies exact v5 checksum/history checks, migration-0050 gate, exact one-function compatibility overlay, strict verification of all other v5 properties, final v6 verification, and disposable-PostgreSQL acceptance tests.

Critical runner constraint: roles and objects phases are separate transactions. To avoid partial role changes on a failed upgrade, v6 must keep roles/memberships identical to v5 unless a separately approved runner transaction redesign is introduced. The verifier's restore-equivalent allow-list must be read from the selected verification manifest, not the current package manifest.

No implementation or tests were performed. No database or deployment touched. GitHub API-only; local Working Tree not inspected. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved; feature flag OFF. Next: owner approval of security-sensitive implementation plan; Commerce migration remains separately scoped.


## 2026-12-07 — F1 Installer v6 implementation in progress

Owner authorization is in place. Isolated branch: `f1/installer-v6-implementation`; checkpoint commit: `75b36710c6d0619a706407591e0222e065892f23`. The branch preserves the v5 predecessor package and implements the one-function migration-0050 compatibility preflight, v6 verification/state transition, no-role-delta requirement, and added synthetic/real-schema test coverage.

Run [47793461385](https://github.com/a7367reza/Catalog/actions/runs/47793461385) failed; synthetic and real-schema artifacts were retrieved and reviewed. Follow-up fixes address legacy pre-0050 fixtures, v6 test SQL, temporary package contents, and failure propagation/diagnostics. At the time of this historical handoff snapshot, run [47798720189](https://github.com/a7367reza/Catalog/actions/runs/47798720189) was pending; its completed result is recorded below and supersedes this pending status.

**Historical next action (superseded):** inspect the pending run. See the completed follow-up section below for its result and the remaining integrated acceptance gate. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved.


Draft implementation review is tracked in [PR #21](https://github.com/a7367reza/Catalog/pull/21). This was an intermediate poll before run [47798720189](https://github.com/a7367reza/Catalog/actions/runs/47798720189) completed on code commit `75b36710c6d0619a706407591e0222e065892f23`; see the follow-up result below.


## F1 Installer v6 follow-up — 2026-12-07

Run [47798720189](https://github.com/a7367reza/Catalog/actions/runs/47798720189) completed on code SHA `75b36710c6d0619a706407591e0222e065892f23`: static tests, synthetic PostgreSQL Installer tests, and real Django-migrated-schema Installer tests passed. The real-schema run completed CLI install/verify/re-install/verify and Phase 4 integration tests. Artifacts: `16050712730` (synthetic) and `16050243255` (real schema).

The Django job failed at `manage.py check` on the five Commerce `models.E034` index names; independent signer and Runtime adapter E2E were skipped. Commerce PR #19 remains Draft/unmerged despite its scoped forward/reverse migration, Django checks and 2/2 model tests passing. Installer PR #21 remains Draft. Overall F1 acceptance is BLOCKED / NOT ACCEPTED pending normal review/integration of #19 and a full exact-SHA rerun. Do not suppress system checks, merge/deploy Installer v6, or enable `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED`. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved.


## Commerce review gate update — 2026-12-07

PR #19 is now Ready for review, open and unmerged. Both focused PostgreSQL runs 47786600086 and 47786977943 passed; exact changed-file enumeration confirms `commerce/migrations/0001_initial.py` is untouched. No merge or target database operation occurred. Await owner review/merge before integrating Commerce into the Installer v6 branch. PR #21 remains Draft; full F1 acceptance remains BLOCKED / NOT ACCEPTED.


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


## 2026-12-07 — Verified handoff refresh

**Repository:** `a7367reza/Catalog`  
**Official base:** `main` at `5a6ccd019de8115b7799a325c15b81fc1606a818`  
**Active work branch:** `f1/installer-v6-implementation`  
**PR:** [#21](https://github.com/a7367reza/Catalog/pull/21), OPEN / DRAFT / NOT MERGED.  
**Last observed branch head before this documentation batch:** `395c3c2036745c6c8a8977394f536ee854774205`.

### Verified progress

- F1 Installer v6 + Commerce integrated workflow [47805569218](https://github.com/a7367reza/Catalog/actions/runs/47805569218) is SUCCESS; all three jobs passed on tested code SHA `31435d741c205c68a2c12af369c26033e4314220`.
- Comparing tested SHA to the then-current branch head found only the workflow file and documentation changes; application source, migrations, Installer SQL, manifest and test source were unchanged.
- This closes the integrated CI gate for the tested Installer v6 + Commerce source scope only. It does not close Catalog C8.1/C8.2/C8.3/C9 or authorize target DB / staging / production activity.
- Durable C8.1 evidence includes the exact post-0050 inventory, 171-FK map, 45 partial-index writer/test map, Product initial-assignment/Category Transfer writer trace, and signed Product-create verifier/trigger trace.

### Current blockers and stop lines

- C8.1 remains OPEN / BLOCKING — NO-GO. The ordinary Django row-lock privilege issue, full per-object Runtime capability model, routine EXECUTE/PUBLIC ACL disposition, sequence consumers/privileges, trigger-dependent writes, and concrete deferred-FK/unique-index wait graph remain open.
- 11 referential SCCs are not evidence of deadlocks. Do not add concurrency tests without a concrete uncovered wait edge and transaction-path hypothesis.
- DQ-10 remains unresolved; no Runtime grant architecture is approved by this checkpoint.
- C8.2 Category Transfer lifecycle remains blocked; no SUBMIT/DECIDE/APPLY workflow implementation should start.
- `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`. No target DB, grant, role, key, feature flag, staging/production or deployment operation is authorized.
- Do not merge PR #21 without separate explicit owner authorization.

### Next bounded action

Complete a read-only per-object Runtime capability / sequence / routine matrix, reconciled to current Django writers and trigger paths, then present the unresolved alternatives for owner decision. See [C8.1 Runtime capability reconciliation checkpoint](../reports/CATALOG_C8_1_RUNTIME_CAPABILITY_RECONCILIATION_CHECKPOINT_2026-12-07.md).

No tests/workflows ran for this documentation batch; no code, SQL, migration, DB, role/grant, key or deployment changed. GitHub API-only; local Working Tree not inspected.

## 2026-12-07 — C8.1 sequence / routine reconciliation handoff

Active branch: f1/installer-v6-implementation  
PR: [#21](https://github.com/a7367reza/Catalog/pull/21), OPEN / DRAFT / NOT MERGED.  
Branch head before this documentation batch: 09453901ba7930326064b384654aee3c471c4b48.

### Newly completed read-only work

- Mapped all 49 captured Catalog/Measurement identity sequences to their owning table and source-observed insert consumer. See [the 49-row CSV](../reports/data/CATALOG_C8_1_SEQUENCE_CONSUMER_RECONCILIATION_2026-12-07.csv).
- Reviewed all five routines outside the 88 non-internal trigger-attached function set: three helper functions invoked by attached triggers, two residual trigger functions after replacement/table removal.
- Reconciled the F1 Installer's actual role boundary: Runtime has a single signed Product-create EXECUTE entrypoint; verifier and initial-history writer are separate NOLOGIN roles; only the history writer has explicit USAGE on the ProductCategoryAssignment identity sequence.
- Identified a decision-record mismatch: F-01 is documented as the competing Runtime-signed API vs separate Governance executor trust boundary; DQ-10 remains referenced as unresolved, but no dedicated DQ-10 file exists in the reviewed docs/decisions/ directory. Do not assume these identifiers are identical.

### Still blocking

- Per-operation table/column privileges and lock-target proof for every ordinary service.
- Positive ordinary Django workflow acceptance under the intended least-privilege non-owner principal.
- Exact helper EXECUTE needs, PUBLIC/default ACL disposition and cleanup/reverse-migration review for orphan routines.
- Full per-index writer/error/savepoint/test/run map for all 45 partial unique indexes.
- Concrete deferred FK/COMMIT/ROLLBACK wait analysis for 171 source FKs and two inbound Commerce edges.
- Owner decision on F-01 / DQ-10 before generalizing the Runtime write architecture.

C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked. F1 integrated CI remains PASS at the tested code snapshot only; no target DB or production readiness is implied. CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0.

No tests/workflows ran for this source/documentation batch. No application code, SQL, migrations, database, roles, grants, ACLs, keys, or deployment changed. Do not merge PR #21 without separate explicit authorization.


## 2026-12-07 — ORM row-lock callsite inventory handoff

A source scan of the active branch found 73 explicit Django select_for_update() callsites across 12 modules. The full row-level source map is [here](../reports/data/CATALOG_C8_1_ORM_SELECT_FOR_UPDATE_CALLSITE_MAP_2026-12-07.csv), with analysis [here](../reports/CATALOG_C8_1_ORM_ROW_LOCK_CALLSITE_INVENTORY_2026-12-07.md).

**Do not treat this as a completed lock graph.** The CSV maps base queryset expressions; joined rows selected by default FOR UPDATE, dynamic model classes, trigger/raw SQL locks and cross-app MediaAsset/MediaDerivative targets still need expansion. Assign every resulting relation lock to Runtime, fixed verifier, trigger owner, or owner/migrator before proposing a privilege. The existing verifier column UPDATE grants do not make ordinary Runtime ORM calls work.

No tests/workflows ran; no code or security changes occurred. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked. Next: expand dynamic/joined/trigger locks and complete the caller-specific capability matrix.


## 2026-12-07 — C8.1 lock-target expansion handoff

Added [C8.1 Lock-Target Expansion Checkpoint](../reports/CATALOG_C8_1_LOCK_TARGET_EXPANSION_CHECKPOINT_2026-12-07.md). The read-only pass expanded dynamic typed AttributeValue and publication/authorization model families; confirmed Catalog media services lock cross-app MediaAsset and MediaDerivative rows; traced Catalog trigger SQL locks in 0038–0050 and MeasurementUnit revision-trigger writes; and distinguished the Installer's fixed SECURITY DEFINER lock path from ordinary Django service locks.

**Newly concrete:** Category Transfer trigger paths lock Category, Product, Transfer, authority Assignment and Actor rows; GTIN and typed AttributeValue triggers lock additional identity/revision/value rows; Measurement revision triggers update MeasurementUnit counters/pointers. Invoker trigger functions require the effective transaction principal to satisfy their lock/write privileges. Cross-app media relations are not in the 49-table Catalog/Measurement inventory.

**Still blocking:** complete generated-SQL capture for default FOR UPDATE querysets; exact closed-set expansion of all dynamic publication/relationship/owner model registries; Commerce inbound writer and transaction paths; caller-specific relation/column privileges; negative direct-DML proof for any lock-only UPDATE proposal; canonical DQ-10 record reconciliation with F-01. No tests/workflows ran; no code/security behavior changed. C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked; PR #21 OPEN / DRAFT / NOT MERGED; no merge or deployment authorization.


## 2026-12-07 — Dynamic registries and Commerce FK handoff

Added [C8.1 Dynamic Registry and Commerce FK Expansion](../reports/CATALOG_C8_1_DYNAMIC_REGISTRY_COMMERCE_FK_EXPANSION_2026-12-07.md). Publication's nine revision target classes, Relationship's three endpoint levels, and Authorization's explicit scope-target allowlist are source-level closed. Commerce inbound FKs are now recorded: StoreProduct → Catalog ProductVariant and CommercialPackage → Catalog VariantPackage (both PROTECT). These are FK/key-share dependency edges, not direct ORM row-lock callsites. CommercialPackage same-variant validation relies on `full_clean()`; race safety is not proven. Inventory remains deferred.

PR #21 is not merged yet. Current Draft head has no CI check runs/status contexts and no review records; the integrated pass is tied to the earlier tested code SHA. Since the owner delegated merge timing, proceed to merge only after exact-head relevant CI and review evidence. No new user approval is needed at that point.

No tests/workflows ran; no application code, SQL, roles, grants, ACLs, keys, flags, database or deployment changed. C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked.


### Commerce writer-path clarification

A follow-up source check found Django admin registrations for all Commerce models and no dedicated `commerce/services.py`; existing Commerce tests do not prove FK concurrency or CommercialPackage same-variant race safety. Storefront `add_product/product_edit` use the separate legacy `stores.models.Product` table, not `commerce.StoreProduct` or `catalog.Product`. Therefore, the Commerce → Catalog FK path must be investigated through admin/model writes and any verified external callsites; legacy storefront Product views are not evidence for that path. See section 8 of the linked dynamic registry / Commerce FK report.


## 2026-12-07 — DQ-10-B authority correction and current handoff

The consolidated decision register explicitly records **DQ-10-B — APPROVED (2026-11-22)**: typed operation/table-specific SECURITY DEFINER lock coordinators and signed write operations, fixed safe search_path, non-login verifier ownership, locks held in the caller's transaction, post-lock revalidation, exact Runtime EXECUTE grants, and verifier-owned trigger-maintained writes. Broad table UPDATE grants must not be used merely to support ORM select_for_update().

This supersedes stale handoff statements that DQ-10 was unresolved or that no canonical DQ-10 record existed. F-01 and DQ-10-B remain distinct identifiers; where older F-01 candidate alternatives conflict, approved DQ-10-B governs. Remaining work is implementation/contract reconciliation, not a request for an owner choice between those alternatives.

**Still blocking:** map every ORM/trigger/FK lock operation to a typed fixed coordinator and signed mutation; prove trigger-maintained writes execute through verifier-owned paths; capture the global cross-app/deferred-FK/unique wait graph; close sequence/routine ACLs; demonstrate positive workflows and denied direct DML under exact non-owner roles. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked. PR #21 stays Draft pending exact-head CI and review. No tests ran in this documentation-only update; no application/security/database behavior changed.


## 2026-12-07 — C8.1 operation coverage handoff

See [Operation-to-Coordinator Coverage Matrix](../reports/CATALOG_C8_1_OPERATION_COORDINATOR_COVERAGE_MATRIX_2026-12-07.md): all 73 ORM row-lock callsites are grouped into 12 logical operation families. Only signed Product Create currently has evidenced fixed Runtime entrypoint coverage. Remaining service families, trigger side effects, Media/Commerce dependencies and commit-time implicit waits remain open. Descriptive coverage IDs in the matrix are not SQL function names.

Next: freeze typed contracts for each operation (identity arguments, Actor binding, scope, lock order, post-lock revalidation, signed mutation, Audit/Outbox transaction, verifier owner, exact EXECUTE); then capture joined-row SQL and target only uncovered deferred-FK/unique schedules. Keep C8.2 blocked. No tests ran; no code, SQL, role, grant, ACL, key, flag, database or deployment changed. PR #21 remains OPEN / DRAFT pending exact-head CI/review.


## 2026-12-07 — Typed AUTH / Revision / Publication contract handoff

Read [C8.1 Typed Operation Contract Freeze — AUTH, Scope, Revision and Publication](../reports/CATALOG_C8_1_TYPED_OPERATION_CONTRACTS_AUTH_REVISION_PUBLICATION_2026-12-07.md) before designing SQL adapters. It decomposes Scope create, Role grant/revoke, 12 Revision mutations, and Publication Group create/publish. The labels are semantic operation IDs, not existing SQL routine names.

Do not proceed directly to implementation. First resolve the grant/revoke Assignment lock-order mismatch, Scope authority races, non-uniform Revision lock order, Audit/Outbox contract gaps and Publication trigger/pointer ownership. Capture generated SQL for default joined FOR UPDATE paths and map each operation to the global deferred-FK/unique/trigger wait graph. Then design positive/negative two-connection acceptance under the exact non-owner Runtime identity. Preserve DQ-10-B; no broad UPDATE grants or generic lock APIs.

At the live baseline before this documentation update, main was `5a6ccd019de8115b7799a325c15b81fc1606a818` and PR #21 head was `26f73a2ab4814ed6b9212c5cd9390256b252fbd7`. PR #21 was OPEN / DRAFT with no exact-head pull_request workflow runs, combined status contexts or review records; its body had stale earlier HEAD metadata. Recheck the live head after the documentation commits. No tests or generated SQL capture ran; no application/security/database behavior changed. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked.


### Audit / Outbox evidence refinement — 2026-12-07

`catalog/services/audit.py::record_catalog_event` is transaction-atomic and creates/reuses both immutable `CatalogAuditEvent` and idempotent `CatalogOutboxEvent` records. Scope creation, Role grant/revoke and Publication Group create/publish call it. Do not treat Audit/Outbox pairing as absent for those paths. Instead, identify required event coverage missing from Revision creation and prove the paired write path is verifier-owned under the DQ-10-B boundary. The typed-contract report includes the corrected evidence. No tests ran and no application/security behavior changed.


## 2026-12-07 — AUTH / Scope lock-graph handoff

Read [C8.1 AUTH / Scope Lock-Graph Reconciliation and SQL Capture](../reports/CATALOG_C8_1_AUTH_SCOPE_LOCK_GRAPH_RECONCILIATION_2026-12-07.md). Do not repeat the previous unsupported inference that Grant's different Assignment acquisition order is itself a deadlock: both Grant and Revoke lock the target Scope first, and their target/authority rows belong to different users. A cross-scope Grant waiting on a revoked authority still needs an explicit two-connection revalidation test.

Existing source tests already cover multiple Scope/Assignment concurrency schedules, but the current F1 workflow's explicit Django test command selects only the Revoke lock-order class plus signed Product-create tests. Two SQL-capture tests were added to `catalog/test_governance.py`; they are not run or CI-wired yet. Next: wire Scope/Batch/Attribute/SQL-capture tests into PostgreSQL CI; add Grant-vs-authority-Revoke and User active-state schedules; run exact-head tests. Preserve DQ-10-B and do not broaden Runtime grants. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked.
## 2026-12-07 — Authorization / Scope PostgreSQL CI selection

Latest branch commit for the workflow change: `aa895b0b4c8800d2e71a280606e8250cc8cdd46c`. The active F1 PostgreSQL Django command now selects `CatalogAuthorizationGeneratedSqlTests`, `CatalogBatchPermissionAssignmentLockOrderTests`, `CatalogScopeAssignmentLockOrderTests`, `CatalogAttributeScopeLockOrderTests`, and `RevokeCatalogRoleLockOrderTests`, plus existing signed Product-create suites. Exact run [47826406190](https://github.com/a7367reza/Catalog/actions/runs/47826406190) was still in progress at checkpoint authoring; verify its final jobs and Django log before claiming acceptance.

Next bounded work: implement the cross-Scope Grant-vs-authority-Revoke two-connection schedule for both linearization orders and audit/outbox state; separately settle the grantee active-state precondition contract. Do not add User locks or change runtime authorization until User lifecycle lock paths and DQ-10-B are reconciled. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked. No runtime/security/database/deployment changes.
## 2026-12-07 — PostgreSQL CI fixture correction

The expanded F1 run [47826406190](https://github.com/a7367reza/Catalog/actions/runs/47826406190) failed in Django test class setup due to a test-only undefined `CatalogScopeType` symbol; both Installer jobs passed and 44 selected Django tests passed. Fixed the fixture to use `"GLOBAL"`. Also added `catalog/test_governance.py` and `catalog/services/authorization.py` to the F1 workflow push path filter. Reran failed Django job (attempt 2, job `146667949477`) and triggered full workflow [47830617995](https://github.com/a7367reza/Catalog/actions/runs/47830617995) on exact HEAD `96ae974643954feb6d53085c72604d16f336fc6d`; outcomes were pending/running at report time. See `docs/reports/CATALOG_C8_1_POSTGRES_CI_FAILURE_DIAGNOSIS_2026-12-07.md`. Do not mark accepted until exact-head CI is green. C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked.


## 2026-12-07 — Cross-Scope Grant / authority-Revoke schedules

The second attempt of run [47826406190](https://github.com/a7367reza/Catalog/actions/runs/47826406190) failed because the SQL-capture fixture still referenced unimported CatalogScopeType.CATEGORY after only the GLOBAL reference had been corrected. The 44 other selected Django tests passed; both Installer jobs passed; signer comparison and real-schema adapter E2E were skipped. Both fixture values are now string literals, and no CatalogScopeType references remain in catalog/test_governance.py.

Added two TransactionTestCase PostgreSQL schedules on source commit 63e4c123bb6dfbe8db6ed58d81aaa2cffef36f10:
1. Revoke-first: grant waits on grantor's Global Admin Assignment and is denied after a second Global Admin commits revocation.
2. Grant-first: revoke waits on the grantor's locked Global Admin Assignment; grant commits before revocation.

Both tests use separate connections, Events, PostgreSQL wait-state observation, and assert Assignment plus Audit/Outbox results. They are implemented but unexecuted. Exact-SHA full workflow [47832042085](https://github.com/a7367reza/Catalog/actions/runs/47832042085) was pending at last poll. Inspect all job logs before claiming PASS. The earlier run 47830617995 does not test current HEAD; run 47831884758 was cancelled after a newer commit.

Next: validate exact-head CI; fix concrete test failures only; trace User lifecycle writers and settle whether Grant's pre-lock grantee is_active check is a request-start precondition or requires linearization. Do not add User locks or change runtime authorization without that analysis. C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked; PR #21 OPEN / DRAFT / NOT MERGED. No runtime/security/database/deployment changes; CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0.


## 2026-12-07 — User active-state contract and CI queue

Reviewed accounts.User, UserManager, UserAdmin, make_superuser, account profile/auth views and Catalog bootstrap command. is_active is a plain BooleanField; no custom lifecycle service exists. Admin updates use the default ModelAdmin save path; make_superuser reactivates a user without an explicit User row lock. The Catalog bootstrap command's User lock is specific to initial Catalog-admin creation and is not a general lifecycle protocol. No safe User/Scope/Assignment lock order is established.

Grant's grantee is_active check remains before Scope/Assignment locks. Keep semantics OPEN: decide whether it is a request-start precondition or must be linearized with account deactivation/reactivation, after defining the lifecycle write path. Do not add a User lock or change authorization behavior yet.

The two cross-Scope Grant/Revoke schedules are implemented in catalog/test_governance.py but remain unexecuted. Exact workflow [47832412144](https://github.com/a7367reza/Catalog/actions/runs/47832412144) was pending with no jobs at latest poll. It targets trigger commit 3775c29f9b233e8d871c54f8b9b8688e1e4491e6; latest source/test implementation commit is 63e4c123bb6dfbe8db6ed58d81aaa2cffef36f10. No PASS is claimed. C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked; PR #21 OPEN / DRAFT / NOT MERGED.


## 2026-12-07 — Cross-Scope Grant/Revoke CI completed successfully

Full workflow [47832412144](https://github.com/a7367reza/Catalog/actions/runs/47832412144) is **SUCCESS** on tested SHA 3775c29f9b233e8d871c54f8b9b8688e1e4491e6, containing source/test commit 63e4c123bb6dfbe8db6ed58d81aaa2cffef36f10. All three jobs passed: selected Django/PostgreSQL suite 48 tests OK (both new cross-Scope Grant/Revoke schedules pass); real-schema Django adapter E2E 2 tests OK; real Django-migrated-schema Installer 318 tests/job SUCCESS; synthetic-schema Installer 368 tests/job SUCCESS.

The test execution gap is closed. User.is_active remains an open contract question because there is no coordinated account lifecycle writer/lock order. Do not introduce User locking or alter runtime behavior without an approved design. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked. PR #21 remains OPEN / DRAFT / NOT MERGED with no submitted reviews. No runtime/security/database/deployment changes; CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0.


CI skip accounting: the selected Django/PostgreSQL suite had no skips (48 tests), and adapter E2E had 2 tests OK. One real-schema Installer test is expectedly skipped because PostGIS is installed (negative test needs a server without it); one synthetic-schema test is expectedly skipped because it requires the real migrated-schema fixture tested by the separate real-schema job. All three jobs concluded SUCCESS. Detailed evidence is in the CI diagnosis report.


## 2026-12-07 — C8.1 Audit / Outbox typed coordinator contract

Added [C8.1 Audit / Outbox Typed Coordinator Contract Reconciliation](../reports/CATALOG_C8_1_AUDIT_OUTBOX_TYPED_COORDINATOR_CONTRACT_2026-12-07.md).

The current Django `record_catalog_event` helper validates a closed event registry and semantic row bindings, then atomically creates/reuses an immutable Audit row and idempotent Outbox row sharing one event UUID. This is not yet a verifier-owned Runtime boundary. Revision-create event calls remain non-uniform/missing. No dedicated Outbox dispatcher/worker was found in the current branch tree; claim/lease/retry/ack and worker privileges remain undefined and are not authorized.

Existing Django Audit/Outbox tests were inspected but not run. No code, SQL, migration, role/grant/ACL, key, flag, target DB or deployment changed. `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked; DQ-10-B remains approved.

**Next:** complete per-operation event coverage for Revision, Review, Media, Measurement, Attribute Value, Relationship and Variant Package operations; treat any delivery worker as a separate decision and acceptance track.

 
## 2026-12-07 — Domain mutation Audit / Outbox coverage

Added [C8.1 Domain Mutation Audit / Outbox Coverage Matrix](../reports/CATALOG_C8_1_DOMAIN_MUTATION_AUDIT_OUTBOX_COVERAGE_2026-12-07.md). The service-level matrix confirms current event callsites for Review transitions, lifecycle submission/application, publication group/revision publication, and Media Usage add/remove. Category Transfer's event specs are registry-only because the service module contains lock/leaf helpers, not a workflow. Attribute Value, Relationship, Variant Package and most draft construction writes have no helper callsite/spec. Media ingestion/rights review have no explicit events. The signed Product Create adapter calls the fixed SQL consume API, so its SQL ledger/outcome must be separately classified before deciding whether a second audit append is needed.

No approved audit-boundary policy for all draft/value mutations was found in the reviewed decision register. No automatic event expansion is justified. Tests/workflows were not run; no code, SQL, migration, roles/grants, keys, flags, target DB or deployment changed. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10-B remains approved.

**Next:** resolve audit-boundary policy and classify Product Create SQL audit-equivalent evidence before finalizing any new event contracts.


## 2026-12-07 — Signed Product Create SQL Audit / Outcome Reconciliation

Added [C8.1 Signed Product Create SQL Audit / Outcome Reconciliation](../reports/CATALOG_C8_1_SIGNED_PRODUCT_CREATE_SQL_AUDIT_OUTCOME_RECONCILIATION_2026-12-07.md).

The Installer v6 path records append-only command, nonce and outcome rows in one caller-owned transaction. A deferred constraint requires the full triplet. Runtime can execute only the signed consume function and has no direct ledger table/API access. This is a security-command audit trail for successful execution, not a Catalog domain Audit/Outbox event; no Product-created event or delivery worker exists on this path. Failed/aborted attempts do not leave committed ledger records. The adapter does not and must not append a second event after the SQL operation returns.

Verified Actions run [47832412144](https://github.com/a7367reza/Catalog/actions/runs/47832412144): all three PostgreSQL 18 jobs succeeded on tested code SHA `3775c29f9b233e8d871c54f8b9b8688e1e4491e6`. Compare to current branch HEAD `38b0aa816ff82ef8f9b59891d2ed4f87e6b1d979` is 32 ahead / 0 behind and the delta contains documentation-only paths. No tests were run in this documentation pass; no code, SQL, migration, role/grant/ACL, key, flag, target DB or deployment changed. `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`.

**Current gate:** Product Create SQL audit/outcome classification DONE; draft/value and Product-created domain-event policy remains OPEN where a concrete business/downstream requirement must be established. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.

**Next:** continue the global C8.1 per-object Runtime capability, routine/sequence ACL, trigger-write and cross-transaction wait-graph acceptance work. Do not close C8.1 or begin C8.2 based on this narrow path.


## 2026-12-07 — Runtime effective-privilege verifier gap

Added [C8.1 Runtime Effective-Privilege Closure — Manifest and Verifier Gap](../reports/CATALOG_C8_1_RUNTIME_EFFECTIVE_PRIVILEGE_VERIFIER_GAP_2026-12-07.md).

Installer v6 compares explicit Runtime ACL entries and PinMarket memberships, but its effective negative checks do not cover the full 49-table / 49-sequence / 93-routine Catalog + Measurement inventory. The disposable post-0050 capture shows Runtime 0/49 table privileges and 0/49 sequence privileges, but 93/93 routine EXECUTE via default PUBLIC behavior. The manifest has eight domain tables and the verifier has no sequence denied-kind. This is a verifier acceptance gap, not proof of broad table DML in the captured schema.

Three scalar helpers are used by invoker-security triggers; two orphan routines need reverse-migration review. Do not blanket-revoke PUBLIC EXECUTE. The next bounded task is a manifest-driven effective privilege verifier with PUBLIC/default-ACL drift tests, preserving read-only verify behavior.

No code, SQL, manifest, test, role, grant, ACL, key, feature flag, target DB or deployment changed; no tests were run in this source-only pass. `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.
