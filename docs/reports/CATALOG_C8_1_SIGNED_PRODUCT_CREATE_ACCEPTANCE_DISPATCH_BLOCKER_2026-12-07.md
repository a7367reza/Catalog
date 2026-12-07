# C8.1 Signed Product Create — Acceptance Run Dispatch Blocker — 2026-12-07

## 1. Scope and repository checkpoint

This checkpoint follows the signed Product-create verifier / trigger source trace. The live official branch was re-read before work:

- Repository: `a7367reza/Catalog`
- Branch: `main`
- Verified HEAD: `2cb1810e69cd12f45db3b1b0c7f876e6e2c404c7`
- Workflow: `.github/workflows/f1-provisioning-installer.yml`
- Workflow state: active; workflow ID `443090495`

The workflow source was inspected at the verified main snapshot. It is a manual `workflow_dispatch` workflow and contains:
- a real Django-migrated PostgreSQL schema job running `ops.catalog_security_installer.tests.test_real_schema_signed_command`;
- a Django job running `ops.catalog_security_installer.tests.test_real_schema_django_adapter` against the real installed schema as `pinmarket_runtime`.

## 2. Execution capability and blocker

The connected GitHub action surface available in this session exposes workflow/run reads, job/log/artifact reads, and rerun operations, but does not expose a workflow-dispatch operation. The existing rerun operations require an already-existing failed/cancelled run and cannot start this manual workflow on the current main commit. No suitable current run was established from the available read interface.

Therefore the required acceptance run **was not dispatched**. No test result is claimed, and no workflow PASS is inferred from source definitions. This is a tooling/action-capability blocker, not evidence that the workflow itself is broken or disabled.

## 3. Required owner action

A repository owner with Actions access must manually run:

1. Open [F1 Provisioning Installer workflow](https://github.com/a7367reza/Catalog/actions/workflows/f1-provisioning-installer.yml).
2. Select **Run workflow**, choose branch `main`, and start the workflow.
3. Confirm the run's checked-out `github.sha` equals the then-current `main` HEAD.
4. Retain the completed run URL and inspect all three jobs, especially the real migrated database and Django adapter E2E jobs.
5. Preserve/download the `installer-real-log` and `django-tests-log` artifacts before their short retention expires.

After the run, review exact tested commit, job conclusions, test names/results, and logs. A successful job must not be generalized beyond its actual scope.

## 4. Safety boundary and current gate

No tests or workflows were run in this checkpoint. No database was accessed. No application code, SQL, migration, Installer manifest, role/grant, trigger, signing key, feature flag, or deployment was changed. GitHub API-only reads were used; the local Working Tree was not inspected.

The feature flag remains disabled by default; target Development/Staging/Production state remains unverified. The broader per-object Runtime capability and global wait graph are still incomplete.

**C8.1 remains OPEN / BLOCKING — NO-GO. C8.2 remains blocked. DQ-10 remains unresolved.** Do not enable the flag, broaden Runtime privileges, or begin Category Transfer implementation based on this checkpoint.

**Next authorized action:** obtain the manual current-main acceptance run described above, inspect its exact evidence, then continue the remaining C8.1 per-object Runtime capability/global wait graph.
