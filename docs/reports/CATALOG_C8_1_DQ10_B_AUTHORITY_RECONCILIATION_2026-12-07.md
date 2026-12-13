# C8.1 DQ-10-B Authority Reconciliation — 2026-12-07

## Disposition

**A canonical owner-approved Runtime lock/write architecture decision exists.** The current consolidated decision register records **DQ-10-B — APPROVED (2026-11-22)**. It selects typed SECURITY DEFINER lock coordinators and signed write operations for protected Catalog/Measurement paths, including Product creation. Runtime receives exact EXECUTE grants for fixed routines; broad table UPDATE grants must not be added merely to support ORM `select_for_update()`. Trigger-maintained history/counter writes must use narrowly scoped verifier-owned paths, not caller-settable GUC markers.

This corrects earlier C8.1 notes that said DQ-10 was unresolved or that no canonical DQ-10 record existed. The approved decision is recorded in `docs/decisions/CATALOG_COMMERCE_DECISION_REGISTER.md`; it is not necessary to locate a separate file named DQ-10. The register explicitly states that DQ-10-B supersedes the earlier candidate direction in `POSTGRES_PRIVILEGED_WRITE_BOUNDARY_DECISION_v2.md` where they conflict.

**C8.1 remains OPEN / BLOCKING — NO-GO. C8.2 remains blocked.** Approval of the architecture does not prove that every required coordinator, signed mutation, trigger path, privilege boundary, or Django workflow is implemented and accepted. It does not authorize target DB provisioning, role/grant rollout, key operations, feature-flag enablement, or deployment.

## 1. Normative DQ-10-B requirements

The consolidated decision register specifies:

1. Coordinators are operation/table-specific and accept typed identity arguments only.
2. Each uses a fixed safe `search_path` and is owned by a non-login verifier principal.
3. A coordinator acquires its required row lock inside the caller's existing transaction; it must not commit independently. Locks remain held until the outer transaction completes.
4. The signed mutation re-reads and validates security-relevant state after acquiring locks.
5. No generic caller-selected table, SQL, column, lock mode, or arbitrary predicate is permitted.
6. Runtime receives exact EXECUTE grants for fixed routines.
7. Broad table UPDATE grants are not to be added merely to make ORM `select_for_update()` work.
8. Trigger-maintained history/counter writes must use narrowly scoped verifier-owned paths, not caller-settable GUC markers.

The current F1 Product-create verifier path is evidence for one narrow operation only. It does not demonstrate closure of every ordinary Catalog/Measurement service path.

## 2. F-01 relationship and identifier discipline

Earlier C8.1 reports described F-01 as a conflict between a Runtime-callable signed API and a separate Governance executor, and treated DQ-10 as an unresolved separate identifier. The current consolidated decision register resolves the architecture selection at the DQ-10-B level.

Do not conflate F-01 and DQ-10-B as identifiers. Where F-01's candidate alternatives conflict with the later approved DQ-10-B requirements, DQ-10-B is authoritative. Any residual F-01 work is now a **contract-to-implementation reconciliation task**, not an outstanding owner choice between those superseded alternatives. The actual F-01 source document was not located in the current branch under the previously cited `docs/design/POSTGRES_RUNTIME_PRIVILEGE_PROOF_REVIEW_v1.md` path; the older reports' path reference must be treated as unverified until a real current path is identified.

## 3. What remains technically open under the approved architecture

- Build the operation-by-operation coordinator inventory for the ordinary Django lock callsites, trigger locks, cross-app Media locks, and FK/key-share wait paths.
- Map each operation to a typed coordinator contract, exact identity arguments, lock order, signed mutation, verifier owner, EXECUTE surface, and atomic transaction boundary.
- Reconcile every invoker-security trigger side effect, including Product initial Category history, Category Transfer aggregation, and MeasurementUnit revision counter/current-pointer writes, with verifier-owned protected paths.
- Prove denied direct DML for Runtime and successful positive workflows through the approved fixed routines under the exact non-owner principal.
- Close deferred-FK, partial-unique, sequence, PUBLIC EXECUTE, replay/rollback, and verifier-safety evidence without granting broad UPDATE.
- Keep C8.2 blocked until C8.1 acceptance is formally complete.

The 73 ORM `select_for_update()` callsites, concrete dynamic registries, cross-app Media locks, Catalog/Measurement trigger locks, and Commerce inbound FK edges remain relevant source evidence. DQ-10-B does not make those dependencies disappear; it defines the approved direction for resolving them.

## 4. Current repository / PR evidence

- Repository: `a7367reza/Catalog`
- Official base: `main`, SHA `5a6ccd019de8115b7799a325c15b81fc1606a818`
- PR #21: OPEN / DRAFT / NOT MERGED.
- Current PR head at this checkpoint: `f1b94c04f08d2123983dde05257fd5e0533de739`.
- Comparison from tested F1 source SHA `31435d741c205c68a2c12af369c26033e4314220`: 49 commits ahead / 0 behind; the comparison reports only documentation and the workflow trigger/comment file, with no application source, migration, Installer SQL, manifest, or test-source change after the tested source snapshot.
- The current PR head has no push or pull_request workflow runs and no combined status contexts. PR review list is empty; the PR remains Draft.
- Integrated Installer v6 workflow run `47805569218` remains PASS for its exact tested source SHA only. It is not a fresh check on the current PR head.

**Merge disposition:** continue to hold PR #21 until the exact current head has relevant successful CI and a final diff/review pass. The owner delegated timing; this hold is a technical gate, not a request for additional permission.

## 5. Verification and boundaries

- GitHub repository, PR, decision register, roadmap, current report, compare metadata, workflow runs, combined status and review records were inspected.
- No tests/workflows were run in this read-only reconciliation.
- No application code, migration, Installer SQL, role, grant, revoke, ACL, key, feature flag, database or deployment changed.
- `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`.
- C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.
