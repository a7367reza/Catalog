# PinMarket Catalog Master Roadmap

> **Canonical project roadmap and sequencing document.** This file is the sole authoritative roadmap.
>
> **Mandatory maintenance rule:** update this file after every completed or materially changed stage, implementation batch, verification gate, architectural decision, newly discovered blocker, or scope change. Record the exact commit, test evidence, changed status, remaining blockers, and next authorized action. Do not leave the roadmap describing an earlier checkpoint after the underlying work has moved.
>
> **How to use this file:** start here before doing Catalog/Commerce/F1 work. Use the stage-specific source documents linked below for the detailed contract, decision, implementation steps, and acceptance criteria. This roadmap is the navigation and sequencing source of truth; it does not override owner-approved decisions or detailed technical contracts.

**Repository:** `a7367reza/Catalog`  
**Official branch:** `main`  
**Roadmap last reconciled:** 2026-12-08  
**Earlier evidence checkpoint (2026-12-05):** C8.1 focused PostgreSQL schedules are recorded in `docs/reports/CATALOG_LOCK_ORDER_SCHEDULE_COVERAGE_2026-12-05.md`: rows 2/4/5/7/8/10/11 have passing execution evidence; rows 1/3/9 have scoped structural closure. Direct-DML typed-value trigger proof passed in Actions run `47561078279` after migration 0048. The newly identified AttributeValueChoice trigger inversion was corrected in migration 0049; its focused MODEL direct-DML schedule passed in Actions run `47562430745` (1 test, PostgreSQL 18.6 / PostGIS 3.6.4). The tested migration/test blobs are integrated into the active branch. C8.1 remains OPEN on the remaining global implicit-wait graph and Runtime/verifier gates. The populated-data SaleUnit migration proof remains recorded in status/README.  
**Latest evidence checkpoint (2026-12-06):** The post-0050 inventory was captured from a disposable PostgreSQL 18.6 / PostGIS 3.6.4 database after applying Catalog 0001–0050 and Measurement 0001–0004. It reports 171 initially deferred Catalog/Measurement FKs, 11 referential SCCs, two inbound deferred Commerce-to-Catalog FKs, 45 partial unique indexes, 49 sequences, and 93 routines with effective EXECUTE under the synthetic Runtime identity through PUBLIC EXECUTE. The synthetic Runtime has no effective table or sequence privileges. This is not an actual target Runtime proof and does not establish an approved deployable grant model. See `reports/CATALOG_C8_1_POST_0050_EVIDENCE_2026-12-06.md` and `reports/CATALOG_C8_1_POST_0050_LOCK_GRAPH_INVENTORY_2026-12-06.md`.  
**Current high-level disposition (2026-12-06):** C8.1 remains OPEN / BLOCKING on the global actual-schema lock/wait graph, direct-DML dispositions, signed verifier integration and effective non-owner Runtime privileges; rows 6/12 remain blocked. C8.2 must not start. F1 Stage 8/B9 also remains OPEN; Catalog is not yet an end-to-end production/release-complete product.
**Latest implementation checkpoint (2026-12-08, local evidence):** The effective-privilege verifier is implemented in Installer v6 (v5 frozen; no v7). **Owner decision (2026-12-08): the normal verifier is fail-closed.** Any effective Runtime access not yet compatible with the approved policy (direct grants, PUBLIC, role membership / inheritance, column-level grants; tables, sequences, routines) keeps the security result at `OPEN / BLOCKING — NO-GO`: `verify` prints that banner and exits 4, never prints a security pass (`--integrity-only` prints NOT EVALUATED), and needs no GUC; PUBLIC / membership / column-level access is also an integrity failure. Today there are **92 open findings** (87 trigger functions + 3 nested helpers + 2 orphans; 1 of the 88 attached trigger functions is closed by the Installer); direct Runtime grants add more (the approved `provision_runtime_v1.sql` adds 6 table findings → 98). Table/sequence DML policy and routine EXECUTE policy are separate manifest sections. Proven on PostgreSQL 18.6: a trigger function cannot be invoked directly and needs no EXECUTE to fire; a nested helper needs EXECUTE for the role that fires the trigger; the target helper design (no PUBLIC / Runtime EXECUTE, explicit EXECUTE for SECURITY DEFINER coordinator owners) works on the real schema but cannot be applied before the DQ-10-B coordinators exist ([design](design/CATALOG_C8_1_HELPER_EXECUTE_ARCHITECTURE_v1.md)). The two orphans were not removed. Nothing was revoked, granted or deployed. Local evidence only (PG 18.6 built from source); not pushed; no GitHub Actions run. Details: [gap report §11](reports/CATALOG_C8_1_RUNTIME_EFFECTIVE_PRIVILEGE_VERIFIER_GAP_2026-12-07.md); [93-routine reconciliation](reports/CATALOG_C8_1_ROUTINE_RECONCILIATION_2026-12-08.md). **C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.**  
**DQ-10-B reconciliation:** DQ-10-B is APPROVED (2026-11-22) in `docs/decisions/CATALOG_COMMERCE_DECISION_REGISTER.md` ([authority reconciliation](reports/CATALOG_C8_1_DQ10_B_AUTHORITY_RECONCILIATION_2026-12-07.md)). Earlier entries that say "DQ-10 unresolved" are superseded for the architecture selection only; coordinators, per-operation EXECUTE surface and workflow proof remain open, so approval does not close C8.1.  

## Repository provenance and evidence boundary

The official repository is `a7367reza/Catalog`, and its official branch is `main`. The repository was initialized from a snapshot of the legacy `reza-7367/pinmarket-product` source at baseline commit `6b3a3679f6cb15c7c270d6f660a44c1c2bbb66f0`; the legacy Git history and branch refs were not carried into this repository. References below to the legacy repository, its feature branch, legacy commit SHAs, and GitHub Actions runs are retained as historical evidence only. They must not be represented as current-repository runs or current branch state.

**Historical evidence from the legacy repository. Not independently verified against the current `a7367reza/Catalog` main snapshot.** This label applies to legacy Actions links, run IDs, artifacts, and commit-specific test claims retained in this roadmap. Current code presence and current-repository execution evidence must be verified independently. No tests or workflows were run as part of this documentation task.

The historical branch and commit details in dated evidence entries are preserved for provenance; they are not instructions to continue work on the legacy repository or branch.

---

## 1. Rules for status, evidence, and authority

### 1.1 Status vocabulary

| Status | Meaning |
|---|---|
| **DONE — verified** | The defined work is implemented and the required evidence for this stage is recorded. The exact scope of verification must still be stated. |
| **IMPLEMENTED — acceptance pending** | Code or design work exists, but the complete stage acceptance criteria have not yet been demonstrated. |
| **DESIGN APPROVED — implementation pending** | Owner-approved architecture exists; implementation and verification have not been completed or authorized. |
| **IN PROGRESS** | Work is actively being executed; list the exact open items. |
| **BLOCKED** | Work cannot safely proceed until a named dependency, evidence item, or decision is resolved. |
| **DEFERRED / OUT OF SCOPE** | Intentionally postponed; do not start it as part of another stage. |
| **NOT AUTHORIZED** | The action requires separate explicit authorization. Approval of a design is not operational authorization. |
| **HISTORICAL / SUPERSEDED** | Retained for provenance only; do not use as the current execution instruction where a later approved source supersedes it. |

A green focused test is not a full-suite result. A migration test is not a production migration. A functionally verified Installer is not a Staging/Production deployment. A design approval is not implementation approval.

### 1.2 Document and decision precedence

When sources conflict, use this order:

1. Explicit owner-approved decisions and the current decision register in `docs/decisions/`.
2. The latest approved, narrowly scoped technical contract or amendment in `docs/design/`.
3. The current Catalog/Commerce architecture baseline and dependency contracts.
4. Current implementation status and observed test/migration evidence in `docs/status/` and `docs/reports/`.
5. Historical audits, old proposals, old decision queues, and old runbooks are evidence only. They do not override later approved decisions or verified implementation addenda.

A later date or a later paragraph does not automatically supersede an earlier decision. Supersession must be explicit or supported by an approved decision/contract or verified implementation addendum.

**Important reconciliation already applied:** older sections of `CATALOG_IMPLEMENTATION_STATUS.md`, the SaleUnit reference audit, older code-boundary audits, and older decision-register paragraphs contain historical pending statements. The current DM-118 implementation addendum, SaleUnit ownership reconciliation addendum, current status checkpoint, and `DOCUMENT_INDEX.md` record the later migration and populated-data proof. Do not reopen that completed migration proof without a relevant code/migration change or a concrete new defect.

### 1.3 Mandatory update after every stage

At the end of each stage or coherent implementation batch:

1. Update the relevant detailed status/evidence document.
2. Update this root roadmap in the same documentation batch.
3. Record: stage status, exact scope changed, commit SHA, test command/scope/backend/result, skipped tests, and what was not proven.
4. Record new blockers and decisions without silently converting proposals into approved decisions.
5. Set one next action and link the exact source documents needed to execute it.
6. If no code/test was run, state that explicitly.
7. Do not repeat completed reviews or tests unless a relevant code, contract, migration, or environment change justifies them.

No Full Suite or GitHub Actions workflow should be started merely to refresh this document. Testing must follow the risk-based policy in `docs/status/CATALOG_IMPLEMENTATION_STATUS.md` and `../CHATGPT_WORKING_AGREEMENT.md`.

---

## 2. Executive checkpoint

| Workstream | Current status | What this means |
|---|---|---|
| Catalog core identities, taxonomy, attributes, revisions, publication, governance foundations | **IMPLEMENTED — acceptance is stage-specific** | A substantial implementation exists. Do not interpret this as proof that every end-to-end product workflow or every protected write path is production-ready. |
| Measurement and GTIN foundations | **IMPLEMENTED / focused evidence recorded** | Historical implementation and PostgreSQL hardening evidence are recorded in the status ledger. Only rerun relevant tests if affected code changes or a specific open gate requires it. |
| DM-118 canonical SaleUnit ownership | **DONE — focused migration proof and focused ownership tests passed** | Catalog owns canonical Variant SaleUnit; Measurement owns generic MeasurementUnit and conversion. Populated-data transfer proof passed in PostgreSQL 18 CI. Not a Full Suite or production deployment. |
| Catalog ↔ Commerce architecture | **APPROVED BOUNDARIES; remaining implementation/acceptance work** | Catalog owns canonical product identity; Commerce owns offers and commercial terms. Shared B2C/B2B market support is required, but wholesale party/offer design remains open. |
| F1 Stage 7 Installer / v6 compatibility acceptance | **V5 FROZEN; V6 + COMMERCE INTEGRATED ACCEPTANCE PASS (CI SCOPE)** | Full F1 workflow run [47805569218](https://github.com/a7367reza/Catalog/actions/runs/47805569218) passed all three jobs on tested SHA `31435d741c205c68a2c12af369c26033e4314220`: synthetic Installer, real Django-migrated-schema Installer, and Django/Signer/Runtime adapter E2E. This closes the prior Commerce `models.E034` integration blocker for that tested code snapshot; it does not close C8.1/C8.2/C9 or authorize production deployment. A later redundant run 47805710557 was still in progress at the latest poll.
| F1 Stage 8 B5/B8/B6/B7/B2/B10/B11 | **PARTLY IMPLEMENTED / OPERATIONAL EVIDENCE OPEN** | Implementation boundaries and policies exist, but real environment qualification, end-to-end proof, measured capacity and monitoring evidence remain. |
| F1 Stage 8 B9 | **OPEN — critical release blocker** | DM-108…DM-116 architecture is approved. Phase B implementation-level design is not closed; independent authority, Gate, Registry, Witnesses, restore and adversarial proof are not complete. |
| Inventory | **DESIGN TARGET APPROVED; IMPLEMENTATION DEFERRED** | DM-117 establishes a separate `inventory/` app. Detailed design, data migration plan and implementation gate remain. Do not start Inventory during the current Catalog completion work. |
| Stores / Cart / Orders / Logistics integration | **DEFERRED TO CONTROLLED INTEGRATION** | Shared-core contracts and source gaps are documented. Do not edit protected modules or duplicate their models as a shortcut. |
| Production release / signed Product Create | **NOT READY / NOT AUTHORIZED** | `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`; D4 and Staging/Production actions remain separately gated. |

### What is already established

- Canonical Catalog identity/revision and taxonomy/attribute foundations exist in the active branch.
- Catalog governance, publication, protected-write and lifecycle hardening have accumulated implementation and PostgreSQL evidence in the long status ledger.
- The measurement vocabulary/revision and GTIN lifecycle/hardening foundations have been implemented in earlier stages.
- DM-117 and DM-118 establish the current ownership boundaries.
- SaleUnit transfer is implemented through Catalog migration 0046/0047, Measurement 0004 and Commerce 0003; populated-data forward/rollback preservation was proven by the focused PostgreSQL 18 CI test.
- F1 Installer v5 has functional PostgreSQL 18 synthetic and real-schema verification.

### What still prevents calling the overall Catalog/F1 product complete

- Catalog acceptance must be completed against the current Blueprint and acceptance matrix, without confusing implemented foundations with finished end-to-end workflows.
- Category transfer execution through the signed verifier and remaining protected-write integrations still have open gates.
- Media is a private quarantine/rights-review foundation, not a complete production media platform.
- Wholesale seller/buyer party identity and wholesale offer contract are not finalized.
- F1 B5/B8 end-to-end and Staging qualification, B6 measured capacity, B7 monitoring, B2/B10/B11 platform preflight and B9 independent recovery remain incomplete.
- B9 Phase B still has blocking PB-01/PB-03/PB-07 and AR-01…AR-06 findings and requires independent review.
- No production rollout, D4, or feature-flag enablement is authorized.

---

## 3. Detailed roadmap — Catalog and its direct foundations

### C0 — Repository, architecture, and scope baseline

**Status: DONE — baseline documented.**

**Completed**
- Central documentation index and source-of-truth order established.
- Catalog, Commerce and Inventory domain separation documented.
- Catalog/Product workstream isolation and protected-directory rules documented.
- Shared-core integration is explicitly deferred to a controlled future phase.

**Do not repeat**
- Do not restart the repository-wide architecture audit unless a material repository change or a specific contradiction appears.
- Do not modify Stores, Cart, Orders or Logistics as part of ordinary Catalog implementation.

**Sources**
- [Documentation index](DOCUMENT_INDEX.md)
- [Working agreement](../CHATGPT_WORKING_AGREEMENT.md)
- [Catalog/Commerce architecture baseline](design/CATALOG_COMMERCE_ARCHITECTURE_BASELINE.md)
- [Catalog code-boundary audit](design/CATALOG_CODE_BOUNDARY_AUDIT_v1.md)
- [Catalog/Product workstream isolation](design/CATALOG_PRODUCT_WORKSTREAM_ISOLATION_v1.md)
- [Catalog–Logistics shared-core integration policy](design/CATALOG_LOGISTICS_SHARED_CORE_INTEGRATION_POLICY_v1.md)
- [Repository architecture and implementation-readiness audit](runbooks/F1_REPOSITORY_ARCHITECTURE_AND_IMPLEMENTATION_READINESS_AUDIT_2026-11-30.md)

### C1 — Canonical Product, Variant, identity and revision lifecycle

**Status: IMPLEMENTED — continue only against the current Blueprint acceptance criteria.**

**Implemented foundations**
- Product and ProductVariant identity foundations.
- Product and Variant revision lifecycle and publication integrity.
- Identity/revision separation and immutable historical revision references.
- Product identity-level Category authority was introduced in the implementation history; Category remains a governed identity and not merely a revision field.

**Remaining acceptance / integration**
- Verify every currently required Product/Variant creation and publication path against the current schema and authorization contracts.
- Do not assume that a signed verifier proof on synthetic PostgreSQL tables is equivalent to real Django-schema/runtime integration.
- Product category transfer is a separate governed two-sided operation; it is not a normal Product update and must not be treated as complete until its signed verifier path and real-schema evidence are complete.

**Sources**
- [Relational schema blueprint](design/CATALOG_COMMERCE_RELATIONAL_SCHEMA_BLUEPRINT_v1.md)
- [Catalog identity and category authority decision](decisions/CATALOG_IDENTITY_CATEGORY_AUTHORITY_DECISION_v1.md)
- [Catalog implementation status and chronological evidence](status/CATALOG_IMPLEMENTATION_STATUS.md)
- [Catalog protected-write-path audit v2](reports/CATALOG_PROTECTED_WRITE_PATH_AUDIT_v2.md)

### C2 — Taxonomy, Category authority, hierarchy and transfer

**Status: IMPLEMENTED FOUNDATIONS; governed transfer and full protected-write acceptance remain OPEN.**

**Implemented foundations / evidence in status history**
- Category identity and versioned CategoryRevision foundations.
- Category hierarchy and serialization/locking hardening.
- Product identity-level Category authority and immutable revision provenance pins.
- PostgreSQL constraints and triggers for key hierarchy/current-pointer invariants.
- Category creation/backfill inventory tooling and related audits.

**Open work**
- Complete the actual data-inventory and migration/backfill/quarantine gates wherever legacy Product rows remain relevant; never infer live counts from fixtures.
- Complete the governed Category transfer aggregate and its signed PostgreSQL verifier operation.
- Prove transfer authorization, two-sided approval, immutable assignment history and atomic Audit/Outbox effects on the real Django Catalog schema.
- Keep any unresolved signed-write/Runtime privilege boundary explicit. A synthetic PostgreSQL proof is not real application integration.

**Sources**
- [Catalog identity and category authority decision](decisions/CATALOG_IDENTITY_CATEGORY_AUTHORITY_DECISION_v1.md)
- [Relational schema blueprint](design/CATALOG_COMMERCE_RELATIONAL_SCHEMA_BLUEPRINT_v1.md)
- [Catalog implementation status — category and verifier history](status/CATALOG_IMPLEMENTATION_STATUS.md)
- [Catalog protected-write-path audit v2](reports/CATALOG_PROTECTED_WRITE_PATH_AUDIT_v2.md)

### C3 — Attribute definitions, category configuration, values and choices

**Status: IMPLEMENTED FOUNDATIONS; acceptance follows the current Catalog test/Blueprint gates.**

**Implemented foundations**
- AttributeDefinition identity/revision.
- CategoryAttribute configuration, inheritance and constraints.
- AttributeChoice identity/revision and category choice restrictions.
- Database cardinality guards for choice values and configured maximum selections.
- Relevant PostgreSQL concurrency and governance hardening is recorded in the status ledger.

**Known limitation to preserve**
- TEXT `text_pattern` matching is intentionally enforced in Python because Python and PostgreSQL regex semantics are not identical. Do not add an ad-hoc PostgreSQL regex constraint until a portable pattern contract is approved.

**Sources**
- [Relational schema blueprint](design/CATALOG_COMMERCE_RELATIONAL_SCHEMA_BLUEPRINT_v1.md)
- [Catalog implementation status — Attribute and choice stages](status/CATALOG_IMPLEMENTATION_STATUS.md)
- [Catalog acceptance and test references](DOCUMENT_INDEX.md)

### C4 — Measurement units, revision pins, and GTIN lifecycle

**Status: IMPLEMENTED — targeted and historical PostgreSQL evidence recorded.**

**Implemented foundations**
- Generic MeasurementUnit identity and revision lifecycle.
- Exact MeasurementUnitRevision pins used by Catalog SaleUnit.
- GTIN identity/lifecycle and database hardening.
- GTIN actor, approval-state and related integrity guards.
- Measurement/GTIN tests and PostgreSQL regression results are recorded in the status ledger.

**Open / conditional**
- Do not repeat the already-passed test batches absent a relevant change.
- If a later change affects Measurement pins, GTIN uniqueness/lifecycle, revision triggers or database guards, run the smallest relevant PostgreSQL test first and expand only according to risk.

**Sources**
- [Catalog implementation status](status/CATALOG_IMPLEMENTATION_STATUS.md)
- [Relational schema blueprint](design/CATALOG_COMMERCE_RELATIONAL_SCHEMA_BLUEPRINT_v1.md)
- [Catalog/Commerce dependency contract](design/CATALOG_COMMERCE_DEPENDENCY_CONTRACT_v1.md)

### C5 — Canonical SaleUnit ownership (DM-118)

**Status: DONE — focused populated-data migration proof PASSED. Do not reopen without a relevant regression.**

**Binding ownership**
- Catalog owns canonical SaleUnit identity assigned to ProductVariant.
- Measurement owns generic MeasurementUnit definitions and conversion.
- Commerce owns offers, CommercialPackage, prices and commercial terms.
- Inventory consumes Catalog's ProductVariant/SaleUnit contract.

**Implemented migration path**
- Catalog 0046 transfers the canonical registry and Variant/VariantRevision references to Catalog while preserving IDs and MeasurementUnit relationships.
- Catalog 0047 restores the database-level immutable MeasurementUnit identity guard.
- Measurement 0004 and Commerce 0003 remove the former registries with reverse paths that restore legacy rows and references.
- Admin, model and test ownership references were moved to Catalog.

**Observed evidence**
- Focused populated-data migration test `catalog.test_saleunit_ownership_migration`: **1/1 passed** on PostgreSQL 18 CI, run [47520868595](https://github.com/reza-7367/pinmarket-product/actions/runs/47520868595), commit `47fe82b6a0d5d793bba80f3a3bdffa86693e9c9a`.
- Focused ownership regression: **36/36 passed** (Catalog measurement pins 8, Measurement 27, Commerce ownership contract 1).
- The migration proof checks complete source/target row equality, primary keys, MeasurementUnit links, active flags, both Variant foreign keys, exact MeasurementUnitRevision pins, and rollback restoration.
- This is focused PostgreSQL evidence, not a Full Suite, production migration or deployment.

**Sources**
- [DM-118 binding decision](decisions/DM-118_CATALOG_OWNED_SALEUNIT_DECISION.md)
- [SaleUnit ownership reconciliation and implementation addendum](decisions/CATALOG_SALEUNIT_OWNERSHIP_RECONCILIATION_v1.md)
- [SaleUnit reference audit — historical findings and superseding addenda](reports/CATALOG_SALEUNIT_REFERENCE_AUDIT_2026-12-05.md)
- [Catalog implementation status](status/CATALOG_IMPLEMENTATION_STATUS.md)
- [Catalog/Commerce dependency contract](design/CATALOG_COMMERCE_DEPENDENCY_CONTRACT_v1.md)

### C6 — Product relationships and package/GTIN integrity

**Status: IMPLEMENTED FOUNDATIONS; verify only remaining acceptance criteria in the current Blueprint.**

**Implemented foundations**
- ProductRelationship identity and revision lifecycle.
- Package/Variant relationship and GTIN lifecycle constraints.
- Relationship endpoint ordering and concurrency hardening are recorded in the status history.

**Open acceptance**
- Confirm that relationship rewrite/redirect semantics required by identity merge are designed before implementing a merge execution path.
- Do not infer that a governance approval for a MERGE request performs an actual identity merge. The current record describes MERGE as a governance placeholder until execution semantics are designed.

**Sources**
- [Relational schema blueprint](design/CATALOG_COMMERCE_RELATIONAL_SCHEMA_BLUEPRINT_v1.md)
- [Catalog implementation status](status/CATALOG_IMPLEMENTATION_STATUS.md)
- [Catalog decision register](decisions/CATALOG_COMMERCE_DECISION_REGISTER.md)

### C7 — Media assets and Catalog media usage

**Status: IMPLEMENTED FOUNDATION — production media platform NOT COMPLETE.**

**Implemented**
- Private quarantine and rights-review foundation.
- Catalog media usage and revision consistency foundations.

**Explicitly deferred / not yet a complete media platform**
- Public delivery and CDN/provider integration.
- Asynchronous processing pipeline.
- External malware scanning.
- Retention/deletion workers and expiry/revocation workflows.
- Non-image asset support.
- StoreProduct/legacy media migration and downstream integration.

**Sources**
- [Catalog implementation status — Stage C media history](status/CATALOG_IMPLEMENTATION_STATUS.md)
- [Relational schema blueprint](design/CATALOG_COMMERCE_RELATIONAL_SCHEMA_BLUEPRINT_v1.md)
- [Catalog code-boundary audit](design/CATALOG_CODE_BOUNDARY_AUDIT_v1.md)

### C8 — Governance, protected writes, publication and Audit/Outbox

**Status: FOUNDATIONS IMPLEMENTED; GLOBAL LOCK GRAPH OPEN / BLOCKING; real-schema signed-write acceptance NOT COMPLETE.**

**Implemented foundations**
- Scope/role/permission and review workflow models and Django services.
- Closed Django event registry and semantic Audit/Outbox append helper.
- Product Category identity authority, immutable assignment history, transfer aggregate and two-sided decision schema/guards.
- Synthetic PostgreSQL signed-command proof for role grant/revoke and Category Transfer operations 2/3/6/7/8.
- Service-level lock-order corrections, including deterministic multi-object Assignment locking; the historical PostgreSQL full Catalog/Measurement regression passed at tested commit `e13121e4353d8421f94d1bb30bd0d0e75d4e4773` (run 45010691417).

**Important boundaries**
- Category Transfer has **no Django SUBMIT/DECIDE/REJECT/STALE/APPLY service or signed adapter**. The current service module contains only sorted endpoint-lock and published-leaf validation primitives. The model/trigger tests are not end-to-end application acceptance.
- Synthetic operation 6/7/8 proof is not proof against the real Django Catalog tables or actual Runtime DB identity.
- The complete global lock graph remains OPEN: trigger-acquired parent locks, FK/deferred checks, unique-index waits, sequence/implicit privileges, and direct-SQL child-first lock paths must be reconciled.
- The actual non-owner Runtime privilege matrix across the migrated Catalog/Measurement schema is not proven. The disposable harness and synthetic protected-table denial checks are not a substitute.
- Generic semantic Audit/Outbox verifier operation 1 remains OPEN / CRITICAL. Signed CATEGORY/ENTITY Scope-create operations 4/5 remain unimplemented in the disposable verifier. Owner/migrator bootstrap boundary and Outbox worker/lease protocol also remain open; Outbox dispatch stays disabled.
- The current trust model relies on Django authentication and `request.user` binding within the application boundary; PostgreSQL rechecks current authorization. The signature does not independently authenticate the browser session. Full Django-process compromise is outside the approved database-only SQL-compromise threat model.

**Required sequence before a Category Transfer adapter or production verifier DDL**
1. Close the global lock-order and implicit-wait graph using actual-schema inventories and independent-connection PostgreSQL schedules.
2. Define and review direct-DML dispositions and the effective privilege matrix for Runtime, verifier owner, and migrator identities. Do not grant privileges speculatively.
3. Freeze the actual-schema verifier/provisioning and signer/Actor-binding contract.
4. Implement the fixed verifier operations, generic event semantics, Scope-create operations, and owner/migrator bootstrap against real Django tables; prove atomicity, replay, rollback, and Runtime denial.
5. Only then expose typed Django Category Transfer SUBMIT/DECIDE/APPLY commands. No ORM fallback and no second Audit/Outbox append are permitted.
6. Complete focused adversarial PostgreSQL tests, then the coherent Catalog/Measurement regression milestone.

**Sources**
- [Lock-order reconciliation plan](design/CATALOG_LOCK_ORDER_RECONCILIATION_PLAN_V1.md)
- [Catalog protected-write-path audit v2](reports/CATALOG_PROTECTED_WRITE_PATH_AUDIT_v2.md)
- [Governance protected-operation contract](design/CATALOG_GOVERNANCE_PROTECTED_OPERATION_CONTRACT_v1.md)
- [Signed Catalog event registry](design/CATALOG_SIGNED_EVENT_REGISTRY_v1.md)
- [Catalog implementation status](status/CATALOG_IMPLEMENTATION_STATUS.md)
- [Catalog/Commerce decision register](decisions/CATALOG_COMMERCE_DECISION_REGISTER.md)

### C8.1 — Global lock graph and effective Runtime privilege boundary

**Status: OPEN / BLOCKING.**

The source inventory covers the Catalog and Measurement migration families, and the service-level Assignment lock batch has a passing PostgreSQL regression. That does not close trigger-acquired locks, FK/deferred waits, unique-index conflicts, sequences, or raw-SQL lock order.

**Additional unresolved Runtime blocker:** PostgreSQL requires `UPDATE` privilege on a target relation for `SELECT ... FOR UPDATE`. A strictly SELECT-only Runtime identity therefore cannot execute the current Django ORM row-lock paths. Some `SECURITY INVOKER` triggers also perform dependent writes during ordinary workflows. This conflict must be resolved within C8.1 without assuming either blanket read-only Runtime access or broad DML grants. See `design/CATALOG_MEASUREMENT_RUNTIME_WRITE_MATRIX_v1.md`, §9. This records the blocker only; it does not select an architecture or alter C8.1 exit criteria. DQ-10 remains unresolved.

**Exit criteria**
- Exhaustive current-schema FK, deferrability/action, unique-index, sequence, trigger, owner, role-membership and effective-privilege inventory.
- Explicit Runtime DML/DDL/EXECUTE disposition for every protected and trigger-sensitive table/function/sequence.
- Independent-connection schedules for the remaining unique-index, deferred-FK, trigger and cross-service wait edges, including Category Transfer and Scope-create races.
- Tests under the actual intended non-owner Runtime identity prove denied direct DML and only the exact fixed verifier API is executable.
- No unresolved deadlock cycle or privilege path that bypasses the intended write boundary.

**Primary sources:** [Lock-order reconciliation plan](design/CATALOG_LOCK_ORDER_RECONCILIATION_PLAN_V1.md), [lock-order schedule coverage matrix](reports/CATALOG_LOCK_ORDER_SCHEDULE_COVERAGE_2026-12-05.md).

The schedule-coverage reconciliation maps the 12 required interleavings to current tests. Rows 9 and 10 are now closed at their scoped boundaries: row 9 by structural proof (no valid opposite-member-order shared-row schedule), and row 10 by three passing independent-connection PostgreSQL 18 schedules with Audit/Outbox assertions. Preserve those proofs/tests; do not duplicate them. Remaining partial/open application schedules are rows 4, 5, 7, 8 and 11: CategoryAttribute vs ENTITY Scope creation, ProductRelationship edit vs ENTITY Scope creation, Scope creation vs revoke, revocation racing a duplicate Scope creator, and media-rights review overlap. Row 1 is now closed by the matching endpoint-revision/identity lock-prefix proof for both new and existing ProductRelationship paths. Reassess row 3 before adding a test. Category Transfer vs Scope (row 6) and actual Runtime-identity schedules (row 12) remain blocked by verifier/Runtime prerequisites.

### C8.2 — Category Transfer signed application integration

**Status: MODEL/TRIGGER FOUNDATION AND SYNTHETIC PROOF COMPLETE; DJANGO/REAL-SCHEMA INTEGRATION OPEN.**

- Models/migrations 0038/0039/0041 and PostgreSQL guards preserve exact source/target approval evidence and append-only assignment history.
- Synthetic PostgreSQL operations 6/7/8 passed in run 44979444345.
- Current `catalog/services/category_transfer.py` contains only lock and leaf-validation helpers; no application SUBMIT/DECIDE/REJECT/STALE/APPLY service exists.
- Complete only after C8.1 and the verifier/Actor-binding/provisioning prerequisites above.

**Primary sources:** [Governance protected-operation contract](design/CATALOG_GOVERNANCE_PROTECTED_OPERATION_CONTRACT_v1.md), [Signed Catalog event registry](design/CATALOG_SIGNED_EVENT_REGISTRY_v1.md), [Protected-write audit](reports/CATALOG_PROTECTED_WRITE_PATH_AUDIT_v2.md), [Implementation status](status/CATALOG_IMPLEMENTATION_STATUS.md).

### C8.3 — Generic Audit/Outbox, Scope creation and bootstrap

**Status: DJANGO EVENT REGISTRY IMPLEMENTED; DATABASE VERIFIER AND OWNER/MIGRATOR ACCEPTANCE OPEN.**

- Operation 1 must enforce exact event family semantics against persisted Catalog state; the current synthetic no-op fixture is insufficient.
- Operations 4/5 must implement signed CATEGORY/ENTITY Scope creation with target re-read/locking and exact authority.
- GLOBAL Scope/first-admin bootstrap must be owner/migrator-only and unavailable to Runtime.
- Outbox dispatch remains disabled until a separate worker/lease/retry contract and tests exist.

**Primary sources:** [Protected-write audit](reports/CATALOG_PROTECTED_WRITE_PATH_AUDIT_v2.md), [Governance protected-operation contract](design/CATALOG_GOVERNANCE_PROTECTED_OPERATION_CONTRACT_v1.md), [Signed event registry](design/CATALOG_SIGNED_EVENT_REGISTRY_v1.md).

### C9 — Catalog acceptance and coherent regression milestone

**Status: NOT YET DECLARED COMPLETE AS A SINGLE END-TO-END ACCEPTANCE MILESTONE.**

**Required before closing**
- Reconcile every current Catalog Blueprint stage with the acceptance matrix and implementation evidence.
- Close all critical protected-write, Category transfer, identity merge, media and lifecycle gaps that are in the agreed release scope.
- Run the agreed coherent Catalog/Measurement PostgreSQL regression batch once the implementation batch is ready; do not run a Full Suite after every isolated fix.
- Run `manage.py check` and `makemigrations --check --dry-run` where applicable.
- Record exact test modules, PostgreSQL version, results and tested commit.
- Explicitly list accepted/deferred media and merge capabilities so the product boundary is not overstated.

**Sources**
- [Catalog implementation status](status/CATALOG_IMPLEMENTATION_STATUS.md)
- [Catalog/Commerce relational schema blueprint](design/CATALOG_COMMERCE_RELATIONAL_SCHEMA_BLUEPRINT_v1.md)
- [Catalog/Commerce decision register](decisions/CATALOG_COMMERCE_DECISION_REGISTER.md)
- [Documentation index and acceptance references](DOCUMENT_INDEX.md)

---

## 4. Commerce and shared Retail/Wholesale requirements

### M1 — Commerce ownership and Catalog dependency

**Status: ARCHITECTURE APPROVED; implementation and integration acceptance remain stage-specific.**

**Binding boundaries**
- Catalog owns Product, ProductVariant, canonical identity, revisions, taxonomy, attributes and SaleUnit.
- Commerce owns StoreProduct, StoreOffer, CommercialPackage, prices and commercial terms.
- Commerce consumes Catalog's published/current identities and SaleUnit contract; it must not treat draft/pending Catalog revisions as purchasable.
- Inventory is independent of Commerce and owns stock state under DM-117.

**Sources**
- [Catalog/Commerce architecture baseline](design/CATALOG_COMMERCE_ARCHITECTURE_BASELINE.md)
- [Catalog/Commerce dependency contract](design/CATALOG_COMMERCE_DEPENDENCY_CONTRACT_v1.md)
- [Relational schema blueprint](design/CATALOG_COMMERCE_RELATIONAL_SCHEMA_BLUEPRINT_v1.md)
- [DM-118 SaleUnit decision](decisions/DM-118_CATALOG_OWNED_SALEUNIT_DECISION.md)

### M2 — Retail B2C and Wholesale B2B support

**Status: OWNER-CONFIRMED REQUIREMENT; detailed B2B design OPEN.**

**Confirmed**
- Retail stores selling to end customers and wholesalers selling to stores/businesses use the same Catalog, Commerce and Inventory domains.
- Do not create duplicate product registries or duplicate domain apps for wholesale.

**Open design gates**
- Authoritative wholesaler identity and onboarding source.
- Typed seller/buyer commercial-party references.
- Wholesale offer aggregate and pricing/terms model.
- Relationship to current store-centric StoreProduct/StoreOffer without forcing wholesalers into Stores or introducing an unsafe generic polymorphic reference.
- Contract tests for shared Catalog and separate retail/wholesale commercial behavior.

**Sources**
- [Catalog/Commerce architecture baseline](design/CATALOG_COMMERCE_ARCHITECTURE_BASELINE.md)
- [Catalog/Commerce dependency contract — wholesale section](design/CATALOG_COMMERCE_DEPENDENCY_CONTRACT_v1.md)
- [DM-117 Inventory decision](decisions/DM-117_INVENTORY_INDEPENDENT_DOMAIN_DECISION.md)
- [Relational schema blueprint](design/CATALOG_COMMERCE_RELATIONAL_SCHEMA_BLUEPRINT_v1.md)

### M3 — Commerce acceptance and future integration

**Status: IN PROGRESS / FUTURE GATE.**

- Verify Catalog publication/currentness rules at every Commerce purchase boundary.
- Verify StoreOffer/CommercialPackage/price ownership and consistency.
- Coordinate shared Store/Order changes only through an explicit integration stage.
- Do not use Commerce changes to silently rewrite Stores, Cart, Orders or Logistics.
- Resolve the pre-existing five Commerce `models.E034` index-name system-check findings as a separate scoped issue only if they block an explicitly authorized acceptance step. Do not change models or workflows merely to make an unrelated CI job green.

**Sources**
- [Catalog/Commerce dependency contract](design/CATALOG_COMMERCE_DEPENDENCY_CONTRACT_v1.md)
- [Catalog/Product workstream isolation](design/CATALOG_PRODUCT_WORKSTREAM_ISOLATION_v1.md)
- [Catalog–Logistics shared-core integration policy](design/CATALOG_LOGISTICS_SHARED_CORE_INTEGRATION_POLICY_v1.md)
- [Catalog implementation status](status/CATALOG_IMPLEMENTATION_STATUS.md)

---

## 5. F1 signed Product Create and release-readiness roadmap

### F1-7 — Stage 7 Installer v5

**Status: DONE — FUNCTIONALLY VERIFIED / ACCEPTANCE READY. Not a deployment.**

**Verified**
- Installer v5 contract is frozen and documented.
- PostgreSQL 18 synthetic Installer verification passed.
- Real Django-migrated schema verification passed.
- Local PostgreSQL 18 Django/adapter verification is recorded.
- The later repository audit records successful workflow run `46354693217` with all three jobs passing on tested code commit `3893ae56e70d3b33de79ca3e76d6269010bf9ad1`; later branch commits were documented as documentation-only at that checkpoint.

**Do not repeat**
- Do not rerun the full Installer workflow merely because the roadmap changes.
- Re-run only if Installer code/manifest/SQL/migration dependencies change or a later acceptance gate explicitly requires it.

**Still not authorized**
- Staging/Production provisioning or deployment.
- D4 Runtime Product INSERT revocation.
- Feature flag enablement.

**Sources**
- [Stage 7 Installer v5 contract](design/F1_STAGE7_INSTALLER_V5_CONTRACT.md)
- [Repository architecture and implementation-readiness audit](runbooks/F1_REPOSITORY_ARCHITECTURE_AND_IMPLEMENTATION_READINESS_AUDIT_2026-11-30.md)
- [Stage 6 staging readiness checklist](runbooks/F1_STAGE6_STAGING_READINESS_CHECKLIST.md)
- [Stage 8 platform preflight](runbooks/F1_STAGE8_B2_B10_B11_PLATFORM_PREFLIGHT.md)

### F1-8A — B5 signer custody and B8 command caller

**Status: IMPLEMENTATION BOUNDARIES RECORDED; ACCEPTANCE AND REAL-ENVIRONMENT PROOF OPEN.**

**B5**
- Approved target: dedicated non-human signer boundary; private seed must not be available to Django Web Workers or Runtime.
- F1-P1 implementation record describes a standalone AF_UNIX signer, distinct OS UID, SO_PEERCRED caller check and signer-owned protected seed file.
- No real key or service deployment is established by that record. Verify the latest code and tests before claiming the signer path accepted.
- Secret Manager integration, operational key ceremony, access audit and Staging proof remain separate gates.

**B8**
- Approved target: caller-generated UUIDv4 command_id created before first attempt and reused across retries.
- F1-P1 implementation record describes a Catalog Product form and DB-backed server-side session intents with changed-payload rejection.
- Durable browser retry behavior, real form-to-signer-to-real-schema E2E proof and Runtime session-table privileges must be verified as explicit acceptance items.

**Sources**
- [F1 implementation record](design/F1_P1_SIGNER_AND_PRODUCT_CREATE_IMPLEMENTATION.md)
- [B5 key custody security review](runbooks/F1_STAGE6_B5_KEY_CUSTODY_SECURITY_REVIEW.md)
- [B8 command_id caller inventory](runbooks/F1_STAGE6_B8_COMMAND_ID_CALLER_INVENTORY.md)
- [F1 Stage 7 Installer v5 contract](design/F1_STAGE7_INSTALLER_V5_CONTRACT.md)
- [F1 repository readiness audit](runbooks/F1_REPOSITORY_ARCHITECTURE_AND_IMPLEMENTATION_READINESS_AUDIT_2026-11-30.md)

### F1-8B — B6 retention and capacity

**Status: POLICY BASELINE APPROVED; MEASURED CAPACITY EVIDENCE OPEN.**

- Command, nonce and outcome ledgers remain online; no automatic deletion.
- key_audit_log remains append-only; no automatic deletion.
- No arbitrary TTL, row cap or calendar retention period may be invented.
- Archive/partitioning is not authorized in Phase 1.
- Required: real-schema row/index baseline, representative sustained and burst load, growth forecast, WAL/backup/PITR capacity, restore-duration evidence and DBA/platform confirmation.

**Sources**
- [B6 retention and capacity policy](runbooks/F1_STAGE6_B6_RETENTION_AND_CAPACITY_POLICY.md)
- [B9 final execution-readiness package](design/F1_STAGE8_B9_FINAL_EXECUTION_READINESS_AND_ACCEPTANCE_PACKAGE.md)

### F1-8C — B7 monitoring and alerting

**Status: PROPOSAL DRAFTED; APPROVAL AND OPERATIONAL PROOF OPEN.**

- Define security and operational signals, thresholds based on measured load, alert owners/on-call and tested routing.
- Include signed-command outcomes/replay/conflict rates, Installer/privilege drift, signer/key lifecycle, capacity, lock contention, backup/restore and clock health.
- Preserve read-only, least-privilege observation; redact secrets and payloads.
- Provider integration, owners, thresholds, dashboards, alert tests and incident drills remain open.

**Sources**
- [B7 monitoring and alerting proposal](runbooks/F1_STAGE8_B7_MONITORING_AND_ALERTING.md)
- [B6 retention/capacity policy](runbooks/F1_STAGE6_B6_RETENTION_AND_CAPACITY_POLICY.md)
- [B9 final execution-readiness package](design/F1_STAGE8_B9_FINAL_EXECUTION_READINESS_AND_ACCEPTANCE_PACKAGE.md)

### F1-8D — B2 / B10 / B11 platform preflight

**Status: PREFLIGHT PROCEDURE DOCUMENTED; REAL STAGING EVIDENCE OPEN.**

- B2: confirm supported PostgreSQL/pgsodium/PostGIS tuple, preload and provider-side key/getkey configuration.
- B10: prove application, signer and database clock synchronization; median skew target is under one second with independent NTP/provider evidence.
- B11: current CI baseline is PostgreSQL 18 + pgsodium 3.1.11 + PostGIS 3.6.x; real Staging version tuple is not yet evidenced. Same-major real-schema validation is required if the deployed major differs from the tested baseline.
- A provider or environment cannot be declared compatible from PostgreSQL >=16 alone.

**Sources**
- [B2/B10/B11 platform preflight](runbooks/F1_STAGE8_B2_B10_B11_PLATFORM_PREFLIGHT.md)
- [Stage 6 staging readiness checklist](runbooks/F1_STAGE6_STAGING_READINESS_CHECKLIST.md)
- [Stage 7 Installer v5 contract](design/F1_STAGE7_INSTALLER_V5_CONTRACT.md)

### F1-8E — B9 independent revocation, trust, Registry/Witness and recovery

**Status: OPEN — ARCHITECTURE APPROVED; IMPLEMENTATION, INDEPENDENT REVIEW AND RECOVERY PROOF INCOMPLETE.**

**Approved architecture baseline**
- DM-108…DM-116 are approved. This includes an external append-only revocation journal, signed snapshots, external fail-closed Recovery Gate, trust bootstrap/Root/ERA separation, independent monotonic Registry, two independently administered Witnesses (2-of-2), no degraded fallback, and restore/recovery generation rules.
- These approvals do not authorize provider selection, infrastructure, keys/secrets, migrations, grants, deployment or restore operations.

**Phase A**
- Candidate/evidence baseline is treated as complete in the B9 package.

**Phase B**
- Implementation-neutral interface/state/retry/error design exists, but Phase B is **NOT CLOSED**.
- PB-01 through PB-07 are draft interfaces and must be independently reconciled.
- The 2026-12-05 cross-contract review identifies blocking PB-01/PB-03/PB-07 gaps.
- AR-01…AR-06 from the PB-01 adversarial review remain open.
- AR-01 target identity/freshness contract was refined, but no concrete target attestation/freshness mechanism is selected or proven.
- AR-02 now has a receipt-driven logical activation sequence, but independent review and crash/fault-injection proof remain.
- Gate lease trust/bootstrap, lease scope/replay, least-privilege DB capabilities, P3 lock-order integration and L0 failure/failover behavior remain open.
- An independent reviewer must approve the Phase B design before Phase C.

**Phases C–J — not started / separately authorized**
- C: provider and failure-domain qualification.
- D: implement trust, journal, Registry, Witnesses and Recovery Gate.
- E: integrate Product command path and signer custody.
- F: measured retention/capacity (B6).
- G: monitoring and platform preflight (B7/B2/B10/B11).
- H: isolated adversarial acceptance.
- I: isolated restore/revocation recovery rehearsal.
- J: independent security sign-off and separate rollout decision.

**Sources**
- [B9 final execution-readiness and acceptance package](design/F1_STAGE8_B9_FINAL_EXECUTION_READINESS_AND_ACCEPTANCE_PACKAGE.md)
- [B9 Phase B consolidated implementation-level design](design/F1_STAGE8_B9_PHASE_B_IMPLEMENTATION_LEVEL_DESIGN.md)
- [B9 Phase B design-review findings](design/F1_STAGE8_B9_PHASE_B_DESIGN_REVIEW_FINDINGS_v1.md)
- [B9 Phase B cross-contract reconciliation](design/F1_STAGE8_B9_PHASE_B_CROSS_CONTRACT_RECONCILIATION_v1.md)
- [PB-01 adversarial admission-fence review](design/F1_STAGE8_B9_PHASE_B_PB01_ADMISSION_FENCE_ADVERSARIAL_REVIEW_v1.md)
- [PB-01 target identity/freshness contract](design/F1_STAGE8_B9_PHASE_B_PB01_AR01_TARGET_IDENTITY_AND_FRESHNESS_CONTRACT_v1.md)
- [B9 restore/revocation rehearsal runbook](runbooks/F1_STAGE8_B9_RESTORE_REVOCATION_REHEARSAL.md)
- [B5 key custody security review](runbooks/F1_STAGE6_B5_KEY_CUSTODY_SECURITY_REVIEW.md)
- [B8 command_id caller inventory](runbooks/F1_STAGE6_B8_COMMAND_ID_CALLER_INVENTORY.md)

---

## 6. Deferred domains and integration boundaries

### D1 — Inventory

**Status: TARGET ARCHITECTURE APPROVED; IMPLEMENTATION DEFERRED.**

- DM-117 establishes Inventory as a separate bounded context and dedicated Django app `inventory/`.
- Commerce owns StoreProduct, StoreOffer and CommercialPackage; Inventory owns stock locations, balances, reservations and stock movements.
- Existing `commerce.Inventory` and `commerce.InventoryMovement` are transitional physical implementation state. They have not been migrated or cut over by DM-117.
- SaleUnit dependency is now resolved by DM-118.
- Before implementation: complete detailed Inventory schema/tenancy/location model, opening-balance and data-preservation plan, reservation/checkout/cancellation/fulfillment transaction and outbox/idempotency contracts, then obtain the separate Inventory implementation gate.
- Do not begin Inventory in parallel with the current Catalog completion stage.

**Sources**
- [DM-117 Inventory decision](decisions/DM-117_INVENTORY_INDEPENDENT_DOMAIN_DECISION.md)
- [DM-118 SaleUnit decision](decisions/DM-118_CATALOG_OWNED_SALEUNIT_DECISION.md)
- [Catalog/Commerce dependency contract](design/CATALOG_COMMERCE_DEPENDENCY_CONTRACT_v1.md)
- [Relational schema blueprint](design/CATALOG_COMMERCE_RELATIONAL_SCHEMA_BLUEPRINT_v1.md)

### D2 — Stores, Cart, Orders and Logistics shared-core integration

**Status: DEFERRED — CONTRACTS AND SOURCE GAPS ONLY.**

- Preserve one canonical Stores implementation and one canonical Orders implementation.
- Do not duplicate Store/Vendor, Order or fulfillment models in Catalog/Commerce/Inventory.
- Changes to Stores, Cart, Orders or Logistics require their own explicit integration stage and review.
- Use the shared-core integration policy to reconcile contracts only after the domain workstreams are ready.

**Sources**
- [Catalog–Logistics shared-core integration policy](design/CATALOG_LOGISTICS_SHARED_CORE_INTEGRATION_POLICY_v1.md)
- [Catalog/Product workstream isolation](design/CATALOG_PRODUCT_WORKSTREAM_ISOLATION_v1.md)
- [Catalog/Commerce dependency contract](design/CATALOG_COMMERCE_DEPENDENCY_CONTRACT_v1.md)
- [Product–Logistics main-branch reconciliation: delivery policy, post-dispatch stock blocker, and Stores source gaps](reports/PRODUCT_LOGISTICS_MAIN_BRANCH_RECONCILIATION_2026-11-30.md)
- [Documentation index](DOCUMENT_INDEX.md)

### D3 — Wholesale/B2B party and offer model

**Status: REQUIREMENT CONFIRMED; DESIGN OPEN.**

Do not implement a generic wholesale model until the authoritative seller/buyer identity, typed party references, offer aggregate, pricing terms and relation to current StoreProduct/StoreOffer are decided.

**Sources**
- [Catalog/Commerce architecture baseline](design/CATALOG_COMMERCE_ARCHITECTURE_BASELINE.md)
- [Catalog/Commerce dependency contract](design/CATALOG_COMMERCE_DEPENDENCY_CONTRACT_v1.md)
- [Relational schema blueprint](design/CATALOG_COMMERCE_RELATIONAL_SCHEMA_BLUEPRINT_v1.md)

---

## 7. Immediate next actions and sequencing

The next action is **not** to rerun SaleUnit migration tests or any already-passed C8.1 service-level schedule. SaleUnit's focused migration proof is closed. C8.1 remains the active blocker; do not begin Category Transfer implementation.

1. **C8.1 — close the global lock graph and effective Runtime privilege boundary.** Preserve passing rows 2/4/5/7/8/10/11 and structural closures 1/3/9; continue from `docs/design/CATALOG_LOCK_ORDER_RECONCILIATION_PLAN_V1.md` and the [schedule coverage matrix](reports/CATALOG_LOCK_ORDER_SCHEDULE_COVERAGE_2026-12-05.md): reconcile actual-schema FK/deferred/unique-index/sequence/trigger waits, direct-DML dispositions and the complete Runtime/verifier/migrator privilege matrix. Add only the independent-connection PostgreSQL schedules marked OPEN/PARTIAL. Do not repeat the already-passed service-level Assignment batch.
2. **Freeze the actual-schema signed verifier and signer/Actor-binding/provisioning contract.** Use the approved database-only SQL-compromise threat model. Do not claim the signature independently authenticates a browser session; full Django-process compromise remains outside the current model.
3. **Implement and prove operation 1, operations 4/5, and owner/migrator bootstrap** against actual Django Catalog tables, with exact event semantics, atomic Audit/Outbox/replay, and actual Runtime-login denial. Keep Outbox delivery disabled.
4. **C8.2 — integrate Category Transfer SUBMIT/DECIDE/REJECT/STALE/APPLY** through the fixed verifier only. The synthetic proof is already complete; do not repeat it. No ORM fallback and no second Audit/Outbox append.
5. **Complete focused adversarial PostgreSQL acceptance**, then run the coherent Catalog/Measurement regression once the related implementation batch is complete. Do not run Full Suite or unrelated workflows.
6. **Complete C9 Catalog acceptance and Commerce integration** only after C8 critical gates are closed; wholesale party/offer design remains a separate open requirement.
7. Continue F1 B5/B8/B6/B7/B2/B10/B11 and B9 Phase B in dependency order. Stage 7 is not a deployment.
8. Keep Inventory and shared-core integration deferred until their separate gates are approved.

---

## 8. Release and safety stop lines

The following are not implied by any stage completion in this roadmap:

- `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED` must remain **0 / OFF** until a separate explicit rollout decision.
- D4 Runtime Product INSERT revocation is not executed and requires separate explicit approval.
- No real Staging/Production provisioning, migration, restore, deployment, rollout, key/secret generation, provider selection, role/grant change or security ceremony may be inferred from design approval or CI success.
- No destructive database reset, backfill, data deletion, archive, partitioning or migration reversal without its own approved plan and authorization.
- No Stores, Cart, Orders or Logistics source changes as part of ordinary Catalog work.
- No Inventory implementation before its detailed design/data migration gate and separate authorization.
- Historical documents must not be followed as current runbooks when explicitly marked historical or superseded.

---

## 9. Current stage log

| Date | Stage / event | Result | Evidence |
|---|---|---|---|
| 2026-12-05 | DM-117 / DM-118 ownership decisions | Approved and binding | `docs/decisions/DM-117_INVENTORY_INDEPENDENT_DOMAIN_DECISION.md`; `docs/decisions/DM-118_CATALOG_OWNED_SALEUNIT_DECISION.md` |
| 2026-12-05 | SaleUnit ownership migration | Implemented; populated-data forward/rollback proof passed | CI run [47520868595](https://github.com/reza-7367/pinmarket-product/actions/runs/47520868595), commit `47fe82b6a0d5d793bba80f3a3bdffa86693e9c9a` |
| 2026-12-05 | Focused Catalog/Measurement/Commerce ownership tests | 36/36 passed | `docs/status/CATALOG_IMPLEMENTATION_STATUS.md` |
| 2026-12-05 | B9 Phase B cross-contract reconciliation | Internal review completed; Phase B not closed; PB-01/PB-03/PB-07 blockers remain | `docs/design/F1_STAGE8_B9_PHASE_B_CROSS_CONTRACT_RECONCILIATION_v1.md` |
| 2026-12-05 | Master roadmap baseline | Created as root navigation/sequence document; linked from root README | Commits: `52ac87ac7700fdf693ca2e2d335c9e97f453b70d` (roadmap), `050b97fadea261b163ea9cbaa2c099544b21a825` (README link) |
| 2026-12-05 | C8 governance / Category Transfer source reconciliation | Confirmed C8.1 global lock graph and actual Runtime privilege boundary are OPEN/BLOCKING; Category Transfer synthetic proof is complete but Django/real-schema integration is not | `docs/status/CATALOG_IMPLEMENTATION_STATUS.md`; `docs/design/CATALOG_LOCK_ORDER_RECONCILIATION_PLAN_V1.md`; `docs/reports/CATALOG_PROTECTED_WRITE_PATH_AUDIT_v2.md`; run 44979444345 (synthetic transfer proof); run 45010691417 (service-level lock batch); documentation commits `d8364cfe9e9b0f42e069091bc0a966d26a9e6dc6`, `3025d4a029fb5953bd6f9e4d9386caf11dcbf800`, `397007fe24ac66a9799417c5bf7b6f0f2ef2d311` |
| 2026-12-05 | C8.1 lock-order schedule coverage reconciliation | Mapped the 12 required interleavings to existing source tests; identified partial/open schedules without running tests | `docs/reports/CATALOG_LOCK_ORDER_SCHEDULE_COVERAGE_2026-12-05.md`; report commit `02161f186f4f6571c996181bcc3690a39ba555c8` |

**Verification performed for this roadmap update:** read-only source/document reconciliation and documentation authoring only. No application code, SQL, schema, migration, database, role/grant, key/secret, infrastructure, Staging/Production or Feature Flag change was made. No test suite or GitHub Actions workflow was run for this documentation-only change.

---

## 10. Required format for every future roadmap update

Append or revise the relevant stage entry using this structure:

- **Stage and date:**
- **Status before / after:**
- **Scope completed:**
- **Files and migrations changed:**
- **Commit SHA:**
- **Tests:** exact command or workflow, database/backend, count and result.
- **Not tested / not proven:**
- **New blockers or decisions:**
- **Source documents:**
- **Next authorized action:**

Do not mark a stage DONE unless its own acceptance criteria and evidence are satisfied. Keep historical notes for provenance, but ensure the executive checkpoint and current stage log always describe the latest verified state.


---

## 2026-12-05 — C8.1 static reconciliation: publication groups and review races

**Active stage remains C8.1. C8.2 Category Transfer remains blocked until C8.1 is accepted.**

Read-only source review completed for lock-coverage rows 9 and 10:

- **Row 9 (multi-member publication groups): PARTIAL.** The service acquires group, member, request, revision, dependent-identity, then permission locks in deterministic order. The existing reversed-member-order test already checks revision lock order; it must not be duplicated. It does not prove a concurrent two-connection schedule. First identify a concrete valid shared-row schedule; if uniqueness/immutability excludes one, document that waiver.
- **Row 10 (review decision/withdrawal vs group creation): OPEN.** These paths serialize on the same ReviewRequest row. Group creation requires APPROVED PUBLISH; withdrawal only accepts SUBMITTED/IN_REVIEW. The current tests lack deterministic independent-connection DECIDE-vs-group-create and WITHDRAW-vs-group-create proofs with atomic Audit/Outbox assertions.

**Next action:** add only the missing PostgreSQL two-connection schedules for row 10, then reassess row 9 for a concrete shared-row race. Keep existing tests; no duplicate sort-only test. After the coherent lock batch, run the smallest directly affected PostgreSQL tests and one coherent Catalog/Measurement regression at the milestone boundary. Do not run Full Suite.

**Evidence boundary:** static source/test inventory only; no tests, migrations, database operations, or GitHub Actions were run for this review. C8.1 remains OPEN/BLOCKING; actual non-owner Runtime privilege proof and signed verifier integration remain open. Prior source checkpoint: 1a02822245d8d48512a014eeecc783be98339cf3. Documentation commits below are not test evidence.


---

## 2026-12-05 — C8.1 rows 9/10: structural closure and row-10 test specification

- **Row 9 CLOSED by structural proof.** OneToOne group membership and unique ReviewRequest-per-revision constraints prevent distinct groups from sharing request/revision lock rows. Group creation and publication lock requests by PK; revisions by model-priority/PK; shared Category identities by PK; Product-family identities by Product → Model → Variant and ascending PK. Retain the existing reversed-member-order test; do not add a duplicate concurrency test. This is a scoped proof, not global FK/trigger closure.
- **Row 10 OPEN.** The minimum deterministic PostgreSQL test batch is: (1) DECIDE locks/approves first, group creation waits and succeeds; (2) group creation locks IN_REVIEW first, rejects, then DECIDE succeeds; (3) WITHDRAW locks first, group creation waits and rejects WITHDRAWN. Each test must verify a real lock wait via pg_stat_activity, final state, group/member absence or presence, and exact paired Audit/Outbox event IDs and audit_event_id linkage.
- **Next authorized design target:** implement only these three focused row-10 tests; do not alter production service lock order absent a reproduced defect. Run the smallest relevant PostgreSQL tests after implementation, not Full Suite.

Evidence boundary: static review and test specification only. No source code, migrations, tests, SQL, or GitHub Actions were changed/run in this step. C8.1 remains OPEN/BLOCKING; actual non-owner Runtime grants, signed verifier integration, and global trigger/FK/unique-index wait graph remain gates. C8.2 Category Transfer remains blocked.


---

## 2026-12-05 — C8.1 row-10 PostgreSQL test implementation

**Active stage: C8.1 — OPEN / BLOCKING. C8.2 Category Transfer remains blocked.**

- **Implemented:** three PostgreSQL-only independent-connection tests in catalog/test_review_workflow.py (CatalogReviewPublicationRaceConcurrencyTests) for DECIDE-first/group-create-second, group-create-first/DECIDE-second, and WITHDRAW-first/group-create-second.
- **Assertions:** actual lock wait observed through pg_stat_activity; exact final ReviewRequest/decision/group/member state; clean worker termination; one-to-one Audit/Outbox event identity and payload.audit_event_id linkage; no group-created event when group creation rejects.
- **Files changed:** catalog/test_review_workflow.py only. No production service/model/migration/SQL/grant/event contract/workflow change.
- **Source commit:** 3bc0627820bf2815616d2fe8af434d7c4b63855f.
- **Tests:** NOT RUN. This session has no checked-out repository/PostgreSQL test runtime, and the available GitHub connection has no workflow-dispatch action. No test pass is claimed.
- **Next action:** execute only python manage.py test catalog.test_review_workflow.CatalogReviewPublicationRaceConcurrencyTests against PostgreSQL; inspect and fix only failures demonstrated by this focused run. Mark row 10 closed only after all three schedules pass.
- **Current gates:** rows 1, 3 and 9 CLOSED by scoped structural proofs; rows 2, 4, 5, 7, 8, 10 and 11 PASS for their specified service-level PostgreSQL schedules. C8.1 remains OPEN/BLOCKING pending rows 6 and 12 prerequisites, the global database-level FK/deferred/trigger/unique-index wait graph, direct-DML dispositions, signed verifier integration, and actual non-owner Runtime privilege proof. C8.2 remains blocked.

No full suite, unrelated tests, migrations, SQL, or GitHub Actions workflow was run.

## 2026-12-05 — GitHub Actions workflow governance cleanup

**Scope:** `.github/workflows/` on `feature/f1-provisioning-installer` only. All five repository workflows remain manual-only (`workflow_dispatch`); no application, migration, SQL, database, role/grant, key/secret, infrastructure, or deployment change was made.

- `catalog-postgres-tests.yml`: retained as the focused PostgreSQL test runner. Removed obsolete `push`-event branches from step conditions; targeted vs full Catalog/Measurement scope is now selected only through explicit manual inputs. Full regression remains an explicit choice, never a default.
- `geo-tests.yml`: retained the focused PostGIS geo-test job; removed the separate `full-suite` job that ran the entire Django suite. Job label now correctly identifies manual execution.
- `f1-provisioning-installer.yml`: retained; it validates the catalog security installer, real migrated-schema path, and related Django integration.
- `pgsodium-ed25519-proof.yml`: retained; it exercises the repository's Ed25519/pgsodium proof assets under `devtools/ed25519_envelope_proof`.
- `postgres-privilege-proof.yml`: retained; it invokes the dedicated `devtools/postgres_privilege_proof/run.sh` proof.

**Deletion decision:** no remaining workflow was deleted. The three security/installer workflows have distinct, extant proof assets and deleting them would remove validation coverage rather than remove confirmed dead automation. The two test workflows are also distinct (Catalog/Measurement PostgreSQL vs Geo/PostGIS).

**Execution policy:** no workflow or test was run during this cleanup. Future execution requires an explicit manual dispatch and an agreed test scope. Full-suite execution is not part of routine validation.


## 2026-12-05 — C8.1 row-10 PostgreSQL verification update

**Active stage remains C8.1 — OPEN / BLOCKING. C8.2 Category Transfer remains blocked.**

The three independent-connection review/publication race tests have now passed on PostgreSQL 18.6. GitHub Actions run [47545642030](https://github.com/reza-7367/pinmarket-product/actions/runs/47545642030), tested commit `e006f0aade3b29498dadf449bdedc0cea025471f`, ran `catalog.test_review_workflow.CatalogReviewPublicationRaceConcurrencyTests`: **3/3 passed in 3.608 seconds**. The scenarios cover decision-first/group-create-second, group-create-first/decision-second, and withdrawal-first/group-create-second. They confirm actual ReviewRequest lock waiting, final request/decision/group/member state, worker termination, and paired Audit/Outbox event identity and linkage. Django checks and `makemigrations --check --dry-run` completed; a non-fatal `gis.W001` warning noted runner GDAL 3.8.4. The Full Catalog/Measurement regression was skipped; no Full Suite was run.

**Disposition:** lock-order schedule row 10 is CLOSED for the three tested same-ReviewRequest schedules. Row 9 remains CLOSED by its scoped structural proof. This does not close C8.1: rows 1, 4, 5, 7, 8 and 11 remain partial/open; rows 6 and 12 remain blocked by Category Transfer/verifier/Runtime prerequisites; global FK/deferred/trigger/unique-index wait graph and actual non-owner Runtime effective grants remain open. No production code, SQL, migration, role/grant, key/secret, database, deployment, or Feature Flag change was made.

**Next authorized action:** continue read-only reconciliation of the remaining partial/open schedules, beginning with row 1 (endpoint-revision publication vs relationship-revision creation). Identify the exact shared rows and lock prefixes before authorizing any additional test or source change. Do not repeat rows 9/10. Do not run tests until the exact next focused scope is agreed.

**Documentation verification:** this update records existing evidence only; no test, workflow, migration, database operation, or application change was executed for this documentation batch.

## 2026-12-05 — C8.1 row-1 endpoint lock-order reconciliation

Read-only source comparison closed lock-order schedule row 1 at the application-service level. Relationship revision creation and publication acquire endpoint revisions using the same `(typed level, identity PK, revision PK)` sort, then use the same Product → ProductModel → ProductVariant identity-chain helper and ascending PK order. Existing-relationship edits acquire the relationship identity after that shared prefix; new-relationship creation inserts a new identity only after the prefix and therefore adds no pre-existing aggregate lock. Preserve the existing endpoint-sort and relationship-edit/publication regressions; no duplicate test was added or run.

**Scope limit:** this structural proof does not close FK key-share/deferred waits, trigger-acquired locks, unique-index conflicts, direct SQL, or the actual Runtime privilege boundary. C8.1 remains OPEN/BLOCKING; C8.2 remains blocked. At the time of this row-1 review, rows 4, 5, 7, 8 and 11 were still awaiting their later focused PostgreSQL runs; those rows are now updated in the execution checkpoint below. Rows 6 and 12 remain blocked.

**Next authorized action:** continue read-only reconciliation of row 4 (CategoryAttribute creation vs AttributeDefinition ENTITY Scope creation). Identify the exact shared rows and lock prefixes before authorizing a test or source change. No tests, workflows, SQL, migrations, or database operations were run for this review.

## C8.1 row-4 reconciliation — 2026-12-05

The read-only audit found that row 4's existing test was already present in the active branch, contrary to the prior coverage-table entry. Preserve it; do not add a duplicate:

- Test: `catalog.test_governance.CatalogAttributeScopeLockOrderTests.test_category_attribute_and_entity_scope_creation_serialize_on_definition_identity`.
- `create_category_attribute()` locks CategoryRevision → AttributeDefinition → final edit-draft Assignment authorization.
- AttributeDefinition ENTITY Scope creation locks/re-reads AttributeDefinition → existing Scope (if any) → final scope-management Assignment authorization; new Scope creation checks authority before insertion.
- CategoryAttribute creation does not lock CatalogScope. The two service paths therefore serialize on AttributeDefinition and do not establish a reverse Scope-row edge.
- The existing test uses independent PostgreSQL connections, observes the Scope worker waiting on the AttributeDefinition row through `pg_stat_activity`, and checks both operations complete with exactly one CategoryAttribute and one ENTITY Scope.

**Status: PASS — the existing row-4 method passed in GitHub Actions run #19 on PostgreSQL 18.6 / PostGIS 3.6.4 (1 test, 2.106s).** The earlier workflow at `e006f0aade3b29498dadf449bdedc0cea025471f` ran only the ReviewRequest race class and remains unrelated. Do not add another test.

C8.1 remains OPEN / BLOCKING. Global database-level FK/deferred/trigger/unique-index waits, signed verifier integration and actual non-owner Runtime grants remain open; C8.2 remains blocked. **Next authorized review:** the service-level race for row 5 has since passed in Actions run #22. Move to the remaining global database-level FK/deferred/trigger/unique-index wait graph and actual non-owner Runtime privilege boundary; rows 6 and 12 remain blocked by their documented prerequisites.


## C8.1 row-5 reconciliation — 2026-12-05

**ProductRelationship edit vs ProductRelationship ENTITY Scope creation: PASS —** the exact two-connection PostgreSQL race passed in Actions run #22 (1 test, 2.595s). See the current execution checkpoint below.

Read-only source review at the active branch found:

- Edit path: endpoint revisions → endpoint identity set → ProductRelationship identity → batched final `catalog.edit_draft` Assignment locks.
- ENTITY Scope path: ProductRelationship identity → existing CatalogScope (if any) → scope-management Assignment; when no Scope exists, authority is checked before Scope insertion.

Both paths acquire the shared ProductRelationship identity before final Assignment authorization. Scope creation does not acquire endpoint rows; relationship editing does not acquire CatalogScope. No reverse shared-row edge was found in this pairwise service schedule.

Adjacent tests remain useful structural/semantic regressions: `test_existing_relationship_edit_locks_identities_before_assignments`, `test_relationship_entity_scope_grants_only_that_relationship`, `test_existing_scope_lookup_locks_scope_before_actor_assignment`, and edit-vs-publication coverage. The exact same-ProductRelationship edit-vs-ENTITY-Scope two-connection race was added and passed in Actions run #22 (1 test, 2.595s); preserve it and do not duplicate it.

C8.1 remains OPEN / BLOCKING because global database-level waits and actual non-owner Runtime grants remain open; C8.2 remains blocked. The row-5 focused race was subsequently added and passed in Actions run #22; row 7 is documented below.


### 2026-12-05 — C8.1 row-7 Scope grant/revoke reconciliation

Row 7 is **PASS**: the exact revoke-wins/existing-Scope-lookup race passed in Actions run #24 (1 test, 1.211s). The lookup waited on the existing Scope row, then rejected with `PermissionDenied` after the management Assignment was revoked. See the current execution checkpoint below.

At the time of the row-7 source-only review no test had run; the exact race was subsequently implemented and passed in Actions run #24. C8.1 remains OPEN / BLOCKING; C8.2 remains blocked. Row 8's combined race was then added and passed in Actions run #25.


### 2026-12-05 — C8.1 row-8 concurrent Scope creation / authority revocation

Row 8 is **PASS**: the exact two-actor Scope-creation race with authority revocation of the waiting loser passed in Actions run #25 (1 test, 2.069s). The loser waited on the target Category identity and was denied after revocation; exactly one Scope and creation event remained. See the current execution checkpoint below.

At the time of the row-8 source-only review no test had run; the exact combined race was subsequently implemented and passed in Actions run #25. C8.1 remains OPEN / BLOCKING; C8.2 remains blocked. Row 11's two valid media races were then added and passed in Actions run #28.


### 2026-12-05 — C8.1 row-11 media Asset/Derivative/Usage reconciliation

Row 11 is **PASS**: both valid same-Asset rights-review-vs-attach lock-winner orders passed in Actions run #28 (2 tests, 7.370s). See the current execution checkpoint below; the existing removal-vs-publication test remains preserved.

At the time of the row-11 source-only review no test had run; both valid rights-review-vs-attach interleavings were subsequently implemented and passed in Actions run #28. The row-7 and row-8 races also passed in runs #24 and #25. Rows 6 and 12 remain blocked by Category Transfer/verifier/Runtime prerequisites.


### 2026-12-05 — C8.1 VariantPackage schedule rows 2 and 3

- **Row 2 — PASS:** the exact independent-connection PostgreSQL test `test_concurrent_variant_package_creation_and_publication_do_not_invert_identity_assignment` passed in GitHub Actions run #18 on PostgreSQL 18.6 / PostGIS 3.6.4 (1 test, 2.435s). It observes package creation waiting behind publication's Product-family identity lock through `pg_stat_activity`, then asserts both workers complete. Preserve it; no duplicate test is needed.
- **Row 3 — CLOSED by scoped service-level structural proof:** VariantPackageRevision creation reads an immutable PUBLISHED ProductVariantRevision without locking it, then takes Product-family identity → VariantPackage → final Assignment locks. Publication locks target DRAFT revisions first, then the same Product-family identity/VariantPackage prefix. A newly created package revision cannot already be an approved publication-group member. The existing structural test proves the immutable pin is not row-locked; no valid opposite-order shared-row race was identified.

No code or test changed for this row-3 structural review. Row 3 closure does not close database-level FK/deferred/trigger/unique-index waits or the actual non-owner Runtime privilege gate. The later focused runs #18, #19, #22, #24, #25 and #28 have since passed the row-2/4/5/7/8/11 schedules. C8.1 remains OPEN / BLOCKING; C8.2 remains blocked. The next work is the global database-level wait graph and actual non-owner Runtime proof, not repeated service-level races. Do not run a Full Suite.


## 2026-12-05 — continuation checkpoint: test delegation and execution boundary

The active branch was rechecked at `d0fc2aec5c809a83a9dc2cb4736a2540029d1a44`. The exact row-2 test remains present as `catalog.test_publication.ProductRevisionPublicationLockOrderTests.test_concurrent_variant_package_creation_and_publication_do_not_invert_identity_assignment`; the exact row-4 test remains present as `catalog.test_governance.CatalogAttributeScopeLockOrderTests.test_category_attribute_and_entity_scope_creation_serialize_on_definition_identity`. Preserve both; do not add duplicates.

The owner has already delegated risk-based test selection and execution to ChatGPT: run the narrowest relevant test first, expand only when technically justified, and reserve Full Suite for a genuine last resort. Do not ask for separate authorization for each focused test. This standing delegation does not override environment limitations or authorize migrations, DDL, role/grant changes, deployment, or production operations.

This accurately described the earlier documentation-only checkpoint. It was superseded when the push-triggered PostgreSQL workflow was enabled and focused runs #18, #19, #22, #24, #25 and #28 completed; their evidence is recorded in the latest execution checkpoint below. The next executable batch, when a PostgreSQL runtime is available, is the exact row-2 method, followed by the existing row-4 method and then the specifically missing row-5/7/8/11 races according to the coverage matrix. Do not run a Full Suite merely to refresh documentation.

C8.1 remains OPEN / BLOCKING; rows 2, 4, 5, 7, 8 and 11 now have focused PostgreSQL execution evidence. Rows 6 and 12 remain blocked by their documented prerequisites, and the global database-level lock graph plus actual non-owner Runtime privilege proof remain unresolved. C8.2 remains blocked.


## 2026-12-05 — GitHub Actions focused PostgreSQL execution checkpoint

The existing `.github/workflows/catalog-postgres-tests.yml` was extended with a tightly scoped `push` trigger for branches matching `catalog-test-run/**`, filtered to changes to `.github/catalog-test-trigger.txt`. The existing manual `workflow_dispatch` interface remains available. The workflow change is committed on the active branch `feature/f1-provisioning-installer` at `c6a5e037d6d176c0eef844848cd11ced6c69fce8`. Tests were run on the isolated `catalog-test-run/c8-1` branch; no application source or test code was changed for this execution.

Focused results, both on PostgreSQL 18.6 / PostGIS 3.6.4:

- **Row 2 — PASS:** `ProductRevisionPublicationLockOrderTests.test_concurrent_variant_package_creation_and_publication_do_not_invert_identity_assignment`; 1 test, 2.435s, OK. GitHub Actions run #18: https://github.com/reza-7367/pinmarket-product/actions/runs/47551834691 (tested commit `1cbe528608b42a17722cc3d75efd8949cef4792e`). The test observed the real PostgreSQL lock wait and verified both worker operations completed.
- **Row 4 — PASS:** `CatalogAttributeScopeLockOrderTests.test_category_attribute_and_entity_scope_creation_serialize_on_definition_identity`; 1 test, 2.106s, OK. GitHub Actions run #19: https://github.com/reza-7367/pinmarket-product/actions/runs/47551964479 (tested commit `8fb856fc5a004cdb2790726894a9d5f56d00a7cd`). The test observed the real wait on `catalog_attributedefinition` and verified both operations completed with exactly one CategoryAttribute and one ENTITY Scope.
- Django system checks and `makemigrations --check --dry-run` passed in both runs. The only reported warning was the existing non-fatal `gis.W001` warning because the runner has GDAL 3.8.4; the workflow's PostGIS 3.6.4 requirement was met.
- Full Catalog/Measurement regression was intentionally skipped. No broad suite was run.

**Updated C8.1 disposition:** rows 2, 4, 5, 7, 8 and 11 now have focused PostgreSQL execution evidence. Rows 1, 3 and 9 remain closed by scoped structural proofs; row 10 remains covered by its three passing PostgreSQL schedules. C8.1 nevertheless remains **OPEN / BLOCKING**: rows 6 and 12 are blocked by their documented prerequisites; the global database-level FK/key-share/deferred/trigger/unique-index wait graph, direct-DML dispositions, signed verifier integration and actual non-owner Runtime effective-grant proof remain unresolved. C8.2 remains blocked.

For future focused runs, change the test label(s) in `.github/catalog-test-trigger.txt` and push that change to a branch matching `catalog-test-run/**`. The workflow reads the label(s) from that file and executes only those tests. Do not use this trigger to run a Full Suite.



## 2026-12-05 — C8.1 focused PostgreSQL execution checkpoint (latest)

The Catalog PostgreSQL workflow now supports controlled push-triggered execution on `catalog-test-run/**`, filtered to changes in `.github/catalog-test-trigger.txt`. Test labels are read one per line; the parsing issue found in the first trial was corrected. The original manual `workflow_dispatch` interface remains available.

**Validated on PostgreSQL 18.6 / PostGIS 3.6.4:**

| C8.1 row | Focused result | GitHub Actions |
|---|---:|---|
| 2 — VariantPackage creation vs Product-family publication | 1 test PASS, 2.435s | https://github.com/reza-7367/pinmarket-product/actions/runs/47551834691 |
| 4 — CategoryAttribute vs AttributeDefinition ENTITY Scope | 1 test PASS, 2.106s | https://github.com/reza-7367/pinmarket-product/actions/runs/47551964479 |
| 5 — ProductRelationship edit vs its ENTITY Scope | 1 test PASS, 2.595s | https://github.com/reza-7367/pinmarket-product/actions/runs/47552804587 |
| 7 — revoke management authority vs existing-Scope lookup | 1 test PASS, 1.211s | https://github.com/reza-7367/pinmarket-product/actions/runs/47552891935 |
| 8 — concurrent Scope creation vs revocation of the loser | 1 test PASS, 2.069s | https://github.com/reza-7367/pinmarket-product/actions/runs/47553033469 |
| 10 — same-ReviewRequest publication races | 3 tests PASS, 3.608s | https://github.com/reza-7367/pinmarket-product/actions/runs/47545642030 |
| 11 — media rights review vs attach, both lock-winner orders | 2 tests PASS, 7.370s | https://github.com/reza-7367/pinmarket-product/actions/runs/47553411070 |

Django system checks and `makemigrations --check --dry-run` passed in these focused runs. The only warning was non-fatal `gis.W001` due to runner GDAL 3.8.4. Full Catalog/Measurement regression was intentionally skipped; no Full Suite was run. The four newly added race tests are integrated into the active branch.

**C8.1 remains OPEN / BLOCKING.** Rows 6 and 12 remain blocked by their prerequisites. The global database-level FK/key-share/deferred/trigger/unique-index wait graph, direct-DML dispositions, signed verifier integration and actual non-owner Runtime effective-grant proof are not yet closed. C8.2 remains blocked. Next work should address the remaining database/Runtime gates, not repeat the passed service-level schedules.


### C8.1 supplemental trigger evidence — 2026-12-05

Catalog migration 0048 aligns typed attribute-value trigger locks with the parent-first revision order. The targeted direct-MODEL-DML PostgreSQL schedule passed in Actions run [47561078279](https://github.com/reza-7367/pinmarket-product/actions/runs/47561078279) (1 test). This is a scoped trigger-path proof only; it does not close the global FK/deferred/unique-index/sequence graph or Runtime privilege gate. See the implementation status, coverage report, and lock-order plan for the exact scope. C8.1 remains OPEN / BLOCKING.


## 2026-12-05 — AttributeValueChoice direct-DML trigger audit

A read-only source/migration review at the current checkpoint identified a separate lock-order inversion in the AttributeValueChoice INSERT path. Migration 0032's BEFORE INSERT cardinality trigger locks the AttributeValue row first; migration 0009's subsequent integrity trigger locks the joined owner revision chain and then CategoryRevision. The supported service path locks CategoryRevision → ProductRevision → dependent owner revision → AttributeValue. A direct-DML writer can therefore hold the value row while waiting for a parent revision that a service writer holds while waiting for the value row.

This is a new source-proven candidate wait cycle, not a reproduced deadlock. The previous migration 0048 / Actions run #32 covers direct typed AttributeValue INSERT only and does not cover AttributeValueChoice. No code, migration, test, database, or Runtime grant was changed in this audit batch; no test or workflow was run.

**Next authorized batch:** implement a forward-only migration after 0048 that redefines both AttributeValueChoice trigger functions to acquire CategoryRevision → ProductRevision → dependent owner revision → AttributeValue, with parent-pin revalidation; then run one focused independent-connection PostgreSQL schedule for MODEL-scope direct AttributeValueChoice INSERT. Source-review PRODUCT, VARIANT, and DELETE branches. Preserve all prior PASS evidence and do not run Full Suite.

C8.1 remains **OPEN / BLOCKING**. This finding adds to the direct-DML blocker list; it does not alter the existing 12-row schedule matrix or close any global FK/key-share/deferred/unique-index/sequence or non-owner Runtime gate. C8.2 remains blocked.


## 2026-12-05 — AttributeValueChoice trigger lock-order correction

The source-proven inversion in the two AttributeValueChoice BEFORE triggers was corrected in forward-only Catalog migration `0049_attribute_value_choice_trigger_lock_order.py`. Both `catalog_attribute_value_choice_cardinality_guard_fn()` and `catalog_attribute_value_choice_integrity_guard_fn()` now discover owner IDs without retained locks, then lock/revalidate CategoryRevision → ProductRevision → dependent Model/Variant revision → AttributeValue. The cardinality trigger no longer locks the value row before the parent chain. Existing trigger names/attachments and choice integrity checks are preserved; reverse SQL restores the prior function bodies.

**Focused evidence:** `catalog.test_attribute_trigger_lock_order.CatalogAttributeTriggerLockOrderTests.test_direct_model_choice_insert_obeys_parent_first_lock_order` passed in GitHub Actions run [47562430745](https://github.com/reza-7367/pinmarket-product/actions/runs/47562430745), run #33. The run tested isolated commit `b8612055aaec9b1ddf7fed9a42b408d5801f6904`, PostgreSQL 18.6 / PostGIS 3.6.4: **1 test, 4.256s, OK**. Django checks and `makemigrations --check --dry-run` passed; the existing non-fatal GDAL 3.8.4 `gis.W001` warning remained. Full Catalog/Measurement regression and Full Suite were skipped.

The exact tested migration and test blobs (`256809c6c775c0377ac81cae87f8a7100ee38cdd`, `def96b12ca7d9c02c643c0ee3b9d608e30383c79`) are integrated into active branch `feature/f1-provisioning-installer`. This proves the MODEL-scope direct INSERT schedule only; PRODUCT, VARIANT, and DELETE branches were source-reviewed, not separately scheduled. It does not close other trigger/FK/key-share/deferred/unique-index/sequence waits, signed verifier integration, or the actual non-owner Runtime privilege gate.

C8.1 remains **OPEN / BLOCKING**. Continue with the remaining actual-schema implicit-wait and trigger inventory, then the verifier/Runtime gates. Preserve all existing PASS evidence; do not rerun this test or any previously passing schedule absent a relevant change. C8.2 remains blocked.


## 2026-12-05 — C8.1 final gate decision

**The C8.1 investigation checkpoint is concluded; the gate decision is NO-GO. C8.1 remains OPEN / BLOCKING and C8.2 remains blocked.** The final evidence assessment is recorded in `reports/CATALOG_C8_1_FINAL_GATE_DISPOSITION_2026-12-05.md`.

The focused service-level schedules and the MODEL direct-DML proofs from migrations 0048/0049 remain valid and must not be repeated without a relevant change. They do not establish the exhaustive final-schema implicit-wait graph or the actual intended non-owner Runtime privilege boundary. The historical PostgreSQL inventory was run against a disposable migrated schema and predates the final 0048/0049 state; it is not proof of target Runtime grants or successful ordinary workflows under the final grant model. Generic verifier operation 1, signed CATEGORY/ENTITY Scope-create operations 4/5, owner/migrator bootstrap acceptance, Category Transfer row 6 and actual Runtime row 12 remain blocked.

**Next authorized work is limited to C8.1 closure:** refresh the final-schema inventory; finish the concrete FK/key-share/deferred/unique-index/trigger/sequence wait reconciliation; freeze per-object direct-DML dispositions; complete actual-schema verifier operations and signer/Actor binding; then prove effective privileges and ordinary workflows under the intended non-owner Runtime login. Only after these results are recorded and reviewed may C8.1 be accepted and C8.2 begin. No C8.2 adapter, production verifier DDL, production grant/key/deployment or merge is authorized by this checkpoint.


## 2026-12-05 — C8.1 schema inventory execution checkpoint

**Repository migration-derived schema inventory: PASS (disposable PostgreSQL only). C8.1: OPEN / BLOCKING. C8.2: BLOCKED.**

- The dedicated workflow `.github/workflows/catalog-schema-inventory.yml` was added and executed successfully in Actions run [47565654137](https://github.com/reza-7367/pinmarket-product/actions/runs/47565654137), tested commit `3771cbedfc34bd687a41a3d0b48ccfbe3939498c`.
- PostgreSQL 18.6 / PostGIS 3.6.4; all Catalog migrations 0001–0049 and Measurement migrations 0001–0004 applied successfully from an empty disposable database through `pinmarket_migrator → pinmarket_owner`.
- Read-only schema inventory was captured under Runtime, Migrator, Owner and Verifier identities and uploaded as artifact `15952370356`.
- Catalog + Measurement inventory: 49 tables; 171 validated DEFERRABLE INITIALLY DEFERRED FKs; 134 unique/primary indexes, 45 partial unique; 49 sequences; 648 constraints; 123 enabled non-internal triggers; 88 attached trigger functions; 93 functions with PUBLIC EXECUTE, all SECURITY INVOKER.
- The earlier 74-sequence figure remains unreconciled against the new counts (49 Catalog/Measurement; 79 across all public schemas). See `docs/reports/CATALOG_C8_1_SCHEMA_INVENTORY_2026-12-05.md`.
- **Boundary:** this proves the exact repository migration set and inventory SQL in a disposable database. It does not prove the actual target Runtime login, existing database ACLs, final grant matrix, positive Django workflows under least privilege, or the global wait graph. No production database/role/grant/key was accessed or changed.
- The first inventory attempt exposed a workflow-only newline quoting defect at the Owner-role capture; it was fixed before the successful retry. The successful run completed all steps and uploaded the artifact.
- **Next action:** complete the concrete FK/key-share, deferred-commit, unique/partial-index, trigger and sequence wait-for reconciliation using this frozen inventory. Add only missing independent-connection schedules for specific unresolved edges; preserve all existing PASS evidence and do not run Full Suite.


## 2026-12-06 — Post-0050 C8.1 evidence reconciliation

**Repository-derived inventory through Catalog 0050: PASS in disposable PostgreSQL CI only. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.** See `docs/reports/CATALOG_C8_1_POST_0050_EVIDENCE_2026-12-06.md`.

The PostgreSQL 18.6 / PostGIS 3.6.4 inventory workflow [47568479854](https://github.com/reza-7367/pinmarket-product/actions/runs/47568479854), artifact `15952798672`, applied Catalog migrations 0001–0050 and Measurement 0001–0004 from an empty disposable database. Its manifest identifies migration snapshot `697fba3b74f327975cf08e0a636302e10a5e3ece`. It captured read-only inventories under Runtime, Migrator, Owner, and Verifier identities. This supersedes the prior post-0049 checkpoint only for migration-application/inventory-capture freshness; post-0049 counts are not silently restated as newly recalculated post-0050 counts.

The synthetic Runtime can CONNECT and has schema USAGE but has no effective table DML/SELECT or sequence privileges in this harness. The function ACL capture includes PUBLIC EXECUTE; this is not a Runtime-specific grant nor proof of a fixed verifier allowlist. These synthetic grants do not prove actual target Runtime identity or successful ordinary Django workflows. No production role/grant/key/database was accessed or changed.

Migration 0050 and its focused trigger lock-order test are recorded separately: [run 47568137455](https://github.com/reza-7367/pinmarket-product/actions/runs/47568137455), 1 test, OK. Five partial-unique concurrency tests passed in [run 47568363254](https://github.com/reza-7367/pinmarket-product/actions/runs/47568363254), 5 tests, OK. Both test runs used isolated disposable branches based on the active-branch code, not the active branch itself. Preserve this scope distinction.

**Next authorized action:** use the captured post-0050 artifact and migration source to complete concrete FK/key-share/deferred/unique-index/trigger/sequence wait reconciliation and per-object privilege classification. Keep C8.2 blocked; do not broaden Runtime grants to make the synthetic harness pass.


## 2026-12-06 — Post-0050 filtered object counts and first FK graph pass

The Runtime inventory artifact was parsed by object scope. Catalog + Measurement totals through migration 0050 are: **49 tables; 171 validated DEFERRABLE INITIALLY DEFERRED FKs (all NO ACTION on UPDATE/DELETE); 134 unique/primary/exclusion indexes (45 partial unique); 648 constraints; 123 enabled non-internal triggers (117 on Catalog tables, 6 on Measurement tables); 88 distinct attached Catalog/Measurement trigger functions; 49 sequences; and 93 Catalog/Measurement routines with effective EXECUTE under the synthetic Runtime identity, all SECURITY INVOKER.** Whole-public-schema totals must remain separate (216 FKs, 191 unique/primary/exclusion indexes with 47 partial, 993 constraints, 126 triggers, 79 sequences, 872 PUBLIC EXECUTE ACL entries).

A source/target FK graph over the 171 Catalog/Measurement-source edges has 11 non-trivial strongly connected components, including the identity↔revision pairs for Category, Product, Model, Variant, AttributeDefinition, AttributeChoice, Brand, ProductRelationship, VariantPackage and MeasurementUnit, plus GTINAssignment↔GTINChangeRequest. CategoryRevision parent and GTINAssignment supersedes each add a self-reference. These are referential-dependency SCCs, not proof of deadlock cycles; all 171 constraints are initially deferred, so commit-time key-share/constraint-trigger timing must be analyzed explicitly.

Two inbound cross-domain FKs from Commerce tables into Catalog identities are present and must not be omitted: commerce_commercialpackage.variant_package_id → catalog_variantpackage.id and commerce_storeproduct.product_variant_id → catalog_productvariant.id (both deferred, NO ACTION). The full graph findings and bounded next analysis are recorded in docs/reports/CATALOG_C8_1_POST_0050_LOCK_GRAPH_INVENTORY_2026-12-06.md.

The 93 Catalog/Measurement routines are effectively executable by synthetic Runtime because of PUBLIC EXECUTE ACLs; this is not an explicit Runtime grant or fixed Verifier allowlist. 88 are trigger functions; the remaining helper functions need separate classification. Runtime still has no effective table or sequence privileges in the harness, so positive ordinary Django workflow compatibility is unproven. Do not treat this as a deployable grant model.

No new concurrency test was run in this structural pass. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.

## 2026-12-07 — C8.1 current-source Runtime / lock-path reconciliation

**Disposition: source reconciliation PARTIAL; C8.1 remains OPEN / BLOCKING — NO-GO. C8.2 remains blocked.**

A read-only GitHub API review was performed against current `main` HEAD `0b614ec5d799591e97abfefd9e4bf0d7f364f89b`. Current Django service source confirms `select_for_update()` usage across authorization, Category Transfer helpers, GTIN, revisions, publication, review, and Measurement services. Current migration source independently confirms invoker-security trigger-dependent writes for Product initial Category history, Category Transfer decision → aggregate status, and MeasurementUnitRevision → MeasurementUnit counter/current pointer.

This confirms the Runtime compatibility blocker: a SELECT-only Runtime principal cannot execute the current ORM row-lock paths; the synthetic read-only privilege proof is a negative candidate test, not a deployable Runtime design. Broad UPDATE grants are not approved. The final choice among narrow column privileges, a fixed SECURITY DEFINER coordinator, advisory locks, or another reviewed protocol remains open.

The post-0050 inventory counts (171 deferred FKs, 11 referential SCCs, two inbound Commerce FKs, 45 partial unique indexes, 49 Catalog/Measurement sequences, 123 triggers, 88 trigger functions, 93 effective EXECUTE routines) remain artifact-derived historical disposable-CI evidence, not a fresh database query against this repository or a live target. SCCs do not establish deadlocks. The older 78-table / 74-sequence reference in Runtime matrix §6 is stale relative to the later filtered inventory and is not a current count.

The current Category Transfer service module still contains only sorted endpoint-lock and published-leaf validation helpers; no SUBMIT/DECIDE/REJECT/STALE/APPLY Django workflow was found. DQ-10 remains unresolved. No architecture option is selected.

**Evidence boundary:** source/document review only; no local Working Tree, tests, workflows, database, SQL, migration, role/grant, key, or application code was changed or executed. Detailed findings and reviewed blob SHAs are in [C8.1 Runtime / lock-path source reconciliation](reports/CATALOG_C8_1_RUNTIME_LOCK_PRIVILEGE_SOURCE_RECONCILIATION_2026-12-07.md).

**Next authorized action:** complete a concrete transaction-path matrix for the 11 FK SCCs and two inbound Commerce edges, then a per-object Runtime capability matrix for tables, columns, sequences, routines, PUBLIC/default ACLs, and trigger writes. Preserve passing schedules; add tests only for specific uncovered wait edges. Do not start C8.2 or broaden Runtime grants.

## 2026-12-07 — C8.1 FK / transaction-path matrix

**Disposition: PARTIAL SOURCE-LEVEL MATRIX COMPLETE; C8.1 remains OPEN / BLOCKING — NO-GO. C8.2 remains blocked.**

A read-only source reconciliation against current `main` HEAD `2949c93bd1d90b16623a3de9ba949e3dad8e42a7` maps all 11 post-0050 FK SCCs to their identity/revision FK cycle, current service writer paths, relevant trigger/measurement/Commerce cross-edges, and deferred/implicit wait questions. It also retains both inbound Commerce FKs: `commerce_storeproduct.product_variant_id → catalog_productvariant.id` and `commerce_commercialpackage.variant_package_id → catalog_variantpackage.id`.

**Important interpretation:** the SCCs are referential dependency cycles, not proof of database deadlocks. The transaction-level uncertainty is when deferred FK/constraint checks run relative to locks already held, and whether those checks, trigger-dependent writes, or unique-index conflicts can form a wait cycle. The report does not invent a deadlock or claim a PostgreSQL wait graph has been observed.

The 45 partial unique indexes are mapped by family (AttributeValueChoice 3; CatalogMediaUsage 12; CatalogReviewRequest 12; CatalogRoleAssignment 1; CatalogScope 10; GTINChangeRequest 3; ProductCategoryAssignment/ProductCategoryTransfer 3; MeasurementUnit 1). The prior aggregate five-test PASS record is preserved, but the current repository evidence does not map those five tests to every predicate/family; no wider coverage claim is made. Existing service-level PASS and structural proofs remain scoped and are not rerun.

The exact source paths, current model/service/migration blob SHAs, matrix, evidence gaps, and next bounded proof plan are recorded in [C8.1 FK / transaction-path matrix](reports/CATALOG_C8_1_FK_TRANSACTION_PATH_MATRIX_2026-12-07.md).

**Tests/workflows:** none run in this source review. **Database/runtime:** not accessed. **Local Working Tree:** not inspected. No code, SQL, migration, grants, or verifier changed. DQ-10 remains unresolved.

**Next authorized action:** complete the per-FK constraint-name/column inventory, trace Commerce writer callsites, map all 45 partial-index predicates to exact service/test/run evidence, and classify all 49 sequences. Only then propose additional COMMIT/ROLLBACK schedules for specific uncovered wait edges and prepare the per-object Runtime capability matrix. Do not start C8.2 or broaden Runtime privileges.

## 2026-12-07 — C8.1 Commerce writer / sequence source audit

A bounded read-only source audit confirmed the two Commerce inbound FK fields and identified Django Admin as a concrete write surface: `commerce/admin.py` registers `StoreProduct` and `CommercialPackage`. `CommercialPackage.save()` runs `full_clean()` before persistence, but this is not a transaction lock guarantee. A previous apparent writer path was corrected: `stores.views.add_product` saves the separate `stores.Product` model, not `commerce.StoreProduct`.

The audit did not prove repository-wide writer closure or a Commerce-vs-Catalog COMMIT/ROLLBACK schedule. The raw post-0050 sequence-definition/ownership/consumer rows were not available in the reviewed repository documents; the 49 sequence names and consumers are therefore still unclassified. The stale 74-sequence count in the Runtime matrix remains unreconciled.

See [C8.1 Commerce writer and sequence source audit](reports/CATALOG_C8_1_COMMERCE_WRITER_SEQUENCE_SOURCE_AUDIT_2026-12-07.md). No tests/workflows, DB, SQL, local Working Tree, code, migration, grant, or verifier operations were performed.

**Next authorized action:** obtain the raw post-0050 inventory rows and classify all 49 sequences; complete the repository-wide Commerce FK writer scan, then continue the exact 171-FK constraint/column and 45 partial-index predicate-to-test maps. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.


## 2026-12-07 — Current-repository post-0050 inventory run checkpoint

The current repository's active `.github/workflows/catalog-schema-inventory.yml` was triggered on isolated branch `catalog-inventory-run/c8-1-exact-sequence-inventory-2026-12-07`, run [47700786121](https://github.com/a7367reza/Catalog/actions/runs/47700786121), head `42e92baca17e48dc666404ecf3ecb67ad7d39953`. At checkpoint, GitHub reports the job in progress during PostgreSQL service initialization; no artifact or conclusion is yet available. The legacy repository artifact 15952798672 is not a current-repository artifact and is not substituted.

See [C8.1 post-0050 inventory run checkpoint](reports/CATALOG_C8_1_POST_0050_INVENTORY_RUN_CHECKPOINT_2026-12-07.md). After completion, extract exact 49-sequence and 171-FK rows and update the source maps. No live target database was accessed. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.

## 2026-12-07 — Current-repository schema inventory run failure

Run [47700786121](https://github.com/a7367reza/Catalog/actions/runs/47700786121) completed with **failure**. The disposable PostgreSQL 18.6/PostGIS 3.6.4 service, role/database provisioning, dependency installation, and repository migrations (Catalog 0001–0050, Measurement through 0004, plus other installed app migrations) all succeeded. The first Runtime inventory capture failed because `devtools/postgres_privilege_proof/inspect_actual_schema.sql` is not tracked at the referenced path. The other three identity captures and artifact upload were skipped; no inventory artifact was produced.

This exposes a repository consistency defect: the active workflow, `devtools/postgres_privilege_proof/README.md`, and `run.sh` reference the absent SQL file. No exact sequence/FK data can be inferred from this run. See [failure analysis](reports/CATALOG_C8_1_POST_0050_INVENTORY_RUN_FAILURE_2026-12-07.md).

**Next action:** design/review and add the missing read-only inventory query, then rerun on a new isolated branch. Do not weaken the four-identity capture or substitute legacy artifact data. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.
## 2026-12-07 — Inventory SQL repair and retry

The missing `devtools/postgres_privilege_proof/inspect_actual_schema.sql` was added in [PR #7](https://github.com/a7367reza/Catalog/pull/7), merge commit `05c5e83d9aaf60da3e627cc0588b4dbf7c6b58fd`. The query is explicitly wrapped in a READ ONLY transaction and captures scoped object, constraint, index, sequence, trigger, routine and effective privilege data for all four workflow identities.

Retry run [47701464534](https://github.com/a7367reza/Catalog/actions/runs/47701464534) is in progress on an isolated branch at checkpoint; no conclusion or artifact is available yet. Static review is not SQL execution. See [inventory query repair checkpoint](reports/CATALOG_C8_1_INVENTORY_QUERY_REPAIR_CHECKPOINT_2026-12-07.md).
## 2026-12-07 — Post-0050 exact object inventory captured

Current-repository workflow [47701464534](https://github.com/a7367reza/Catalog/actions/runs/47701464534) passed all steps on PostgreSQL 18.6 / PostGIS 3.6.4 after applying Catalog 0001–0050 and Measurement 0001–0004. All four read-only identity captures and artifact upload succeeded (artifact 16009387090, expires 2027-01-05).

Filtered Catalog/Measurement inventory reconciles to 49 tables, 440 columns (285 not-null), 171 source FKs (all validated DEFERRABLE INITIALLY DEFERRED, NO ACTION), 134 unique/primary indexes, 45 partial unique indexes, 123 enabled non-internal triggers / 88 distinct attached functions, 93 routines, and 49 identity sequences. Two inbound Commerce FKs are confirmed with exact constraint names and columns. All 49 sequences are identity-owned by `pinmarket_owner` and map to Catalog/Measurement PK columns.

Runtime and Migrator have zero effective privileges across the 49 tables and sequences; Owner has all; Verifier has none. All 93 routines are nevertheless effectively EXECUTE by all four identities through default PUBLIC EXECUTE (NULL `proacl`), and all are SECURITY INVOKER. This is not an approved Runtime/Verifier policy and does not close the `select_for_update()` UPDATE-privilege blocker.

See [C8.1 exact post-0050 object inventory](reports/CATALOG_C8_1_POST_0050_EXACT_OBJECT_INVENTORY_2026-12-07.md). The exact 216 public FK rows are in the run artifact; the 171 Catalog/Measurement-source map still needs to be persisted as a durable source table. Per-index writer/test mapping, trigger wait analysis, verifier contract, and Runtime architecture remain open. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.

## 11. C8.1 durable FK source map — 2026-12-07

Live main before this batch: `6aabf61a5cc3886bb1567c46217fdc35476575eb`. The successful current-repository disposable inventory run 47701464534 / artifact 16009387090 was re-downloaded and parsed. Exactly 171 rows with `source_scope=catalog_measurement` were extracted from the Runtime capture's `FOREIGN_KEY_CONSTRAINTS_PUBLIC` section, sorted by source table and constraint, and persisted as a compressed CSV source map at [`reports/data/CATALOG_C8_1_FK_SOURCE_MAP_2026-12-07.csv.gz`](reports/data/CATALOG_C8_1_FK_SOURCE_MAP_2026-12-07.csv.gz). CSV SHA-256: `e618a462b1fc3c40c340d3d9340daf8854f9a4d15890dffc64c1131fe3a013d9`; all rows are validated DEFERRABLE INITIALLY DEFERRED NO ACTION on UPDATE/DELETE.

This closes the durable extraction/persistence item only. It does not close the 45 partial-index writer/test mapping, trigger/deferred wait analysis, five unattached routine classification, per-object Runtime privileges, SELECT FOR UPDATE blocker, signed verifier contract, or DQ-10. No architecture choice is approved. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.

**Execution evidence:** artifact download and local extraction/count/hash validation only; no app tests, DB transaction schedules, or new workflow were run. No target database, roles, grants, migrations, verifier, keys, or deployment were touched. Local working tree was not inspected.

**Next action:** map each of the 45 partial unique predicates to its owning writer callsites and exact existing test/run evidence; preserve prior aggregate evidence without generalizing it. Then continue only with concrete uncovered transaction edges and the Runtime per-object capability matrix.


## 2026-12-07 — 45 partial unique index writer/test evidence map

Completed a first-pass, predicate-specific source reconciliation for all 45 partial unique indexes. Added [the 45-row writer/test evidence map](reports/data/CATALOG_C8_1_PARTIAL_UNIQUE_INDEX_WRITER_TEST_MAP_2026-12-07.csv) and [its methodology/report](reports/CATALOG_C8_1_PARTIAL_UNIQUE_INDEX_WRITER_TEST_MAP_2026-12-07.md). Five exact predicate-specific concurrent wait/reject tests were identified: GTIN pending identifier, active role assignment, category scope, review category target, and Measurement base unit. Other rows are explicitly classified as functional-only, no-direct-concurrency evidence, or writer-gap; the aggregate five-test PASS is not generalized. No tests were run in this documentation pass. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved.

## 2026-12-07 — Product Category Assignment / Transfer writer trace

A source-level trace against base `c3102673f25843a7588b0551c50240c0d6da5ae7` established the Product initial-assignment trigger path and clarified the transfer writer gap. Migration 0038 installs `catalog_product_category_initial_assignment` AFTER INSERT on `catalog_product`; its SECURITY INVOKER function inserts the INITIAL assignment row. The ordinary service writer is `catalog/services/revisions.py::create_product()`, which inserts Product and relies on that trigger. The signed adapter is a separate verifier-backed path and its SQL body was not re-audited in this pass.

Migrations 0039/0041 provide guarded transfer request/decision triggers; two distinct side approvals move the aggregate to APPROVED, and rejection moves it to REJECTED. They do not apply the transfer. Migration 0050's TRANSFER assignment guard locks Category endpoints → Product → Transfer and validates the approved source/target, but does not insert the assignment itself, update Product.category, or mark the transfer COMMITTED. No complete application submit/decide/apply service was found in the reviewed Catalog app paths. Direct model inserts in `catalog/test_category_transfer.py` remain test fixtures, not production writer evidence.

The detailed trace and source boundaries are recorded in [C8.1 Product Category Assignment / Transfer writer trace](reports/CATALOG_C8_1_PRODUCT_CATEGORY_ASSIGNMENT_TRANSFER_WRITER_TRACE_2026-12-07.md). The three related partial-index CSV rows were refined. No tests/workflows/DB operations were run; GitHub API-only review; local Working Tree not inspected. No code, SQL, migration, trigger, grants, verifier or deployment changed.

**Current disposition:** C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved. **Next action:** incorporate Product-trigger dependent write into the Runtime capability/wait matrix and independently review the signed Product-create verifier SQL contract. Do not implement transfer lifecycle while the gate is blocked.

## 2026-12-07 — Signed Product-create verifier / trigger boundary reconciliation

A source-level trace against `d6c770491f1d392146767b58f3458835ddf9f6a0` reconciled the Product-create adapter, Stage 5 verifier SQL and Installer-managed history trigger. The adapter takes no locks and calls only `catalog_security.consume_signed_command`; the verifier owns the advisory/key/Category → Actor → RoleAssignment lock sequence and Product/ledger transaction. The migration's raw history trigger is INVOKER, while the installed state managed by the F1 Installer changes that function to SECURITY DEFINER owned by the separate NOLOGIN `pinmarket_initial_history_writer` role, with a pinned search_path, ACL and body hash. That role receives only Product SELECT, assignment INSERT and required sequence/schema usage; Runtime retains only the single consume EXECUTE entry point for the signed operation.

The Runtime Write Matrix §8.1 has been corrected; detailed evidence, source SHAs, tests and limits are in [C8.1 Signed Product Create verifier / trigger trace](reports/CATALOG_C8_1_SIGNED_PRODUCT_CREATE_VERIFIER_TRIGGER_TRACE_2026-12-07.md). Repository source includes real-schema signed-command and Django adapter tests, and the manual-dispatch F1 workflow includes them; this pass did not run or retrieve a current PASS. The feature flag remains disabled by default. No code, SQL, migration, Installer manifest, role/grant, trigger, key or deployment changed; GitHub API-only review; local Working Tree not inspected.

**Current disposition:** C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved. **Next action:** obtain a current-repository real-schema signed-command and Django adapter acceptance run, inspect its exact tested commit/logs, then continue the global per-object Runtime capability/wait graph. Do not enable the flag or implement Category Transfer.


## 2026-12-07 — Signed Product-create acceptance dispatch blocker

Re-read official `main` at `2cb1810e69cd12f45db3b1b0c7f876e6e2c404c7` and confirmed the F1 Provisioning Installer workflow is active (workflow ID `443090495`) and configured for manual `workflow_dispatch`. Its source includes the real migrated-schema signed-command suite and the Django adapter end-to-end test as Runtime. The available connected GitHub actions expose run/job/log/artifact reads and reruns, but no workflow-dispatch operation; rerun cannot create a new run. Consequently no current-main acceptance run was started or claimed, and no test PASS is established. This is a tooling capability blocker, not a workflow failure. See [C8.1 Signed Product Create acceptance dispatch blocker](reports/CATALOG_C8_1_SIGNED_PRODUCT_CREATE_ACCEPTANCE_DISPATCH_BLOCKER_2026-12-07.md) for the exact owner action and evidence requirements.

No tests/workflows or DB operations ran; no application/security/schema/role/grant/key/flag/deployment changes; GitHub API-only; local Working Tree not inspected. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved.

**Next action:** owner manually dispatches the workflow on `main`, verifies the tested SHA against current `main`, and preserves/inspects the real-schema and Django adapter logs. After that evidence is reviewed, continue the per-object Runtime capability/global wait graph. Do not enable the feature flag or start Category Transfer.


## 2026-12-07 — F1 signed Product-create acceptance run failure analysis

Owner-dispatched run [47775733191](https://github.com/a7367reza/Catalog/actions/runs/47775733191) ran on exact current-main SHA `1178f1268056ecb0d3a86c235e7fc185f3711c91` and failed in all three jobs. Synthetic Installer static tests: 8 run, 6 pass, 2 fail because the v5 manifest's pinned hash for `catalog_product_category_assignment_insert_guard_fn` (58145...) is stale against migration 0050's current source hash (d0ca...). The real migrated-schema Installer job applied Django migrations through Catalog 0050, then failed final Installer verification on the same mismatch; signed-command suite skipped. Django job failed at `manage.py check` with five Commerce `models.E034` errors for Index names longer than 30 chars; targeted signed Product-create tests did not run and real-schema adapter E2E skipped. No artifacts were uploaded.

See [C8.1 F1 acceptance failure analysis](reports/CATALOG_C8_1_F1_ACCEPTANCE_FAILURE_ANALYSIS_2026-12-07.md). Remediation requires (A) an explicit Installer manifest versioning decision before updating a manifest checksum already persisted in installer_state; preserve v5 if it may have been installed and consider a forward v6 path, and (B) a forward Commerce migration renaming the five indexes without editing 0001. Neither code nor security contract was changed in this documentation pass. After reviewed remediation, rerun the workflow on current main and require signed SQL + Django Runtime adapter E2E to complete.

C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved. Feature flag remains disabled; no target DB state is established. GitHub API-only; local Working Tree not inspected.

## 1.12 F1 Installer v6 versioning and migration-0050 compatibility — 2026-12-07

Owner approved the conservative v6 direction because no evidence establishes whether Installer v5 has been installed in Development, Staging, or Production. Current-source review confirms that simply adding `manifest_v5.json` and incrementing the version is insufficient: migration 0050 changes `catalog_product_category_assignment_insert_guard_fn`, so a previously installed v5 state can fail strict v5 predecessor verification after that migration. V6 must preserve the exact v5 package and implement a one-time, exact-body compatibility preflight for this single known migration change, while verifying every other v5 object strictly and performing final verification against the v6 manifest. Details and mandatory tests: [F1 Installer v6 versioning design review](reports/CATALOG_F1_INSTALLER_V6_VERSIONING_DESIGN_REVIEW_2026-12-07.md).

The independent Commerce blocker remains: five Django Index names exceed 30 characters and must be renamed in a new reversible Commerce migration; do not edit `commerce/migrations/0001_initial.py`. No implementation or tests were run in this review. Next: close the v5 predecessor compatibility design, then implement v6 and the Commerce migration in isolated, separately testable changes. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved; feature flag OFF.

## 1.13 F1 v6 predecessor compatibility contract — 2026-12-07

The detailed v5→v6 pre-upgrade contract is now documented in [F1 Installer v6 Pre-upgrade Compatibility Contract](design/F1_INSTALLER_V6_PREUPGRADE_COMPATIBILITY_CONTRACT.md). It closes the design analysis for the known migration-0050 body drift, including immutable v5 package requirements, exact one-function compatibility overlay, selected-manifest verification, roles/object transaction-boundary constraints, supported upgrade paths, and mandatory disposable-PostgreSQL tests.

Important implementation constraint: Python currently runs the roles and objects phases in separate transactions. To preserve atomicity without redesigning the runner, v6 must introduce no role/membership delta; the v5 roles phase must be a no-op on an existing v5 estate. The verifier must also use the selected manifest (`m`) for its restore-equivalent CHECK allow-list, not the current package manifest.

**Status:** DESIGN REVIEW COMPLETE — implementation not yet authorized. No code, Installer SQL, manifest, migration, DB, role/grant, key, feature flag, or deployment changed; no tests run. GitHub API-only; local Working Tree not inspected. C8.1 remains OPEN / BLOCKING — NO-GO. Next: owner review/approval of security-sensitive v6 implementation plan; Commerce index migration remains a separate approval/change.


## 1.14 F1 Installer v6 implementation and CI repair checkpoint — 2026-12-07

Owner authorization for the v6 implementation work package was given on 2026-12-07. Implementation is underway on isolated branch `f1/installer-v6-implementation`; v5 is preserved as a separate frozen predecessor package. The branch adds the exact migration-0050 compatibility preflight, selected-manifest verification, v6 state transition, no-role-delta constraint, and synthetic/real-schema acceptance coverage. Details and file scope are recorded in [F1 Installer v6 implementation checkpoint](reports/CATALOG_F1_INSTALLER_V6_IMPLEMENTATION_CHECKPOINT_2026-12-07.md).

The first implementation run [47793461385](https://github.com/a7367reza/Catalog/actions/runs/47793461385) failed on synthetic and real migrated-schema tests. Retrieved artifacts identified fixture and test-harness issues; follow-up corrections were committed. Run [47798720189](https://github.com/a7367reza/Catalog/actions/runs/47798720189), on implementation commit `75b36710c6d0619a706407591e0222e065892f23`, is in progress; all three jobs are still in PostgreSQL service setup. Draft review PR [#21](https://github.com/a7367reza/Catalog/pull/21) is open. No acceptance PASS is claimed. The separate Commerce index migration remains an independent blocker and must not be bundled into Installer v6.

**Status:** IMPLEMENTATION IN PROGRESS — ACCEPTANCE PENDING. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved; `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`. No target database, role/grant, key, feature flag, staging/production environment or deployment was changed. **Next:** inspect the pending workflow on its exact SHA, fix demonstrated failures only, and require successful synthetic, real-schema, Django, signed-command and Runtime adapter evidence before review/merge.


## 1.15 F1 Installer v6 follow-up CI result — 2026-12-07

Run [47798720189](https://github.com/a7367reza/Catalog/actions/runs/47798720189), tested code SHA `75b36710c6d0619a706407591e0222e065892f23`, has completed. Static Installer tests passed; the synthetic PostgreSQL suite passed (job `146560877225`), and the real Django-migrated-schema suite passed (job `146560876701`), including role provisioning, Django migrations, CLI install/verify/re-install/verify and Phase 4 integration tests. Artifacts `16050712730` and `16050243255` were uploaded.

The Django job failed at `manage.py check` (job `146560877252`) on the five known overlength Commerce index names (`models.E034`); independent signer and Runtime adapter E2E steps were skipped. This confirms the separate Commerce PR #19 remains a hard integration prerequisite. PR #19 is Draft/open/unmerged at `f41beee81f7666b53964dde7dc64a18e481c179a`; its scoped reversible migration, Django checks and 2/2 Commerce model tests passed, but it is not integrated. No exception or waiver is permitted.

**Status:** Installer v6 synthetic and real-schema test suites PASS; overall F1 acceptance BLOCKED / NOT ACCEPTED pending reviewed integration of PR #19 and a new exact-SHA full run including Django, independent signer, signed-command and Runtime adapter E2E. PR #21 remains Draft. C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved; `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`. No target DB, deployment, role/grant, key or production state touched.

## 1.16 Commerce prerequisite — ready for owner review — 2026-12-07

Commerce PR #19 is now **Ready for review**, open and unmerged. Its exact changed-file list does not include `commerce/migrations/0001_initial.py`; the forward/reverse migration and focused checks passed in runs [47786600086](https://github.com/a7367reza/Catalog/actions/runs/47786600086) and [47786977943](https://github.com/a7367reza/Catalog/actions/runs/47786977943). Both workflow jobs concluded success; the latter verifies all five old index names after reversing to 0003 and all five shortened names after applying 0004. This is focused Commerce acceptance only. Await owner review/merge; only after merge may it be integrated into Installer v6 acceptance. PR #21 remains Draft; overall F1 acceptance remains BLOCKED / NOT ACCEPTED.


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


## 2026-12-07 — F1 v6 + Commerce integrated acceptance result

Full F1 workflow [47805569218](https://github.com/a7367reza/Catalog/actions/runs/47805569218) completed with conclusion **SUCCESS** on tested code SHA `31435d741c205c68a2c12af369c26033e4314220`. All three jobs passed:
- Synthetic Installer tests (job `146582525921`): static checks, fresh/reinstall/verify, drift and fail-closed.
- Django + PostgreSQL job (job `146582526398`): P3 lock-order tests with two real connections, signed Product-create adapter, independent Ed25519 signer comparison, and Django adapter E2E against the real installed schema as Runtime.
- Installer on real Django-migrated schema (job `146582526479`): role/database provisioning in disposable CI, Django migrations, CLI install/verify/reinstall/verify and Phase 4 drift/fail-closed suite.

The latest Installer branch head is `c9513adbe121baf877f739510e8e499d505feb8d`. Comparing the tested SHA `31435d7` to that head shows only the F1 workflow trigger/comment and documentation changes; no application, migration, Installer SQL, manifest or test source changed after the successful tested code snapshot. Thus the integrated v6/Commerce code acceptance is PASS at the tested source scope. Run [47805710557](https://github.com/a7367reza/Catalog/actions/runs/47805710557) on earlier combined code SHA `230c2cbe2fe48a3720677258bf3c7467be2c1f21` was still in progress at the latest poll and is not needed to replace the later successful tested code snapshot.

**Disposition:** PR #21 remains OPEN / DRAFT / NOT MERGED. F1 Installer v6 + Commerce CI acceptance is now verified for the tested code snapshot; this is not overall Catalog acceptance, not C8.1/C8.2/C9 closure, and not staging/production qualification. `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`; no target database, grants, keys, deployment or production state changed.


## 2026-12-07 — C8.1 Runtime capability reconciliation checkpoint

The latest integrated F1 Installer v6 + Commerce workflow [47805569218](https://github.com/a7367reza/Catalog/actions/runs/47805569218) is independently confirmed SUCCESS with all three jobs passing. It tested code SHA `31435d741c205c68a2c12af369c26033e4314220`. Current PR #21 head at this reconciliation is `395c3c2036745c6c8a8977394f536ee854774205`; GitHub compare shows 8 commits ahead / 0 behind, with changes limited to the F1 workflow file and documentation. No application source, migrations, Installer SQL, manifest or test source changed after the tested snapshot. This supersedes older roadmap statements that the combined F1 run was pending or that the Commerce blocker remained unintegrated.

**F1 disposition:** Installer v6 + Commerce integrated CI acceptance PASS at the tested source scope. This is not overall Catalog acceptance, C8.1 closure, staging/production qualification, target DB verification or deployment authorization. PR #21 remains OPEN / DRAFT / NOT MERGED; `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`.

**C8.1 disposition remains OPEN / BLOCKING — NO-GO.** The exact 171-FK source map and 45 partial-index writer/test map are now durable; the 49-sequence ownership inventory is recorded. Remaining blockers are the per-object Runtime capability matrix, row-lock privilege compatibility for ordinary Django `SELECT FOR UPDATE` paths, exact routine/PUBLIC EXECUTE disposition, sequence consumers/privileges, trigger-dependent write paths, and concrete deferred-FK/unique-index wait schedules. The 11 FK SCCs are not deadlock proof. DQ-10 remains unresolved; C8.2 remains blocked.

See [C8.1 Runtime capability reconciliation checkpoint](reports/CATALOG_C8_1_RUNTIME_CAPABILITY_RECONCILIATION_CHECKPOINT_2026-12-07.md) for exact evidence boundaries and the bounded read-only next action. No tests/workflows were run for this documentation update; no code, SQL, grants, roles, database, keys, flags or deployment changed. Next: complete the read-only per-object Runtime / sequence / routine capability matrix and present the unresolved architecture alternatives for owner decision.

## 2026-12-07 — C8.1 sequence / routine reconciliation

The read-only current-branch review mapped all 49 post-0050 Catalog/Measurement identity sequences to their owning tables and source-observed insert consumers. The machine-readable map is [CATALOG_C8_1_SEQUENCE_CONSUMER_RECONCILIATION_2026-12-07.csv](reports/data/CATALOG_C8_1_SEQUENCE_CONSUMER_RECONCILIATION_2026-12-07.csv); source findings and exact limits are in [Runtime Sequence and Routine Reconciliation](reports/CATALOG_C8_1_RUNTIME_SEQUENCE_ROUTINE_RECONCILIATION_2026-12-07.md). This supersedes the earlier bounded-audit statement that the raw 49-sequence rows were unavailable. It does not close sequence privilege decisions: the disposable inventory shows Runtime/Migrator/Verifier 0/49 and Owner 49/49; only the dedicated Product initial-history writer receives explicit USAGE on the assignment sequence in the Installer.

The five functions outside the 88 captured trigger-attached functions were source-classified: three are helpers called from attached trigger functions; two are residual trigger functions after a later replacement or table removal. All 93 functions were observed with NULL proacl, therefore effective PUBLIC EXECUTE in the disposable inventory. No ACL or function was changed. The current v6 Installer's Runtime-callable signed Product-create API and dedicated verifier/writer roles pass integrated CI on the tested source SHA, but this does not settle the general Runtime boundary.

Architecture decision still open: F-01 in the runtime privilege proof review documents the competing Runtime-callable signed API and separate Governance executor trust models. DQ-10 remains unresolved, and the reviewed docs/decisions/ folder has no dedicated DQ-10 record; do not conflate DQ-10 with F-01 without locating its canonical record.

Next: complete the per-operation table/column and lock-target matrix, prove identity sequence behavior for each intended caller, and present F-01/DQ-10 alternatives for owner decision. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked. No tests ran for this documentation/source pass; no code, SQL, database, roles, grants, keys, feature flags or deployment changed.


## 2026-12-07 — C8.1 ORM row-lock callsite inventory

A static scan of the active branch identified 73 explicit Django select_for_update() callsites across 12 service modules. The [73-row callsite CSV](reports/data/CATALOG_C8_1_ORM_SELECT_FOR_UPDATE_CALLSITE_MAP_2026-12-07.csv) and [analysis report](reports/CATALOG_C8_1_ORM_ROW_LOCK_CALLSITE_INVENTORY_2026-12-07.md) are now persisted. This makes the ordinary Runtime row-lock dependency concrete across Revision, Authorization, GTIN, Publication, Review, Media, Lifecycle, Attribute Values, Relationships, Variant Packages, Category Transfer helpers and Measurement.

This is not the full lock graph: dynamic model families, joined rows selected without of=("self",), trigger SQL locks, raw SQL, cross-app MediaAsset/MediaDerivative, advisory locks, unique-index waits and deferred FK/key-share work remain to be expanded. PostgreSQL's UPDATE privilege requirement applies to every actual row-lock relation. No broad UPDATE or lock-only column grant is approved; no tests ran and no code/security behavior changed.

Next: expand all dynamic/joined/trigger targets, classify the actual caller identity per operation, and only then present lock-capability options. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10/F-01 unresolved.


## 2026-12-07 — C8.1 ORM / trigger lock-target expansion checkpoint

Read-only source review extended the 73-callsite ORM inventory with concrete typed AttributeValue models and owner revision families, publication/authorization dynamic identity families, cross-app MediaAsset/MediaDerivative locks, Catalog trigger SQL in migrations 0038–0050, Measurement revision trigger locks/writes, and the fixed Installer signed-command lock routines. See [C8.1 Lock-Target Expansion Checkpoint](reports/CATALOG_C8_1_LOCK_TARGET_EXPANSION_CHECKPOINT_2026-12-07.md).

Key findings: ordinary Django services directly lock MediaAsset and MediaDerivative outside the 49-table Catalog/Measurement inventory; Catalog Category Transfer triggers lock Category, Product, Transfer, authority Assignment and Actor rows; GTIN and typed AttributeValue triggers add further lock targets; Measurement revision triggers update the MeasurementUnit pointer/counter. The relevant Catalog/Measurement trigger functions are ordinary invoker functions, so their row locks and write side effects must be tested under the actual invoking principal. The Installer SECURITY DEFINER verifier locks remain a separate fixed operation and do not prove ordinary ORM compatibility.

The expansion is not a complete lock graph: query-level SQL capture for all default FOR UPDATE paths, exact dynamic registry closure, Commerce inbound writer/transaction paths, and caller-specific privilege/negative-DML proof remain open. No tests/workflows ran; no code, SQL, role, grant, ACL, key, feature flag or database changed. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked; DQ-10/F-01 unresolved. PR #21 remains OPEN / DRAFT / NOT MERGED. Next: complete caller-specific relation/column capability mapping and resolve the canonical DQ-10 record before any Runtime grant design.


## 2026-12-07 — C8.1 dynamic registry and Commerce FK expansion

Added [C8.1 Dynamic Registry and Commerce FK Expansion](reports/CATALOG_C8_1_DYNAMIC_REGISTRY_COMMERCE_FK_EXPANSION_2026-12-07.md). Source review closed the source-level membership of Publication's nine revision targets, Relationship's three endpoint levels, and Authorization's explicit scope-target allowlist. It also identified Commerce inbound FK edges from `commerce_storeproduct.product_variant_id` to `catalog_productvariant.id` and nullable `commerce_commercialpackage.variant_package_id` to `catalog_variantpackage.id`, both PROTECT. These are FK/key-share wait dependencies, not explicit ORM row-lock calls. CommercialPackage same-variant validation uses model `full_clean()`; concurrent invariant safety remains unproven. Inventory remains deferred.

PR #21 merge decision: hold for now. The current Draft head has no check runs/status contexts and no review records; the passing integrated Installer v6 workflow is on tested source SHA `31435d741c205c68a2c12af369c26033e4314220`, not the docs-updated head. Owner delegated timing, so no further permission is needed; exact-head CI and review are the remaining merge gate. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; no grants/ACLs/security architecture approved. No tests ran and no code/SQL/roles/grants/DB/deployment changed.


### Commerce writer-path clarification — 2026-12-07

Follow-up inspection confirms Commerce models are exposed through Django admin registrations; no dedicated `commerce/services.py` exists in this branch. Existing Commerce tests cover ownership contracts/index names, not FK concurrency or the CommercialPackage same-variant race. Also, `stores.views.add_product/product_edit` operate on the separate legacy `stores.models.Product`, not `commerce.StoreProduct` or `catalog.Product`. See section 8 of the [Dynamic Registry and Commerce FK Expansion report](reports/CATALOG_C8_1_DYNAMIC_REGISTRY_COMMERCE_FK_EXPANSION_2026-12-07.md). Commerce admin/model write paths and any actual external callsites remain to be tested; no Runtime lock/privilege conclusion follows.


## 2026-12-07 — C8.1 DQ-10-B authority reconciliation

The consolidated [Catalog/Commerce Decision Register](decisions/CATALOG_COMMERCE_DECISION_REGISTER.md) records **DQ-10-B — APPROVED (2026-11-22)**. This selects typed, operation/table-specific SECURITY DEFINER lock coordinators and signed write operations; fixed safe search_path; non-login verifier ownership; locks held in the caller's outer transaction; post-lock security-state revalidation; exact Runtime EXECUTE grants; and verifier-owned trigger-maintained writes. Broad table UPDATE grants must not be introduced merely to support ORM select_for_update().

This supersedes prior roadmap notes that DQ-10 remained unresolved or that no canonical DQ-10 record existed. DQ-10-B and F-01 are distinct identifiers. Where F-01's candidate alternatives conflict with DQ-10-B, the later approved DQ-10-B decision governs. Any remaining F-01 work is implementation-contract reconciliation, not an open owner choice between those alternatives. See [DQ-10-B authority reconciliation](reports/CATALOG_C8_1_DQ10_B_AUTHORITY_RECONCILIATION_2026-12-07.md).

**Current disposition:** C8.1 remains OPEN / BLOCKING — NO-GO because implementation and acceptance are incomplete. The 73 ORM lock callsites, trigger invoker writes, cross-app Media/Commerce dependencies, fixed coordinator coverage, exact EXECUTE/sequence ACLs, deferred-FK/unique waits, positive Runtime and negative direct-DML proof still require operation-specific closure. C8.2 remains blocked. No target DB, grants, roles, keys, feature flag or deployment changed. PR #21 remains OPEN / DRAFT / NOT MERGED; hold merge until exact-head CI and review evidence exist.


## 2026-12-07 — C8.1 operation-to-coordinator coverage matrix

Added [C8.1 Operation-to-Coordinator Coverage Matrix](reports/CATALOG_C8_1_OPERATION_COORDINATOR_COVERAGE_MATRIX_2026-12-07.md). The 73 ORM `select_for_update()` callsites are now grouped into 12 logical operation families: authorization/scope, category and identity revisions, attribute definitions/choices, publication, review, media, lifecycle, Measurement, typed AttributeValues, relationships, VariantPackage, and Category Transfer. The matrix distinguishes descriptive coverage IDs from actual PostgreSQL function names; it does not claim those coordinators exist.

The only currently evidenced fixed Runtime signed domain operation remains Product Create through `catalog_security.consume_signed_command(bytea,bytea)`. No fixed signed operation coverage was evidenced for the remaining service families. Trigger effects, Media cross-app locks, Commerce inbound deferred FKs, 171 Catalog/Measurement deferred FKs, 45 partial unique indexes, 49 sequences, and the PUBLIC EXECUTE surface remain part of the global gate.

**Next bounded action:** freeze typed operation contracts (inputs, Actor binding, scope, lock order, post-lock revalidation, mutation, Audit/Outbox atomicity, verifier owner and exact EXECUTE) before implementation. Capture generated SQL for default joined querysets and add only missing deferred-FK/unique schedules. Preserve passing schedules; do not start C8.2 until C8.1 formally closes.

PR #21 remains OPEN / DRAFT / NOT MERGED pending exact-head CI and review. This batch was read-only source analysis plus documentation; no tests ran and no application/security/database behavior changed. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.


## 2026-12-07 — C8.1 typed operation contracts: AUTH, Scope, Revision and Publication

Added [C8.1 Typed Operation Contract Freeze — AUTH, Scope, Revision and Publication](reports/CATALOG_C8_1_TYPED_OPERATION_CONTRACTS_AUTH_REVISION_PUBLICATION_2026-12-07.md). The read-only source review decomposes Scope create, Role grant, Role revoke, the internal authorization barrier, 12 distinct Revision mutations, and Publication Group create/publish into typed operation contracts. It records Actor/scope binding, observed lock sequences, post-lock checks, mutations, Audit calls, and unresolved concurrency/privilege/Outbox proof.

Key gaps surfaced: Role grant's selected-authority-then-target Assignment locking is not yet reconciled with revoke's combined ascending-PK lock; Scope missing-row creation and authority races need two-connection proof; several Revision services have different discovery/lock sequences (including BrandRevision and MeasurementUnit dependencies); revision creation does not uniformly show explicit Audit/Outbox calls; Publication pointer writes and trigger ownership remain unproven. The report proposes distinct semantic operations, not generic caller-selected lock APIs or immediate SQL routine names.

Live GitHub baseline at review: main `5a6ccd019de8115b7799a325c15b81fc1606a818`; PR #21 head `26f73a2ab4814ed6b9212c5cd9390256b252fbd7`, OPEN / DRAFT / NOT MERGED. The PR body was stale (it named an earlier head). Exact-head pull_request runs, status contexts and review records were absent at the inspected head. No generated SQL capture or test execution was performed. This stage changes documentation only; no application code, migrations, Installer SQL, roles, grants, ACLs, keys, feature flags, target DB or deployment changed. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.


### Audit / Outbox source confirmation — 2026-12-07

Follow-up inspection of `catalog/services/audit.py` confirms `record_catalog_event` is itself `transaction.atomic` and atomically creates/reuses both immutable `CatalogAuditEvent` and idempotent `CatalogOutboxEvent` rows. Scope creation, Role grant/revoke and Publication Group create/publish call this helper; their Audit/Outbox pairing is therefore explicit at the Django service layer. The remaining gap is not helper existence: the reviewed Revision creation operations do not uniformly call it, and every required event plus verifier-owned DB write path must be defined and proven. The typed-contract report was corrected accordingly. No tests ran and no application/security behavior changed.


## 2026-12-07 — C8.1 AUTH / Scope lock-graph reconciliation

Added [C8.1 AUTH / Scope Lock-Graph Reconciliation and SQL Capture](reports/CATALOG_C8_1_AUTH_SCOPE_LOCK_GRAPH_RECONCILIATION_2026-12-07.md). Re-read the actual Authorization services, governance models, and PostgreSQL concurrency tests. Corrected the previous report's overstatement: Grant's selected-authority-then-grantee-target sequence versus Revoke's sorted candidate-plus-target sequence does not itself prove a deadlock. Both lock the target Scope first; same-Scope operations serialize. Cross-scope Grant-versus-authority-Revoke still needs a dedicated two-connection authority-revalidation test.

Found existing source tests for Scope identity-before-authority, authority revoke vs waiting Scope lookup, concurrent Scope creation/idempotency, unique-index waits, batch permission lock order, and the historical Revoke lower-PK-target/higher-PK-authority deadlock schedule. These tests exist but most are not selected by the current F1 workflow's explicit Django test command. Added `CatalogAuthorizationGeneratedSqlTests` to capture actual SQL for the joined authority and permission querysets and assert that `FOR UPDATE OF` locks only Assignment, not joined Scope. Those new tests have not run and are not yet wired into that workflow command.

Latest pre-doc GitHub baseline: main `5a6ccd019de8115b7799a325c15b81fc1606a818`; PR #21 head `10411da5245e44d00cfc8017e13510bfe51a244e`. The test-only addition and documentation updates do not change runtime behavior. No tests were executed in this stage; no generated SQL was captured by a live database run. No migration, Installer SQL, manifest, role, grant, ACL, key, flag, target DB or deployment changed. `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked. Next: add Grant-vs-cross-scope-authority-Revoke and User active-state tests, wire all relevant lock tests into PostgreSQL CI, run exact-head tests, then continue verifier operation contracts.
## 2026-12-07 — C8.1 Authorization / Scope PostgreSQL CI coverage

Expanded the active F1 PostgreSQL Django test command to include `CatalogAuthorizationGeneratedSqlTests`, `CatalogBatchPermissionAssignmentLockOrderTests`, `CatalogScopeAssignmentLockOrderTests`, `CatalogAttributeScopeLockOrderTests`, and `RevokeCatalogRoleLockOrderTests`, in addition to the existing signed Product-create suites. This makes the existing Scope identity/authority, Assignment lock ordering, Attribute/Scope serialization, Revoke, and generated-SQL lock-target assertions part of the CI selection rather than merely present in source.

The exact workflow run [47826406190](https://github.com/a7367reza/Catalog/actions/runs/47826406190) was triggered by commit `aa895b0b4c8800d2e71a280606e8250cc8cdd46c`. At checkpoint authoring it was still provisioning PostgreSQL 18 / pgsodium; its outcome is **PENDING**, not PASS. See [the CI coverage checkpoint](reports/CATALOG_C8_1_AUTH_SCOPE_POSTGRES_CI_COVERAGE_2026-12-07.md). Do not close this item until the exact run and Django log are inspected.

Next: after this run is resolved, implement and execute the two-connection cross-Scope Grant-versus-authority-Revoke linearization test in both orders. Separately decide the intended linearization contract for Grant's pre-lock grantee `is_active` check; do not add User row locks or alter authorization semantics without reconciling User lifecycle writers and DQ-10-B. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked. No runtime code, migrations, Installer SQL, roles, grants, ACLs, keys, target DB, feature flag or deployment changed.
## 2026-12-07 — F1 PostgreSQL CI fixture correction

The first run of the expanded authorization/Scope test selection, [47826406190](https://github.com/a7367reza/Catalog/actions/runs/47826406190), finished with a failure in the new SQL-capture test class setup: undefined `CatalogScopeType` in the fixture. Both Installer jobs passed, and 44 selected Django tests passed before the suite reported the fixture setup error. Corrected the fixture to use the established `"GLOBAL"` value. Also fixed the F1 push path filter to trigger on changes to `catalog/test_governance.py` and `catalog/services/authorization.py`.

The failed Django job was rerun (attempt 2, job `146667949477`) and a fresh full workflow was queued on HEAD `96ae974643954feb6d53085c72604d16f336fc6d` as run [47830617995](https://github.com/a7367reza/Catalog/actions/runs/47830617995). Both were pending/running at checkpoint authoring; no success is claimed. See [failure diagnosis and corrective rerun report](reports/CATALOG_C8_1_POSTGRES_CI_FAILURE_DIAGNOSIS_2026-12-07.md). C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.


## 2026-12-07 — Cross-Scope Grant / authority-Revoke schedules implemented

The expanded PostgreSQL CI rerun exposed a second unresolved fixture symbol: after the earlier GLOBAL literal correction, the CATEGORY fixture still referenced the unimported CatalogScopeType enum. The rerun of [47826406190](https://github.com/a7367reza/Catalog/actions/runs/47826406190), attempt 2, therefore failed at CatalogAuthorizationGeneratedSqlTests setup; both Installer jobs passed and 44 selected Django tests passed. Corrected both fixture values to the established "GLOBAL"/"CATEGORY" literals.

Added two real-connection PostgreSQL concurrency tests to CatalogScopeAssignmentLockOrderTests:
- Revoke-first: grantor's Global Admin authority is locked/revoked by a second Global Admin; a Category-scope Grant blocks on the authority Assignment, then is denied after commit. Database state and paired Audit/Outbox effects are asserted.
- Grant-first: the Grant locks the authority Assignment first; a second Global Admin's revoke is observed waiting; Grant commits, then revoke commits. Database state and both Audit/Outbox pairs are asserted.

The tests use separate connections, Events, and pg_stat_activity wait observation. They are implemented but not yet verified by execution. Source commit: 63e4c123bb6dfbe8db6ed58d81aaa2cffef36f10. Exact-SHA full PostgreSQL workflow [47832042085](https://github.com/a7367reza/Catalog/actions/runs/47832042085) was PENDING at the latest poll. Older run 47830617995 targets a prior SHA and cannot validate current HEAD; intermediate run 47831884758 was cancelled after a newer commit.

Next: inspect all jobs/logs for run 47832042085, fix any concrete test failures, and only then decide the grantee is_active linearization contract after reviewing User lifecycle writers. No User row lock or runtime authorization behavior change is authorized by the current evidence. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked; PR #21 remains OPEN / DRAFT / NOT MERGED.


## 2026-12-07 — User active-state lifecycle audit and exact CI queue

The second rerun confirmed the remaining CATEGORY fixture NameError on the earlier SHA; this is now corrected alongside GLOBAL. Two cross-Scope Grant/authority-Revoke PostgreSQL schedules are implemented on source commit 63e4c123bb6dfbe8db6ed58d81aaa2cffef36f10. A workflow-comment commit 3775c29f9b233e8d871c54f8b9b8688e1e4491e6 triggered full workflow [47832412144](https://github.com/a7367reza/Catalog/actions/runs/47832412144), which was still PENDING with no jobs listed at latest poll. The previous exact-source run 47832042085 was cancelled after the newer workflow commit; older run 47830617995 reproduced the old fixture error and is not current acceptance evidence.

A bounded User lifecycle review found a plain User.is_active BooleanField, no custom account lifecycle service, default Django UserAdmin update behavior, and a make_superuser recovery command that reactivates accounts without an explicit User row lock. The Catalog bootstrap command locks User only for its separate initial-admin check. This does not establish a coordinated User lifecycle lock contract. Keep Grant's grantee is_active precheck as an unresolved semantics decision; do not add a User row lock or alter runtime behavior without a reviewed lock-order decision.

C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked. Next: monitor run 47832412144, inspect all exact-SHA job logs, and resolve concrete test failures before claiming acceptance.


## 2026-12-07 — Cross-Scope Grant/Revoke PostgreSQL CI passed

Full F1 workflow [47832412144](https://github.com/a7367reza/Catalog/actions/runs/47832412144) completed **SUCCESS** on tested SHA 3775c29f9b233e8d871c54f8b9b8688e1e4491e6, which contains source/test commit 63e4c123bb6dfbe8db6ed58d81aaa2cffef36f10. All three jobs passed:
- Selected Django/PostgreSQL authorization and signed Product Create suite: 48 tests, OK. Both new cross-Scope Grant/Revoke ordering tests passed, as did generated SQL lock-target assertions.
- Real Django-migrated schema Installer: 318 tests; job SUCCESS.
- Synthetic schema Installer: 368 tests; job SUCCESS.
- Real-schema Django adapter E2E: 2 tests, OK (runtime adapter and replay-after-revocation).

Later commits through branch HEAD 58ab9afc91db601384bf61e88f37ba502e3787ab before documentation updates contained documentation/PR metadata only; no application/test/workflow source changed after the tested SHA. Report details: [C8.1 PostgreSQL CI result](reports/CATALOG_C8_1_POSTGRES_CI_FAILURE_DIAGNOSIS_2026-12-07.md).

This validates the two cross-Scope Grant/Revoke schedules but does not close C8.1. The grantee User.is_active lifecycle contract and remaining C8.1 acceptance gates remain open. C8.1 OPEN / BLOCKING — NO-GO; C8.2 blocked. PR #21 remains OPEN / DRAFT / NOT MERGED, with no submitted reviews. No runtime/security/database/feature-flag/deployment change; CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0.


**CI skip accounting clarification:** Run 47832412144's selected Django/PostgreSQL job had no skipped tests (48 tests) and its real-schema adapter E2E had 2 tests OK. The real-schema Installer's one PostGIS-negative test is expectedly skipped because PostGIS is installed; the synthetic Installer's legacy real-schema fixture test is expectedly skipped because that fixture is exercised in the separate real-schema job. All three jobs remain SUCCESS; these are environment/fixture-scoped skips, not failures. See the detailed diagnosis report.


## 2026-12-07 — C8.1 Audit / Outbox typed coordinator contract

- Added [C8.1 Audit / Outbox Typed Coordinator Contract Reconciliation](reports/CATALOG_C8_1_AUDIT_OUTBOX_TYPED_COORDINATOR_CONTRACT_2026-12-07.md).
- Reconciled the existing `record_catalog_event` helper, closed event registry, Audit/Outbox persistence guards and test evidence against approved DQ-10-B.
- Established the domain-owned atomic append boundary (same event UUID, same outer transaction, immutable Audit + Outbox pair); this is not a generic Runtime event API.
- Identified explicit unresolved coverage: Revision-create event calls are non-uniform/missing; no dedicated Outbox dispatcher/worker implementation was found in the branch tree; delivery lease/retry/worker privileges are therefore not designed or authorized.
- Existing Django Audit/Outbox tests were inspected but not run. No SQL, migration, application code, role/grant/ACL, key, feature flag, target DB or deployment changed.
- Current status: C8.1 **OPEN / BLOCKING — NO-GO**; C8.2 blocked; DQ-10-B remains approved; `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`.
- Next authorized action: complete per-operation event coverage across Revision, Review, Media, Measurement, Attribute Value, Relationship and Variant Package mutations; separately seek an owner decision only if an Outbox delivery worker is to be introduced.

 
## 2026-12-07 — Domain mutation Audit / Outbox coverage matrix

- Added [C8.1 Domain Mutation Audit / Outbox Coverage Matrix](reports/CATALOG_C8_1_DOMAIN_MUTATION_AUDIT_OUTBOX_COVERAGE_2026-12-07.md).
- Mapped current service mutation callsites against the closed `EVENT_SPECS` registry for Revision, Review, Media, Attribute Value, Relationship, Variant Package, Publication, Lifecycle and Category Transfer.
- Confirmed current helper callsites for Review transitions, lifecycle submission/application, publication group/revision publication, and Media Usage add/remove.
- Confirmed Category Transfer has five registry entries but no corresponding submit/decide/apply service; Attribute Value, Relationship, Variant Package and most draft construction mutations have no Audit/Outbox callsite or event spec in reviewed service code.
- Media asset ingestion and rights review have no explicit Audit/Outbox callsite. Signed Product Create adapter calls only the fixed SQL consume API; its SQL ledger/audit-equivalent behavior was not classified in this pass.
- No approved policy was found in the decision register defining whether all draft construction/value mutations must be audited. These are policy questions, not permission to generate events mechanically.
- No tests/workflows run; no code, registry, SQL, migration, grants, roles, keys, flags, database or deployment changed.
- C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10-B remains approved; signed Product Create flag remains OFF.
- Next: locate/obtain explicit audit-boundary policy; inspect Product Create SQL audit-equivalent ledger; then finalize event contracts only for operations confirmed in scope.


## 2026-12-07 — Signed Product Create SQL Audit / Outcome Reconciliation

- Added [C8.1 Signed Product Create SQL Audit / Outcome Reconciliation](reports/CATALOG_C8_1_SIGNED_PRODUCT_CREATE_SQL_AUDIT_OUTCOME_RECONCILIATION_2026-12-07.md).
- Reconciled Installer v6 SQL, manifest, Django adapter and tests: successful Product Create writes append-only `command_ledger`, `nonce_ledger` and `command_outcomes` rows in the same caller transaction; a deferred completeness trigger prevents partial command commits.
- Confirmed Runtime has only the exact `consume_signed_command` entry point and no direct ledger table/API privileges. The verifier and command-ledger roles remain separate; Product initial Category history uses its separately constrained writer trigger.
- Classified these records as a security-command audit trail for successful execution, not a Catalog domain Audit/Outbox event. The fixed Product-create payload is only a correlation UUID; no Product-created event exists in the reviewed registry. Failed/aborted attempts do not leave committed ledger rows.
- Verified Actions run [47832412144](https://github.com/a7367reza/Catalog/actions/runs/47832412144): all three PostgreSQL 18 jobs passed on tested SHA `3775c29f9b233e8d871c54f8b9b8688e1e4491e6`. Compare to current HEAD `38b0aa816ff82ef8f9b59891d2ed4f87e6b1d979` is 32 ahead / 0 behind and contains documentation-only paths.
- No tests were run in this documentation pass; no code, SQL, migration, manifest, role/grant/ACL, key, flag, database or deployment changed. `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`.
- Signed Product Create audit/outcome classification is DONE. Draft/value audit-boundary policy remains OPEN for owner decision. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.
- Next: retain the distinction between security command ledger and domain Outbox; resume the global C8.1 Runtime capability, routine/sequence ACL, trigger-write and cross-transaction wait-graph acceptance work.


## 2026-12-07 — Runtime effective-privilege verifier gap

- Added [C8.1 Runtime Effective-Privilege Closure — Manifest and Verifier Gap](reports/CATALOG_C8_1_RUNTIME_EFFECTIVE_PRIVILEGE_VERIFIER_GAP_2026-12-07.md).
- Reconciled Installer v6 `role_state`, `domain_tables`, `schema.table_acls`, and `900_verify.sql`: explicit Runtime ACLs and PinMarket-role memberships are checked, but effective negative checks are finite/object-specific; the domain-table manifest contains 8 relations rather than the full post-0050 set of 49, there is no sequence denied-kind using `has_sequence_privilege`, and public Catalog/Measurement routine EXECUTE is not globally allowlisted/denied.
- The disposable post-0050 capture reports Runtime 0/49 table privileges and 0/49 sequence privileges, but 93/93 Catalog/Measurement routines EXECUTE through default PUBLIC behavior. This is a verifier coverage gap, not proof of broad table DML in that snapshot.
- Identified three nested trigger helper routines whose EXECUTE dependency must be preserved or moved deliberately; two orphan legacy trigger functions need reverse-migration review. Do not blanket-revoke PUBLIC EXECUTE.
- Proposed a manifest-driven effective-privilege allow/deny inventory and drift tests for all 49 tables, 49 sequences and 93 routines. No SQL, manifest, tests, ACL, role, grant, key, flag, DB or deployment changed; no tests run in this source-only pass.
- C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`.
- Next: implement the read-only, fail-closed effective-privilege verifier and disposable PUBLIC/default-ACL drift tests, after exact nested-trigger helper classification.
