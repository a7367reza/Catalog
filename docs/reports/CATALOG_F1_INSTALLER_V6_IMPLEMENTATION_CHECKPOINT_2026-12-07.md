# F1 Installer v6 Implementation Checkpoint — 2026-12-07

## Status

**IMPLEMENTATION PARTIALLY VERIFIED — FULL ACCEPTANCE BLOCKED BY COMMERCE PR #19.** Owner authorization for the Installer v6 work package was given on 2026-12-07. This checkpoint records the first implementation and CI repair cycle; it does not approve deployment or enable signed Product Create.

- Official base: `main` at `50d4cebb5ca1940c7db912ce6f8dea4bac09de5d`.
- Working branch: `f1/installer-v6-implementation`.
- CI-tested implementation commit: `75b36710c6d0619a706407591e0222e065892f23`.
- Latest PR branch head after documentation-only reconciliation: `7b2fa44c0c5b71bfb1c2465cde4b93597b7e83b1`.
- Draft review PR: [#21](https://github.com/a7367reza/Catalog/pull/21).
- Current F1 acceptance workflow: [run 47798720189](https://github.com/a7367reza/Catalog/actions/runs/47798720189), tested code commit `75b36710c6d0619a706407591e0222e065892f23`; completed with synthetic and real-migrated-schema jobs **success**, but Django job **failure** due to the five known Commerce `models.E034` violations. The signed-command and Runtime adapter steps were skipped.
- No target database, staging/production environment, feature flag, runtime role, grant, key, or deployment was touched.

## Implemented scope on the branch

- Preserved the v5 package as a separate frozen `manifest_v5.json` and v5 SQL fixture; v6 builder uses the pinned v5 predecessor manifest.
- Added the v6 manifest and predecessor compatibility preflight for the exact Catalog 0050 change to `catalog_product_category_assignment_insert_guard_fn`. The compatibility overlay is transaction-local and is constrained to the one body-hash leaf; other predecessor properties remain subject to strict verification.
- Added v6 object-phase state transition and verification paths, with no v6 role/membership delta.
- Corrected selected-manifest restore-equivalent CHECK verification to use the selected manifest variable.
- Added disposable PostgreSQL v6 coverage for fresh install, same-version verify-only rerun, supported v5 histories, exact migration/body/metadata gates, tampering, drift, and rollback/state preservation.
- Added v6 tests to synthetic and real-migrated-schema workflow commands, and enabled `pipefail` for test commands piped through `tee`.
- Kept the separate Commerce remediation out of this branch. The five overlength indexes remain a separate forward-migration work package; `commerce/migrations/0001_initial.py` remains untouched.

## CI evidence and repair cycle

Earlier F1 run [47793461385](https://github.com/a7367reza/Catalog/actions/runs/47793461385) tested commit `0dcd06383c350eb2df3f8de05154a8d983ceeb11` and failed. Its artifacts were retrieved and inspected.

### Synthetic PostgreSQL job

- 368 tests ran; result: **4 failures, 6 errors, 1 skipped**.
- Findings included legacy v1–v4 comparison databases not being reconstructed to the pre-0050 function state; a v6 role-snapshot SQL alias issue; migration-row fixture insertion omitting the non-null `applied` value; a malformed drift-injection string; a temporary package test not copying the pinned v5 manifest; a brittle workflow static assertion; and Runtime provisioning diagnostics that did not expose captured output.
- Follow-up changes on the branch add pre-0050 preparation for secondary legacy fixture databases, correct the migration-row fixture, make the drift injection use an explicit newline, include the immutable v5 manifest in temporary package fixtures, replace the brittle workflow regex assertion, and expose both stdout/stderr when Runtime provisioning fails.

### Real Django-migrated-schema job

- 318 tests ran; result: **2 failures, 13 errors, 16 skipped**.
- The legacy predecessor fixture failures and v6 fixture errors overlap the synthetic findings above. The run was not an acceptance pass.
- The next workflow attempt must demonstrate that these fixture corrections resolve the errors against both synthetic and real migrated schemas.

### Django job

- Failed before its targeted signed Product-create acceptance could complete. The independent Commerce index-name remediation remains separate and is not silently waived by this Installer branch.

## Current verification state

The follow-up run [47798720189](https://github.com/a7367reza/Catalog/actions/runs/47798720189) has completed. The synthetic PostgreSQL job and real Django-migrated-schema job both concluded **success**. The real-schema job completed role provisioning, Django migrations, CLI install/verify/re-install/verify, and Phase 4 integration tests. Static Installer tests also passed. The Django job concluded **failure** at `python manage.py check` with exactly five `models.E034` violations for the overlength Commerce indexes; the signed-command tests and Runtime adapter E2E were skipped. Job logs were reviewed; successful synthetic and real-schema jobs uploaded artifacts `16050712730` and `16050243255` respectively. Do not mark v6 accepted until the Commerce changes are integrated and the exact resulting SHA passes Django, signed-command and Runtime adapter E2E, with logs/artifacts reviewed.

## Files and boundaries

Implementation/test changes are under:

- `ops/catalog_security_installer/` — builder, manifests, SQL verifier/object phase, migration-body source tooling, and tests.
- `.github/workflows/f1-provisioning-installer.yml` — acceptance workflow and failure-propagation safeguards.
- `.github/workflows/f1-installer-v6-manifest-builder.yml` — v6 manifest generation workflow.
- `docs/` — roadmap, project state, decision/handoff and this checkpoint.

The v5 package and its frozen fixtures are intended to remain byte-identical; verify this explicitly in acceptance. The branch does not change Django migrations or any target database. No deployment or feature-flag activation is authorized by this implementation work.

## Current project gates and next action

- C8.1 remains **OPEN / BLOCKING — NO-GO**; C8.2 remains blocked; DQ-10 remains unresolved.
- `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`.
- Commerce PR #19 remains an independent blocker until its reversible migration and model-state changes pass PostgreSQL forward/reverse checks and Django system checks.
- Next: obtain owner review/merge of the separate Commerce PR #19 (currently Draft and unmerged), then rebase or integrate its migration/model-state fix into the Installer acceptance branch and rerun the full F1 workflow on the resulting exact SHA. Do not waive `models.E034`, merge Installer v6 before full acceptance, or deploy.

## Additional immutability verification

A direct GitHub Contents comparison against `main` confirmed byte-identical v5 package preservation on the implementation branch:

- `ops/catalog_security_installer/manifest_v5.json` == `main:ops/catalog_security_installer/manifest.json` (blob SHA `6e791977c88cf5a90f6d30850ec95bf2321c8521`).
- Frozen fixture `tests/fixtures/installer_v5/manifest.json` is byte-identical to `manifest_v5.json`.
- Frozen v5 `010_roles.sql`, `020_objects.sql`, and `900_verify.sql` fixtures each match their corresponding `main` v5 source files byte-for-byte (blob SHAs: `831b2121a7e1128cf1c0aed22d43b2b880a801dd`, `b5afcbf5d91819a1fc0c3074ac6712970d14e362`, and `16f048028c038782159c3b30889f78ab8972ebc5` respectively).

This is repository-content verification, not a replacement for the required CI test that rejects tampered v5 packages before database mutation.

## Follow-up run 47798720189 — partial live status

The workflow is now running on code commit `75b36710c6d0619a706407591e0222e065892f23` (documentation-only commits followed on the PR branch). Static Installer tests passed. The real-schema job completed its PostgreSQL setup, role provisioning, Django migration phase, and Installer CLI install/verify/re-install/verify smoke phase successfully; its Phase 4 integration suite is still running. The synthetic PostgreSQL integration suite is still running.

The Django job completed and failed at `python manage.py check` before the targeted lock-order/signed Product-create tests. It reported exactly five `models.E034` violations for the five overlength Commerce indexes. This is the independent blocker addressed by Draft PR [#19](https://github.com/a7367reza/Catalog/pull/19). PR #19's scoped runs [47786600086](https://github.com/a7367reza/Catalog/actions/runs/47786600086) and [47786977943](https://github.com/a7367reza/Catalog/actions/runs/47786977943) passed Django checks, `makemigrations --check --dry-run`, PostgreSQL migration tests, Commerce model tests (2/2), and the reverse/forward index rename verification. PR #19 is still Draft and unmerged; its changes are not on this Installer branch or main.

No final Installer v6 acceptance conclusion is possible until the synthetic and real-schema Phase 4 suites complete and their artifacts/logs are reviewed. The Django signed-command tests and Runtime adapter E2E remain skipped in this run because `manage.py check` failed first.


## Final result of follow-up run 47798720189

The run has completed and was tested against code commit `75b36710c6d0619a706407591e0222e065892f23` (the current PR branch head is `acdde4152fe9ab43a81aca6504943b46af8bbc95`, a later documentation-only commit).

| Job | Result | Evidence |
|---|---|---|
| Static Installer tests | PASS | Step completed successfully |
| Synthetic PostgreSQL Installer tests | PASS | Job `146560877225`; artifact `16050712730` |
| Real Django-migrated-schema Installer tests | PASS | Job `146560876701`; artifact `16050243255`; includes CLI smoke and Phase 4 integration suite |
| Django lock-order / signed Product-create test job | FAIL | Job `146560877252`; `manage.py check` stops on exactly five Commerce `models.E034` index-name violations |
| Independent signer and Runtime adapter E2E | NOT RUN | Workflow correctly skipped these after Django job failure |

The Django log confirms the five names already enumerated in the Commerce remediation: `commerce_inventory_movement_inventory_time_idx`, `commerce_inventory_movement_source_idx`, `commerce_offer_product_avail_idx`, `commerce_store_product_active_idx`, and `commerce_store_product_variant_idx`. This is not an Installer v6 failure established by the passing synthetic/real-schema suites; it is an integration gate that remains unresolved until PR #19 is merged or otherwise integrated through the approved review process.

PR #19 remains Draft/open and unmerged at head `f41beee81f7666b53964dde7dc64a18e481c179a`. Its scoped checks passed, including reversible PostgreSQL index rename verification, Django checks, migration-state check, and Commerce model tests (2/2). This evidence does not authorize merging it or substitute for the integrated F1 run.

**Acceptance conclusion:** Installer v6 has passed its synthetic and real migrated-schema suites, but overall F1 acceptance is **BLOCKED / NOT ACCEPTED**. No production or target database action occurred; `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`; C8.1 remains OPEN / BLOCKING — NO-GO.


## Commerce prerequisite review status update

Following verification of the exact PR file list and both completed PostgreSQL workflow runs, Commerce PR #19 was marked **Ready for review** (not merged). Its changed-file set contains the reversible migration `commerce/migrations/0004_rename_overlength_indexes.py`, model metadata, focused tests, CI workflow/trigger and documentation; `commerce/migrations/0001_initial.py` is not changed. Runs 47786600086 and 47786977943 each completed successfully (`django-postgres-tests` job conclusion `success`). The second run explicitly verified reverse to Commerce 0003 and forward to 0004 with all five old/new index names.

PR #19 remains open, ready for owner review, and unmerged. This status change is not an approval or merge. PR #21 remains Draft. Do not integrate #19 into the F1 branch until it is merged through normal review; then rerun the full F1 workflow on the combined exact SHA. Overall F1 acceptance remains BLOCKED / NOT ACCEPTED.


## Live GitHub revalidation — 2026-12-07 (supersedes earlier PR-state wording above)

At this revalidation, the implementation branch contained commit `7b2fa44c0c5b71bfb1c2465cde4b93597b7e83b1` before this documentation update. The branch comparison against `main` reports 95 commits ahead and 0 behind; the comparison base remains `50d4cebb5ca1940c7db912ce6f8dea4bac09de5d`.

- Commerce PR [#19](https://github.com/a7367reza/Catalog/pull/19) is **OPEN / READY FOR REVIEW / NOT MERGED**, head `f41beee81f7666b53964dde7dc64a18e481c179a`. The two targeted PostgreSQL workflow runs recorded above passed. Current review submissions and inline review threads were empty at this revalidation. Its five-index migration has not been integrated into the Installer branch or `main`.
- Installer PR [#21](https://github.com/a7367reza/Catalog/pull/21) is **OPEN / DRAFT / NOT MERGED**. Current review submissions and inline review threads were empty at this revalidation.
- No workflow runs were returned for either PR head by the commit-run lookup in this revalidation. This does not change the recorded results of runs 47798720189, 47786600086, or 47786977943; it means no additional exact-head run was verified here.
- No PR merge, deployment, target database operation, role/grant/key change, or feature-flag change was performed. `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0` remains the required setting.

**Next gated action:** the repository owner must complete the normal review and merge of PR #19. Only after that merge may its Commerce migration be integrated into `f1/installer-v6-implementation`, followed by full F1 acceptance on the resulting exact commit. Do not treat the general instruction to continue as a substitute for the explicit owner review/merge gate.


## Commerce PR #19 merged and integrated into Installer branch — 2026-12-07

The repository owner explicitly authorized the merge. Commerce PR [#19](https://github.com/a7367reza/Catalog/pull/19) was successfully squash-merged into `main` as commit `5a6ccd019de8115b7799a325c15b81fc1606a818`. It is CLOSED / MERGED. The five-index reversible migration, model state, focused tests, and PostgreSQL workflow correction have now also been integrated into `f1/installer-v6-implementation` as a separate sequence of commits; no direct changes were made to `main` after the PR merge.

Integrated files:
- `.github/catalog-test-trigger.txt`
- `.github/workflows/catalog-postgres-tests.yml`
- `commerce/models.py`
- `commerce/migrations/0004_rename_overlength_indexes.py`
- `commerce/tests.py`

The transfer preserves the PR implementation: five shortened index names, reversible Commerce 0004 RenameIndex operations, model metadata assertions, and CI verification of reverse-to-0003 / forward-to-0004. `commerce/migrations/0001_initial.py` remains unchanged. The workflow no longer suppresses the five `models.E034` errors and verifies old/new index names in disposable PostgreSQL.

The Commerce evidence remains scoped to runs [47786600086](https://github.com/a7367reza/Catalog/actions/runs/47786600086) and [47786977943](https://github.com/a7367reza/Catalog/actions/runs/47786977943), both successful on their recorded PR commits; the full Catalog/Measurement regression was skipped. No new test result is available yet on the combined Installer branch. The push-triggered full F1 workflow [run 47805710557](https://github.com/a7367reza/Catalog/actions/runs/47805710557) has been created on exact SHA `230c2cbe2fe48a3720677258bf3c7467be2c1f21` and was **PENDING** at this checkpoint; jobs had not yet been reported. Review all jobs, logs and artifacts before acceptance.

Installer PR [#21](https://github.com/a7367reza/Catalog/pull/21) remains OPEN / DRAFT / NOT MERGED. Do not merge it until exact-SHA integrated acceptance passes. `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`; no target database, staging/production environment, role/grant, key or deployment was touched. C8.1 remains OPEN / BLOCKING — NO-GO; C8.2 blocked; DQ-10 unresolved.


## Exact combined-branch acceptance run — 2026-12-07

- Final combined branch SHA: `230c2cbe2fe48a3720677258bf3c7467be2c1f21`.
- Main merge commit is an ancestor of the Installer branch; compare reports 113 commits ahead and 0 behind.
- Push-triggered F1 workflow run [47805710557](https://github.com/a7367reza/Catalog/actions/runs/47805710557) targets this exact SHA. At the latest poll recorded here, run status was **PENDING** and no job results were yet returned. Do not claim any tests passed on this combined SHA until the run completes and logs/artifacts are inspected.
- `commerce/migrations/0001_initial.py` is byte-identical between `main` and the Installer branch. The immutable v5 manifest on the Installer branch retains blob SHA `6e791977c88cf5a90f6d30850ec95bf2321c8521`.
- PR #19 is CLOSED / MERGED; PR #21 remains OPEN / DRAFT / NOT MERGED.


## Final integrated F1 acceptance result — 2026-12-07

Full F1 workflow [47805569218](https://github.com/a7367reza/Catalog/actions/runs/47805569218) completed **SUCCESS** on tested code SHA `31435d741c205c68a2c12af369c26033e4314220`. All three jobs passed: synthetic Installer suite (`146582525921`), Django/Signer/Runtime adapter E2E (`146582526398`), and Installer against the real Django-migrated schema (`146582526479`). The Django job explicitly passed two-connection P3 lock-order tests, signed Product-create adapter, independent Ed25519 signer comparison, and real-schema Runtime adapter E2E. The real-schema job passed migrations, CLI install/verify/reinstall/verify and Phase 4 drift/fail-closed tests.

The latest branch head after docs is recorded in the PR. Compare from tested SHA `31435d7` to the current branch head showed only workflow-trigger/comment and documentation changes; application source, migrations, Installer SQL, manifests and test source were unchanged. This supports integrated code acceptance at the tested source scope. It does not close C8.1, C8.2, C8.3 or C9, and does not authorize target-environment provisioning/deployment. PR #21 remains Draft; `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0`.
