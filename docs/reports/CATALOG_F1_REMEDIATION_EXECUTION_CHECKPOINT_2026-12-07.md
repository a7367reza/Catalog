# F1 Remediation Execution Checkpoint — 2026-12-07

**Repository:** `a7367reza/Catalog`  
**Official branch:** `main`  
**Verified main SHA:** `50d4cebb5ca1940c7db912ce6f8dea4bac09de5d`

## Owner authorization

The owner explicitly authorized two isolated work packages:
1. Implement Installer v6 under the exact immutable-v5 compatibility contract in `docs/design/F1_INSTALLER_V6_PREUPGRADE_COMPATIBILITY_CONTRACT.md`.
2. Implement the independent reversible Commerce migration renaming the five overlength index names, without editing `commerce/migrations/0001_initial.py`.

This supersedes prior documentation saying owner authorization was pending. It does not authorize target database operations, deployment, feature-flag enablement, or scope expansion.

## Commerce PR #19 — current evidence

- PR: https://github.com/a7367reza/Catalog/pull/19
- Branch: `catalog-test-run/commerce-index-names`
- Head SHA: `11b51c09e5f89fd16114f4e84a24a29e309d0634`
- Base main SHA: `50d4cebb5ca1940c7db912ce6f8dea4bac09de5d`
- Compare: 4 commits ahead, 0 behind; 11 changed files.
- PR remains open and Draft; it is not merged.
- GitHub commit-status lookup returned an empty status list, and workflow-run lookup for the head SHA returned no runs. The workflow source has both manual dispatch and a narrowly scoped push trigger, but no run evidence exists for this head in the connected session.
- No local tests were executed. Django checks, `makemigrations --check --dry-run`, PostgreSQL forward/reverse migration behavior, and actual index-name collision checks remain unverified.
- `commerce/migrations/0001_initial.py` is unchanged.

Do not mark Commerce accepted or merge PR #19 until the exact head SHA has successful PostgreSQL CI evidence and the logs have been reviewed.

## Installer v6 — current evidence

The immutable v5 package was re-read from current main:
- `manifest.json` declares Installer version 5.
- Its pinned body hash for `public.catalog_product_category_assignment_insert_guard_fn()` remains the historical v5 value `58145e0b8e58a106473751573f3fda655ab22b2d877d60d2186f42d76bea539f`.
- The current Catalog migration-0050 source body hash remains `d0ca0f3863c9ddfb66f896b6491b343278300fcab350188a101ce2983156e514`.
- v5 manifest, SQL package, and checksums have not been modified.

The contract has been updated to reflect that implementation is owner-authorized. However, no Installer v6 Python, SQL, manifest, or frozen-v5 fixture changes have been committed yet. No claim of v6 implementation or test success is made.

## Execution constraints and safety

- The available GitHub connector supports repository reads and Git object/PR writes, but exposes no workflow-dispatch operation.
- No local working tree was available; a direct GitHub clone attempt failed because the execution environment could not resolve github.com.
- No PostgreSQL test cluster was available in this session.
- No target database, role, grant, trigger, key, deployment, or feature flag was changed.

## Current project gates

- C8.1: OPEN / BLOCKING — NO-GO.
- C8.2: blocked.
- DQ-10: unresolved.
- `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`.
- Commerce: implementation submitted; acceptance pending.
- Installer v6: authorized; implementation pending.

## Next actions

1. Owner manually dispatches the focused Catalog/PostgreSQL workflow on PR #19's branch with `test_scope=targeted` and `test_modules=commerce.tests.CommerceModelContractTests`; review the exact tested SHA and logs.
2. Continue Installer v6 on its own branch only when the full v5 fixture, overlay, selected-manifest verification, role no-op, and rollback tests can be authored and checked together. Preserve v5 byte-for-byte.
3. Rerun the full F1 acceptance workflow on the exact resulting main SHA before changing any project gate. No deployment or feature-flag enablement follows automatically from a test pass.
