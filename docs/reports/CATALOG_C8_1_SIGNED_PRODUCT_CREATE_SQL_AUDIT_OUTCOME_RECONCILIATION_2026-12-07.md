# C8.1 Signed Product Create — SQL Audit / Outcome Reconciliation — 2026-12-07

## 1. Scope and evidence boundary

Read-only reconciliation of the Signed Product Create path at branch `f1/installer-v6-implementation`, HEAD `38b0aa816ff82ef8f9b59891d2ed4f87e6b1d979`. Reviewed the application adapter and payload codec, Installer v6 SQL object definitions, generated manifest contract, command-ledger tests, real-schema signed-command tests, Django Runtime adapter tests, Catalog Audit/Outbox migration/helper/event registry, and the current workflow evidence.

No application code, SQL, migration, Installer manifest, role, grant, ACL, trigger, signing key, feature flag, target database or deployment was changed. No local test command was run in this documentation pass.

## 2. Finding — three distinct append-only command records exist

The signed SQL operation does not merely verify a signature and return a Product ID. It records a successful command through three linked records in schema `catalog_security`:

| Record | Evidence captured | Integrity / ownership |
|---|---|---|
| `command_ledger` | Stable command UUID, semantic request digest, operation code, actor type/ID, target type/ID, payload schema and payload, plus recorded timestamp, transaction ID, backend PID and session user | NOLOGIN `pinmarket_command_ledger` owner; append-only UPDATE/DELETE/TRUNCATE guards; semantic digest constraint |
| `nonce_ledger` | Nonce, command link, signer key ID, envelope SHA-256, issued/expiry timestamps, signed scope type/ID, and recording metadata | Same ledger owner; append-only guards; unique nonce/command constraints and restrictive foreign key |
| `command_outcomes` | SUCCEEDED status, result entity type/ID, exact initial Category-history row ID, nonce and request digest, plus commit metadata | Same ledger owner; append-only guards; restrictive foreign keys and result-shape constraints |

A deferred constraint trigger on `command_ledger` prevents a command row from committing unless its nonce row and outcome row also exist. The verifier calls the typed ledger functions; Runtime has no direct table or ledger-API access. The Installer manifest denies Runtime access to all three tables and the internal ledger functions.

The Product-create payload codec is deliberately closed and currently carries only a 16-byte correlation UUID. The Category target is represented separately in the signed command fields. Therefore the ledger is not a full copy of a Product document or arbitrary user-entered Product content.

## 3. Transaction and security boundary

The SQL function `catalog_security.consume_signed_command(bytea,bytea)` is the only Runtime entry point:

- `SECURITY DEFINER`, owned by NOLOGIN `pinmarket_verifier`.
- Fixed `search_path = pg_catalog, pg_temp`.
- PUBLIC EXECUTE revoked; exact EXECUTE granted to `pinmarket_runtime`.
- Runtime has no direct access to the ledger tables, ledger API, key tables, or internal verifier functions.
- The verifier validates the signed command, acquires the command/nonce and authority locks, re-reads/revalidates key and authority state, and handles replay before mutation.
- For a new command, one caller-owned transaction appends the command and nonce records, inserts Product, requires the exact INITIAL Category history row created by the Installer-managed history writer trigger, appends the outcome, and returns the typed result.

The command ledger functions are separately owned by `pinmarket_command_ledger`; their narrow EXECUTE grants are for the verifier, not Runtime. The ledger role and tables are not granted to Runtime. The history trigger is a distinct, narrowly scoped writer path; it is not evidence that Runtime can insert history rows directly.

Because all writes occur in the caller's transaction, a failure after any append/insertion rolls the entire unit back. The ledger records successful committed commands, not a durable record of every rejected attempt: signature, authorization, scope, or later transaction failures that abort before commit do not leave a committed command/outcome triplet.

## 4. Is this Catalog Audit / Outbox equivalent?

**Classification: security-command audit equivalent for successful Signed Product Create; not a Catalog domain Audit/Outbox event.**

What it proves well:
- who issued the signed operation (actor identity and database session identity);
- which fixed operation and target Category were authorized;
- which semantic request digest, signer key, nonce, envelope digest, signed scope and time window were used;
- which Product and INITIAL Category-history row resulted;
- transaction correlation and atomic successful completion;
- append-only retention and replay/idempotency identity.

What it does not provide:
- a `CatalogAuditEvent` row or a `CatalogOutboxEvent` row;
- a Catalog event UUID, event type/version, or delivery status;
- a published `catalog.product.created.v1` domain-event contract (no such Product-created spec is currently in the reviewed `EVENT_SPECS` registry);
- an Outbox dispatch/lease/retry/ack worker;
- durable records of failed/rejected signed attempts.

The Django adapter calls only `catalog_security.consume_signed_command` and does not call `record_catalog_event`. Adding a second Python-side append after the SQL call would be the wrong boundary: it could split the operation across transactions or connections and would not be a valid substitute for an atomic append inside the signed verifier transaction.

The SQL ledger is therefore sufficient evidence for the security execution and successful-result audit of this narrow operation. It must not be described as a general replacement for Catalog domain events or Outbox delivery.

## 5. Policy disposition — no automatic duplicate event

The reviewed DQ-10-B decision approves operation-specific SECURITY DEFINER coordinators and signed writes; it does not decide whether each successful signed command must also emit a business/domain event. The current event registry likewise contains no Product-created event.

Recommended policy boundary for owner confirmation:
1. Keep the three command-ledger records as the authoritative security/execution audit trail for Signed Product Create. Do not duplicate them with a second generic Audit row merely to repeat command metadata.
2. Require a separate Product-created domain event only if a documented Catalog business-audit or downstream-consumer requirement needs it.
3. If such an event is required, define its event contract and append it within the same verifier-owned SQL transaction (through a narrowly typed writer path), not in the Django adapter after the command returns. Keep event payload minimal and explicitly approved.
4. Treat rejected-attempt monitoring as a separate security telemetry requirement; do not imply that the success ledger captures failed verification/authorization attempts.
5. Keep Outbox delivery worker design separate from event append and require its own exact identity/claim/lease/retry/ack privilege contract.

No event type, SQL writer, privilege, worker, or policy decision is authorized by this source reconciliation.

## 6. Test and workflow evidence

The exact current branch HEAD `38b0aa816ff82ef8f9b59891d2ed4f87e6b1d979` has no workflow run attached directly to that SHA. However, the current Actions history contains successful run [47832412144](https://github.com/a7367reza/Catalog/actions/runs/47832412144) on tested code SHA `3775c29f9b233e8d871c54f8b9b8688e1e4491e6`.

GitHub reports all three jobs SUCCESS:
- Django/PostgreSQL 18 job: selected P3 two-connection lock-order and signed Product-create tests; independent signer comparison; Django adapter end-to-end against the real installed schema as Runtime.
- Installer against the real Django-migrated schema: install, verify, re-install, verify, plus drift/fail-closed checks.
- Synthetic Installer tests: fresh install, re-install, verify, drift and fail-closed checks.

The compare from tested SHA `3775c29f9b233e8d871c54f8b9b8688e1e4491e6` to current HEAD `38b0aa816ff82ef8f9b59891d2ed4f87e6b1d979` is 32 commits ahead / 0 behind. GitHub lists only documentation paths in that delta; no application source, migration, Installer SQL, manifest or test source changed after the successful tested snapshot. This supports applying the above source/test evidence to the current branch code, but it does not make the current documentation HEAD itself a CI-tested SHA.

Tests run in this pass: **none**. The successful workflow above is independently verified GitHub evidence, not a locally executed test claim.

## 7. Gate and next action

- Signed Product Create SQL audit/outcome classification: **DONE — source and CI evidence reconciled**.
- Draft/value mutation audit-boundary policy: **OPEN — owner/product decision required**.
- C8.1 overall: **OPEN / BLOCKING — NO-GO**.
- C8.2: **BLOCKED**.
- `CATALOG_SIGNED_PRODUCT_CREATE_ENABLED=0` remains unchanged.
- No target DB, Staging/Production, role/grant rollout, key provisioning or deployment was touched.

Next technical work remains the C8.1 global acceptance backlog: caller-specific Runtime capabilities and exact routine/sequence ACLs, trigger-maintained write paths, complete joined/dynamic lock closure, and the concrete deferred-FK/partial-unique-index cross-transaction wait graph. Do not close C8.1 or start C8.2 from this Product-create evidence alone.
