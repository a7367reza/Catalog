# C8.1 Runtime / Lock-Path Source Reconciliation — 2026-12-07

## Status and evidence boundary

**Disposition: SOURCE RECONCILIATION PARTIAL; C8.1 remains OPEN / BLOCKING — NO-GO. C8.2 remains blocked.**

This is a read-only source/document review against official repository `a7367reza/Catalog`, branch `main`, at reviewed HEAD `0b614ec5d799591e97abfefd9e4bf0d7f364f89b`. The GitHub API confirmed that `main` pointed to this commit before this documentation batch.

The review inspected the current committed versions of the Runtime write matrix, lock-order plan, next-acceptance note, C8.1 reports, relevant Django services, Catalog migrations 0038/0039/0041/0050, Measurement migration 0002, and the focused Category Transfer / Audit-Outbox tests.

**No local Working Tree was inspected.** This was not a local checkout or execution environment. No tests, migrations, SQL, database connections, Actions workflows, role/grant changes, key operations, or application-code edits were performed. All findings below are static source findings unless explicitly identified as historical disposable-CI evidence.

## 1. Current-repository source findings

### 1.1 ORM row-lock dependency is present in ordinary service paths

The current source contains `select_for_update()` calls in at least these service modules:

- `catalog/services/authorization.py`: Category, Product-family identity, VariantPackage, Scope, and RoleAssignment lock paths.
- `catalog/services/category_transfer.py`: sorted source/target Category endpoint locks.
- `catalog/services/gtin.py`: VariantPackageRevision, GTINCurrentAssignment, and GTINChangeRequest locks.
- `catalog/services/revisions.py`: Category, Product-family identities, MeasurementUnit, AttributeDefinition, AttributeChoice, and revision locks.
- `catalog/services/publication.py`: revisions, owners, review requests, Category hierarchy, publication groups, members, and related requests.
- `catalog/services/review.py`: revision and CatalogReviewRequest locks.
- `measurement/services.py`: MeasurementUnit and MeasurementUnitRevision locks.

This independently confirms that the row-lock privilege issue is not theoretical or isolated to one governance endpoint. The matrix's source inventory in §10 remains directionally consistent with the checked service modules.

PostgreSQL's documented privilege requirement means a Runtime principal that has SELECT but no UPDATE privilege on the locked relation cannot execute these current `SELECT ... FOR UPDATE` paths. The existing disposable proof recorded SQLSTATE 42501 for a deliberately SELECT-only candidate. That is negative evidence against the read-only candidate, not a positive Runtime grant design.

### 1.2 Trigger-invoked dependent writes are present in current migrations

The following write dependencies were confirmed directly in current migration source:

| Trigger path | Source | Dependent write | Runtime design implication |
|---|---|---|---|
| Product INSERT → initial Category assignment history | Catalog 0038 | INSERT into `catalog_productcategoryassignment` | An invoker-security Product INSERT path also needs history INSERT capability; direct history INSERT is separately guarded. |
| TransferDecision INSERT → transfer aggregate | Catalog 0039, function redefined in 0041 | UPDATE `catalog_productcategorytransfer` | Decision insertion and aggregate status transition must share an approved atomic authority boundary. |
| MeasurementUnitRevision INSERT → revision counter | Measurement 0002 | UPDATE `measurement_measurementunit.last_revision_number` | Revision creation depends on a write to the owning unit row. |
| MeasurementUnitRevision status UPDATE → published pointer | Measurement 0002 | UPDATE `measurement_measurementunit.current_published_revision_id` | Publication depends on a write to the owning unit row. |

These trigger functions are declared without `SECURITY DEFINER`; PostgreSQL therefore executes them with invoker privileges unless a later migration changes their security mode. The inspected current definitions do not show such a SECURITY DEFINER conversion.

The Runtime matrix already identifies these dependencies. This review independently reconfirms the source paths and emphasizes that table-level direct-DML policy cannot be derived from ORM statements alone.

### 1.3 Category Transfer is still not an application workflow

The current `catalog/services/category_transfer.py` contains only:
- `lock_category_transfer_endpoints()`, which locks the two Category identities in ascending PK order;
- `validate_published_leaf_category()`, which validates the current published leaf target.

The module explicitly describes itself as read-only validation primitives. The focused test module contains database guard and lock-order tests, but the current service file does not implement the SUBMIT / DECIDE / REJECT / STALE / APPLY lifecycle. This supports the existing C8.2 stop line; no Category Transfer adapter or fallback was introduced.

## 2. Reconciled evidence and limits

The repository's post-0050 report preserves a disposable PostgreSQL inventory of:

- 49 Catalog + Measurement tables;
- 171 validated DEFERRABLE INITIALLY DEFERRED FKs;
- 11 non-trivial referential SCCs;
- two inbound deferred Commerce-to-Catalog FK edges;
- 45 partial unique indexes;
- 49 Catalog + Measurement sequences;
- 123 enabled non-internal triggers;
- 88 attached trigger functions;
- 93 routines with effective EXECUTE in the synthetic Runtime capture, of which 88 are trigger functions and five are other helpers.

These figures are artifact-derived evidence from a legacy-repository Actions run and its migration snapshot, not a fresh query against a database in the current repository or a live target environment. The SCCs are referential dependency cycles, not proof of deadlocks. Deferred commit-time key-share behavior still requires transaction-path analysis.

The whole-public-schema totals (216 FKs, 191 unique/primary/exclusion indexes, 126 triggers, 79 sequences, and 872 PUBLIC EXECUTE ACL entries) are a different scope and must not be mixed with Catalog + Measurement counts.

The 93 effective EXECUTE observations came through PUBLIC ACLs in the synthetic inventory. They do not establish a Runtime-specific grant, a final fixed-verifier allowlist, or an actual target database's effective privileges. The five non-trigger helper routines still require exact classification. No routine ACL was changed.

The older Runtime matrix §6 also retains an earlier 78-table / 74-sequence inventory reference. That statement is stale relative to the later post-0050 filtered inventory and must be treated as historical, not as the current count. It was not edited in this source-review batch because the matrix is a specialist contract and its historical context requires a separately scoped reconciliation.

## 3. Architecture questions that remain open

This review does not choose among the alternatives already recorded in the Runtime matrix. The following remain unresolved:

1. How will ordinary application workflows acquire the row locks required by current Django services without granting broad UPDATE capabilities?
2. Will the approved design use narrowly scoped column UPDATE privileges with fail-closed guards, a fixed SECURITY DEFINER lock/coordinator API, a redesigned advisory-lock protocol, or another owner-approved mechanism?
3. How will each of the four trigger-dependent write paths above execute atomically while preserving the intended direct-DML denial boundary?
4. Which of the 93 effective-EXECUTE routines are trigger-only, which five helpers are callable entry points, and what exact PUBLIC/default ACL policy is intended?
5. What is the final trust boundary between the ordinary Runtime, signer, verifier, and any separate Governance executor? The historical privilege-proof review records conflicting Runtime-callable signed API versus separate Governance-executor proposals. No decision is inferred here.
6. How will each of the 49 sequences be assigned an explicit owner, consumer, nextval/identity behavior, and exact privilege disposition?
7. Which concrete transaction paths exercise each of the 11 FK SCCs and both inbound Commerce edges, and what happens at COMMIT / ROLLBACK after application and trigger locks have already been acquired?

DQ-10 remains unresolved. This report does not interpret its scope, select an option, or approve a security architecture.

## 4. Bounded next analysis

The next read-only pass should produce two linked artifacts before any implementation is proposed:

### A. Lock / wait transaction-path matrix

For each FK SCC and inbound Commerce edge, record:
- source and target tables / FK names;
- concrete ORM, service, trigger, and direct-SQL writers on both sides;
- exact lock acquisition prefix and trigger-acquired locks;
- whether the FK is deferred and when its key-share / constraint-trigger work can occur;
- commit and rollback behavior;
- existing independent-connection test coverage, if any;
- whether a new schedule is genuinely required.

Do not treat SCC membership alone as a deadlock. Do not repeat the already-passing service-level schedules. Add a new schedule only for a concrete uncovered wait edge.

### B. Per-object Runtime capability matrix

For every table, column, sequence, and callable routine in the Catalog + Measurement boundary, record:
- owner and schema;
- direct SELECT / INSERT / UPDATE / DELETE / TRUNCATE / REFERENCES / TRIGGER disposition;
- trigger-invoked dependent writes;
- row-lock acquisition requirement;
- sequence USAGE / SELECT / UPDATE requirement;
- function EXECUTE exposure including PUBLIC and default ACLs;
- intended caller (Runtime, verifier, signer, Governance, migrator, owner);
- positive ordinary-workflow test and negative direct-DML test required.

The matrix must be reconciled against current Django services and migration source, not copied from the synthetic proof's broad or read-only candidate grants.

## 5. Explicit non-authorization

This source review authorizes no:
- production or disposable migration change;
- SQL function or trigger replacement;
- SECURITY DEFINER conversion;
- database role, membership, grant, revoke, default-ACL, or ownership change;
- signing-key or verifier operation;
- Runtime adapter, Category Transfer service, or ORM fallback;
- test/workflow execution or claim of test success;
- C8.1 acceptance or C8.2 start.

## 6. Reproducibility — reviewed current-source blob SHAs

The following current-main source blobs were inspected:

| Path | Blob SHA |
|---|---|
| `catalog/services/authorization.py` | `8e2c846326c111f5bdc875672f96c21aa315a5b7` |
| `catalog/services/category_transfer.py` | `b2d1fa2b9ca0bae0cf11668124def91fed50f777` |
| `catalog/services/gtin.py` | `5fb6e206156e6fea2ccb901145fa296bf261fe03` |
| `catalog/services/revisions.py` | `3be26d016ddd7a0861244d3d141bde2754f88bfb` |
| `catalog/services/publication.py` | `5f8bdeb8249df780ba90f027cbcb68b7b89b153b` |
| `catalog/services/review.py` | `196d1986fa82691b2561b8b6a701c184bdf94c9a` |
| `measurement/services.py` | `bbde262c39dd5a2a8f0c820596e71d6e876d676f` |
| `catalog/migrations/0038_product_category_assignment_history.py` | `f636e95d9d4c89540360990cafe0d5c35c05e2ab` |
| `catalog/migrations/0039_product_category_transfer_aggregate.py` | `aa241b7f286f33d1aa2cddc4beff5f190a7212f6` |
| `catalog/migrations/0041_serialize_category_transfer_approval_authority.py` | `bd96e97e6b13057fbf187565fd4c78c885b1e95a` |
| `catalog/migrations/0050_product_category_assignment_lock_order.py` | `bf371090de503d15ef301797f42841facbd29365` |
| `measurement/migrations/0002_measurement_unit_revisions.py` | `58e86b5620cae6106836c54e876705dfebba1fec` |
| `docs/design/CATALOG_MEASUREMENT_RUNTIME_WRITE_MATRIX_v1.md` | `2ca3900da555a06606921646eea57440abc298ea` |
| `docs/reports/CATALOG_C8_1_POST_0050_LOCK_GRAPH_INVENTORY_2026-12-06.md` | `857b3a6530a873918b10218ad4388fbeedbabc2e` |
| `docs/reports/CATALOG_C8_1_POST_0050_EVIDENCE_2026-12-06.md` | `d494d5f67159712cb25e6670f01b74af97dc32db` |

**Review base:** `0b614ec5d799591e97abfefd9e4bf0d7f364f89b`. These SHAs make the source inspection reproducible against that committed snapshot. They are not test artifacts.

## 7. Checkpoint result

- Work completed: current-source read-only reconciliation of ORM row locks, trigger-dependent writes, Category Transfer service boundary, and evidence provenance.
- Files changed in this review: documentation only (this report plus canonical navigation/status updates in the accompanying documentation commit).
- Tests / workflows: not run.
- Runtime/database operations: none.
- Current gate: C8.1 OPEN / BLOCKING — NO-GO.
- Next action: complete the bounded lock/wait transaction-path matrix and per-object capability matrix; then present architecture alternatives for owner decision.