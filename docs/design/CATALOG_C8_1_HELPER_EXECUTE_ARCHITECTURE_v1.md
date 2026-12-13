# C8.1 — Nested-helper EXECUTE architecture under DQ-10-B (design + proof, 2026-12-08)

**Status:** DESIGN AND PROOF ONLY. Nothing here is applied by the Installer; no ACL, role, grant, key or flag changes. **C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 remains blocked.**
Authority: DQ-10-B (APPROVED 2026-11-22; see [authority reconciliation](../reports/CATALOG_C8_1_DQ10_B_AUTHORITY_RECONCILIATION_2026-12-07.md)) selects typed, operation-specific SECURITY DEFINER coordinators and signed
operations with no broad Runtime UPDATE/DML. Approval does not implement them.

## The three helpers

`catalog_category_is_valid_published_leaf_fn(bigint)`, `catalog_effective_category_attribute(bigint,bigint)` and `catalog_normalize_brand_alias_fn(text)` are ordinary
functions called only from the bodies of attached SECURITY INVOKER trigger functions (2, 4 and 1 callers; no constraint, default or trigger dependency).
PostgreSQL checks EXECUTE on a nested function for **the role that fires the trigger**, not for the trigger function and not for the Runtime as such.

## Target design

1. No PUBLIC EXECUTE and no Runtime EXECUTE on any helper.
2. Explicit EXECUTE on each helper for the **SECURITY DEFINER coordinator owner roles** that perform the dependent writes (and the object owner).
3. The Runtime reaches the data only through the coordinator (`EXECUTE` on the coordinator itself); it holds no DML on the tables the triggers protect.
4. The verifier keeps the three helpers as OPEN security findings until that ACL is installed through a reviewed, Installer-managed change.

## Why it cannot be applied yet (proven)

While the legacy Runtime DML path (design P8) exists, the Runtime fires these triggers itself, so revoking PUBLIC EXECUTE breaks it
(`permission denied for function catalog_normalize_brand_alias_fn`). That is **EV-LEGACY-RUNTIME-DML-HELPER-DEPENDENCY**. Granting the helpers to the Runtime or to PUBLIC to keep
workflows alive is exactly the exposure C8.1 must remove, so nothing is granted to make tests pass.

## Proof on the real migrated schema (PostgreSQL 18.6, disposable database, proof-only roles)

`tests/test_runtime_effective.py::HelperExecuteArchitectureProofTests`:

- **EV-HELPER-COORDINATOR-DESIGN** — with the target ACL (PUBLIC revoked, EXECUTE for the coordinator owner only):
  - the Runtime calls the coordinator and the real `catalog_brandalias` trigger plus nested helper run as the definer (the forged `normalized_alias` is canonicalized);
  - the other two helpers work through a coordinator-owned function;
  - the Runtime cannot call any helper directly and cannot insert into the table;
  - the effective matrix shows Runtime `false`, coordinator `true`, no PUBLIC entry for each helper;
  - removing the coordinator owner's EXECUTE makes the coordinator fail — the explicit grant is necessary.
- **EV-LEGACY-RUNTIME-DML-HELPER-DEPENDENCY** — see above.

**Limits of the proof:** the end-to-end trigger path is exercised for the brand-alias helper; the other two are proven at the EXECUTE-mechanism level through a coordinator-owned function
(their trigger fixtures need category/attribute data). The final coordinator inventory, per-operation EXECUTE surface and signed-operation proof remain open DQ-10-B work.
