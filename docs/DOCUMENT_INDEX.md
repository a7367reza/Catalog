# PinMarket Product Catalog — Document Index

**Repository:** `a7367reza/Catalog`  
**Official branch:** `main`  
**Purpose:** First navigation point for every new ChatGPT conversation and every contributor.

## Repository provenance

The official repository is `a7367reza/Catalog` on `main`, initialized from snapshot baseline `6b3a3679f6cb15c7c270d6f660a44c1c2bbb66f0`. The legacy repository `reza-7367/pinmarket-product` and branch `feature/f1-provisioning-installer` are historical provenance only. The legacy Git history was not carried into this repository. Legacy commit SHAs, branch comparisons, and Actions run links must not be treated as current-repository state or test evidence.

**Historical evidence from the legacy repository. Not independently verified against the current `a7367reza/Catalog` main snapshot.**

Read all eight core documents at the top level of this directory at the start of a new project conversation. Then follow the specialist links relevant to the task.

## Core documents — read at the start of every chat

| Order | Document | Authority and purpose |
|---:|---|---|
| 1 | [Document Index](DOCUMENT_INDEX.md) | This navigation map; use it to find specialist documents |
| 2 | [Project README](PROJECT_README.md) | Product purpose, boundaries, and high-level orientation |
| 3 | [Product Roadmap](PRODUCT_ROADMAP.md) | Canonical stage sequence, completed work, blockers, and next authorized action |
| 4 | [Project Architecture](PROJECT_ARCHITECTURE.md) | High-level domain architecture and links to detailed contracts |
| 5 | [Product Decisions](PRODUCT_DECISIONS.md) | Index of approved decisions; detailed decision records remain authoritative |
| 6 | [Open Decisions](OPEN_DECISIONS.md) | Unresolved decisions, acceptance gates, dependencies, and stop lines |
| 7 | [Project State](PROJECT_STATE.md) | Latest verified branch/commit, current stage, blockers, and next action |
| 8 | [Development Guidelines](DEVELOPMENT_GUIDELINES.md) | Engineering, testing, documentation, and change rules |

**Collaboration contract:** Read [`CHATGPT_WORKING_AGREEMENT.md`](../CHATGPT_WORKING_AGREEMENT.md) in the repository root before these documents.

## Specialist document areas

| Folder | Contents | When to read |
|---|---|---|
| [design/](design/) | Architecture, domain boundaries, schemas, security, governance, and technical contracts | Before any design or implementation touching the relevant contract |
| [decisions/](decisions/) | Approved decision register and detailed owner-approved decisions | Before proposing or changing product/architecture behavior |
| [status/](status/) | Implementation status, evidence checkpoints, and project handoffs | Before continuing an implementation stage |
| [reports/](reports/) | Audits, test evidence, migration assessments, and reconciliation reports | When the current state or a gate depends on prior evidence |
| [runbooks/](runbooks/) | Installation, preflight, recovery, verification, and operational procedures | Before the corresponding operational activity |
| [archive/](archive/) | Superseded or historical documents retained for provenance | For historical context only; never treat as current execution authority unless explicitly reinstated |

## Authority and precedence

When sources conflict, do not choose a document merely because it has a newer date. Reconcile authority and evidence in this order:

1. Explicit owner-approved decisions and their detailed records in `decisions/`.
2. The latest approved, narrowly scoped technical contract or amendment in `design/`.
3. The current high-level architecture in [PROJECT_ARCHITECTURE.md](PROJECT_ARCHITECTURE.md) and its linked detailed baseline.
4. The latest implementation and test/migration evidence in `status/` and `reports/`.
5. The roadmap and state snapshot for sequencing and current navigation.
6. Historical or archived material as provenance only.

The roadmap controls sequencing, not product authority. The state file is a snapshot, not a replacement for source evidence. The decision index is not a replacement for detailed decision records.

## Current canonical project records

- [Master roadmap](PRODUCT_ROADMAP.md)
- [Current project state](PROJECT_STATE.md)
- [Approved decision register](decisions/CATALOG_COMMERCE_DECISION_REGISTER.md)
- [Implementation status ledger](status/CATALOG_IMPLEMENTATION_STATUS.md)
- [Current project handoff](status/CATALOG_PROJECT_HANDOFF.md)
- [C8.1 final gate disposition](reports/CATALOG_C8_1_FINAL_GATE_DISPOSITION_2026-12-05.md)
- [Post-0050 evidence reconciliation](reports/CATALOG_C8_1_POST_0050_EVIDENCE_2026-12-06.md)
- [Post-0050 lock-graph inventory](reports/CATALOG_C8_1_POST_0050_LOCK_GRAPH_INVENTORY_2026-12-06.md)
- [C8.1 Runtime / lock-path source reconciliation — 2026-12-07](reports/CATALOG_C8_1_RUNTIME_LOCK_PRIVILEGE_SOURCE_RECONCILIATION_2026-12-07.md)
- [C8.1 FK / transaction-path matrix — 2026-12-07](reports/CATALOG_C8_1_FK_TRANSACTION_PATH_MATRIX_2026-12-07.md)
- [Lock-order reconciliation plan](design/CATALOG_LOCK_ORDER_RECONCILIATION_PLAN_V1.md)
- [Lock-order schedule coverage](reports/CATALOG_LOCK_ORDER_SCHEDULE_COVERAGE_2026-12-05.md)
- [Product–Logistics main-branch reconciliation (historical source findings and branch disposition)](reports/PRODUCT_LOGISTICS_MAIN_BRANCH_RECONCILIATION_2026-11-30.md)

## Maintenance rules

- Add every new document to this index in the same documentation batch that creates it.
- Update the purpose/status/authority here when a document is superseded, moved, or archived.
- Keep the top-level `docs/` core set small; specialist details belong in the existing subfolders.
- Do not delete historical evidence to make the index look cleaner. Mark it historical or superseded and preserve its provenance.
- If a link cannot be verified, mark it unresolved rather than inventing a destination.


- [C8.1 Commerce writer and sequence source audit — 2026-12-07](reports/CATALOG_C8_1_COMMERCE_WRITER_SEQUENCE_SOURCE_AUDIT_2026-12-07.md)


- [C8.1 post-0050 inventory run checkpoint — 2026-12-07](reports/CATALOG_C8_1_POST_0050_INVENTORY_RUN_CHECKPOINT_2026-12-07.md)

- [C8.1 post-0050 inventory run failure analysis — 2026-12-07](reports/CATALOG_C8_1_POST_0050_INVENTORY_RUN_FAILURE_2026-12-07.md)
- [C8.1 inventory query repair checkpoint — 2026-12-07](reports/CATALOG_C8_1_INVENTORY_QUERY_REPAIR_CHECKPOINT_2026-12-07.md)
- [C8.1 exact post-0050 object inventory — 2026-12-07](reports/CATALOG_C8_1_POST_0050_EXACT_OBJECT_INVENTORY_2026-12-07.md)
- [C8.1 exact Catalog/Measurement FK source map — 2026-12-07](reports/data/CATALOG_C8_1_FK_SOURCE_MAP_2026-12-07.csv.gz) — 171 exact source FK rows extracted from current-repository disposable inventory artifact 16009387090.

- [C8.1 45 partial unique index → writer/test evidence map — 2026-12-07](reports/data/CATALOG_C8_1_PARTIAL_UNIQUE_INDEX_WRITER_TEST_MAP_2026-12-07.csv) — per-predicate coverage classification; five direct concurrent wait/reject tests found.

- [C8.1 Product Category Assignment / Transfer writer trace — 2026-12-07](reports/CATALOG_C8_1_PRODUCT_CATEGORY_ASSIGNMENT_TRANSFER_WRITER_TRACE_2026-12-07.md) — Product AFTER INSERT dependent history write, transfer trigger/decision path, and application writer gap.

- [C8.1 Signed Product Create verifier / trigger trace — 2026-12-07](reports/CATALOG_C8_1_SIGNED_PRODUCT_CREATE_VERIFIER_TRIGGER_TRACE_2026-12-07.md) — signed adapter, verifier lock/write sequence, Installer-managed history-writer role and real-schema acceptance references.
- [C8.1 Runtime capability reconciliation checkpoint — 2026-12-07](reports/CATALOG_C8_1_RUNTIME_CAPABILITY_RECONCILIATION_CHECKPOINT_2026-12-07.md) — reconciles the current F1 integrated PASS with remaining Runtime row-lock, routine, sequence, trigger and deferred-FK evidence gaps.

- [C8.1 Signed Product Create acceptance dispatch blocker — 2026-12-07](reports/CATALOG_C8_1_SIGNED_PRODUCT_CREATE_ACCEPTANCE_DISPATCH_BLOCKER_2026-12-07.md) — manual Actions workflow could not be dispatched through the available session tools; records the required owner action and evidence boundary.

- [C8.1 F1 signed Product Create acceptance failure analysis — 2026-12-07](reports/CATALOG_C8_1_F1_ACCEPTANCE_FAILURE_ANALYSIS_2026-12-07.md) — run 47775733191 job failures, stale Installer manifest hash, Django Commerce index-name checks, and safe remediation gates.

- [F1 Installer v6 versioning and migration-0050 compatibility design review — 2026-12-07](reports/CATALOG_F1_INSTALLER_V6_VERSIONING_DESIGN_REVIEW_2026-12-07.md) — immutable v5 predecessor requirements, exact compatibility preflight needed for migration 0050, and separate Commerce index migration gates.
- [F1 Installer v6 Pre-upgrade Compatibility Contract](design/F1_INSTALLER_V6_PREUPGRADE_COMPATIBILITY_CONTRACT.md) — exact immutable-v5 predecessor checks, migration-0050 one-function compatibility overlay, transaction boundary, supported upgrade paths, and acceptance test matrix.

- [F1 Installer v6 implementation and CI repair checkpoint — 2026-12-07](reports/CATALOG_F1_INSTALLER_V6_IMPLEMENTATION_CHECKPOINT_2026-12-07.md) — implementation scope, CI repair history, passing synthetic/real-schema suites, and the remaining Commerce/Django integration blocker.


- [F1 remediation implementation checkpoint — 2026-12-07](reports/CATALOG_F1_REMEDIATION_IMPLEMENTATION_CHECKPOINT_2026-12-07.md) — Commerce reversible index migration, scoped PostgreSQL acceptance evidence, and implementation boundaries.

- [C8.1 Runtime Sequence and Routine Reconciliation — 2026-12-07](reports/CATALOG_C8_1_RUNTIME_SEQUENCE_ROUTINE_RECONCILIATION_2026-12-07.md) — exact 49-sequence consumer map, five non-trigger routine classifications, current Installer role boundary and unresolved F-01/DQ-10 trust decision.
- [C8.1 49-sequence consumer map — 2026-12-07](reports/data/CATALOG_C8_1_SEQUENCE_CONSUMER_RECONCILIATION_2026-12-07.csv) — source-observed consumer entrypoints and privilege evidence for every captured identity sequence.

- [C8.1 ORM Row-Lock Callsite Inventory — 2026-12-07](reports/CATALOG_C8_1_ORM_ROW_LOCK_CALLSITE_INVENTORY_2026-12-07.md) — 73 explicit Django row-lock callsites across 12 service modules; records dynamic model families, joined-row and trigger-SQL gaps.
- [C8.1 ORM SELECT FOR UPDATE callsite map — 2026-12-07](reports/data/CATALOG_C8_1_ORM_SELECT_FOR_UPDATE_CALLSITE_MAP_2026-12-07.csv) — machine-readable source path, line, function, queryset expression, model family and lock mode for all 73 callsites.

- [C8.1 Lock-Target Expansion Checkpoint — 2026-12-07](reports/CATALOG_C8_1_LOCK_TARGET_EXPANSION_CHECKPOINT_2026-12-07.md) — concrete ORM dynamic families, cross-app media locks, Catalog/Measurement trigger locks and Installer verifier lock routines; remaining caller-specific and SQL-capture gaps.

- [C8.1 Dynamic Registry and Commerce FK Expansion — 2026-12-07](reports/CATALOG_C8_1_DYNAMIC_REGISTRY_COMMERCE_FK_EXPANSION_2026-12-07.md) — exact Publication/Relationship/Authorization dynamic registries and Commerce-to-Catalog FK wait dependencies; PR #21 merge gate.


- [C8.1 DQ-10-B Authority Reconciliation — 2026-12-07](reports/CATALOG_C8_1_DQ10_B_AUTHORITY_RECONCILIATION_2026-12-07.md) — confirms the canonical approved Runtime lock/write architecture decision and corrects stale DQ-10/F-01 status references; implementation and C8.1 acceptance remain open.


- [C8.1 Operation-to-Coordinator Coverage Matrix — 2026-12-07](reports/CATALOG_C8_1_OPERATION_COORDINATOR_COVERAGE_MATRIX_2026-12-07.md) — maps 73 ORM lock callsites into 12 operation families and distinguishes the single evidenced Product Create verifier operation from remaining uncovered service families.


## C8.1 operation-contract evidence — 2026-12-07

- [Typed AUTH, Scope, Revision and Publication Operation Contracts](reports/CATALOG_C8_1_TYPED_OPERATION_CONTRACTS_AUTH_REVISION_PUBLICATION_2026-12-07.md) — operation-level typed input, Actor/scope binding, current lock sequence, mutation, Audit and missing acceptance evidence.


## C8.1 AUTH / Scope lock evidence — 2026-12-07

- [AUTH / Scope Lock-Graph Reconciliation and SQL Capture](reports/CATALOG_C8_1_AUTH_SCOPE_LOCK_GRAPH_RECONCILIATION_2026-12-07.md) — corrected Grant/Revoke deadlock analysis, existing PostgreSQL concurrency-test inventory, new generated-SQL capture tests, and remaining cross-scope authority/active-user acceptance.
- [C8.1 Authorization / Scope PostgreSQL CI coverage checkpoint](reports/CATALOG_C8_1_AUTH_SCOPE_POSTGRES_CI_COVERAGE_2026-12-07.md) — test-selection expansion and final successful PostgreSQL execution evidence for generated-SQL, Scope, Batch Permission, Attribute Scope, Revoke and both cross-Scope Grant/Revoke schedules.


- The C8.1 PostgreSQL CI failure diagnosis report also records the User.is_active lifecycle writer audit and the unresolved Grant pre-lock active-state contract; do not infer a User row-lock protocol from the Catalog bootstrap command.

- [C8.1 PostgreSQL CI failure diagnosis and cross-Scope authorization concurrency tests — 2026-12-07](reports/CATALOG_C8_1_POSTGRES_CI_FAILURE_DIAGNOSIS_2026-12-07.md) — includes the final successful PostgreSQL CI run, passing two-order Grant/Revoke tests, Installer suite counts, and remaining C8.1 boundaries.


- [C8.1 Audit / Outbox Typed Coordinator Contract Reconciliation — 2026-12-07](reports/CATALOG_C8_1_AUDIT_OUTBOX_TYPED_COORDINATOR_CONTRACT_2026-12-07.md) — maps atomic Audit/Outbox append, event registry and persistence guards to DQ-10-B; records Revision event coverage gaps and the absent/undefined delivery worker boundary.

 
- [C8.1 Domain Mutation Audit / Outbox Coverage Matrix — 2026-12-07](reports/CATALOG_C8_1_DOMAIN_MUTATION_AUDIT_OUTBOX_COVERAGE_2026-12-07.md) — operation-by-operation callsite/registry coverage, policy gaps and unimplemented Category Transfer / delivery boundaries.


- [C8.1 Signed Product Create SQL Audit / Outcome Reconciliation — 2026-12-07](reports/CATALOG_C8_1_SIGNED_PRODUCT_CREATE_SQL_AUDIT_OUTCOME_RECONCILIATION_2026-12-07.md) — classifies the append-only command/nonce/outcome ledger as successful security-command audit evidence, distinguishes it from Catalog domain Audit/Outbox, and records the exact PostgreSQL 18 CI evidence and remaining policy boundary.


- [C8.1 Runtime Effective-Privilege Closure — Manifest and Verifier Gap — 2026-12-07](reports/CATALOG_C8_1_RUNTIME_EFFECTIVE_PRIVILEGE_VERIFIER_GAP_2026-12-07.md) — distinguishes explicit Runtime ACL census from effective PUBLIC/membership privileges; records the 49-table, 49-sequence, 93-routine verifier coverage gap and safe implementation sequence.

- [C8.1 Runtime Effective-Privilege Verifier — implementation and evidence (§11 of the gap report), 2026-12-08](reports/CATALOG_C8_1_RUNTIME_EFFECTIVE_PRIVILEGE_VERIFIER_GAP_2026-12-07.md) — fail-closed security gate (`OPEN / BLOCKING — NO-GO`, exit 4), separate DML/EXECUTE policies, PostgreSQL 18.6 proofs, corrections and local test evidence; not pushed, no CI run.
- [C8.1 93-routine final-state reconciliation, 2026-12-08](reports/CATALOG_C8_1_ROUTINE_RECONCILIATION_2026-12-08.md) — every routine's identity, class, owner, final ACL, Runtime EXECUTE and finding status; asserted against the live database by a test.
- [C8.1 nested-helper EXECUTE architecture under DQ-10-B (design + proof), 2026-12-08](design/CATALOG_C8_1_HELPER_EXECUTE_ARCHITECTURE_v1.md) — target ACL, why it cannot be applied before the coordinators exist, real-schema proof.
- `ops/catalog_security_installer/runtime_inventory.json` — deterministic inventory of 49 tables, 49 identity sequences and 93 routines (re-derived from a real migrated schema by the tests).
- `ops/catalog_security_installer/tests/test_runtime_effective.py` — static, PostgreSQL-semantics, CLI-gate, adversarial drift, closed-path, helper-architecture and reconciliation tests.
