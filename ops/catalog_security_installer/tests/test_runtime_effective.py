"""C8.1 -- Runtime effective-privilege closure over the Catalog + Measurement object set.

Run (destructive; a disposable PostgreSQL 18 superuser connection via libpq env vars):
    PINMARKET_INSTALLER_TEST_DESTRUCTIVE=1 PINMARKET_INSTALLER_FIXTURE=synthetic|real \
        python -m unittest ops.catalog_security_installer.tests.test_runtime_effective -v

* RuntimeInventoryStaticTests          -- no database: inventory determinism, manifest/inventory agreement, the exact OPEN GAP ledger.
* PostgresTriggerExecuteSemanticsTests -- real PostgreSQL proofs (trigger vs direct invocation, EXECUTE at firing, nested helper).
* RuntimeEffectiveDriftTests           -- real PostgreSQL adversarial drift tests; the verifier must fail closed and never repair.
* RealSchemaInventoryReconciliationTests / RealSchemaTriggerHelperDependencyTests -- need the Django-migrated schema (fixture `real`).
"""
import contextlib
import io
import json
import os
import re
import shutil
import tempfile
import unittest
import uuid
from unittest import mock
from collections import Counter
from pathlib import Path

from ops.catalog_security_installer import build_manifest, installer
from ops.catalog_security_installer.tests import harness as h
from ops.catalog_security_installer.tests.test_installer import DbCase, FN, _snap, needs_db, real_only

PKG = Path(installer.__file__).resolve().parent
REPO = PKG.parents[1]
MANAGED = "catalog_product_category_initial_assignment_fn()"
HELPERS = ["catalog_category_is_valid_published_leaf_fn(p_category_id bigint)",
           "catalog_effective_category_attribute(p_category_revision_id bigint, p_attribute_definition_id bigint)",
           "catalog_normalize_brand_alias_fn(value text)"]
ORPHANS = ["catalog_gtin_event_immutable_fn()", "measurement_sale_unit_identity_guard_fn()"]
TABLE_PRIVILEGES = ["SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE", "REFERENCES", "TRIGGER", "MAINTAIN"]   # PostgreSQL 17+ MAINTAIN included
BASELINE = {"status": "OPEN", "findings": 92, "tables": 0, "sequences": 0, "routines": 92}
KNOWN_EVIDENCE = {
    "EV-TRIGGER-DIRECT": ("PostgresTriggerExecuteSemanticsTests", "test_ev_trigger_direct_invocation_is_impossible"),
    "EV-TRIGGER-FIRING": ("PostgresTriggerExecuteSemanticsTests", "test_ev_trigger_firing_does_not_need_execute_on_the_trigger_function"),
    "EV-NESTED-HELPER": ("PostgresTriggerExecuteSemanticsTests", "test_ev_nested_helper_needs_execute_for_the_firing_role"),
    "EV-NO-DML": ("PostgresTriggerExecuteSemanticsTests", "test_ev_no_dml_role_never_reaches_trigger_or_helper"),
    "EV-HELPER-CALLERS": ("RealSchemaTriggerHelperDependencyTests", "test_ev_helper_callers_are_attached_invoker_triggers"),
    "EV-ORPHAN-LEGACY-MIGRATIONS": ("RuntimeInventoryStaticTests", "test_ev_orphan_legacy_migrations"),
    "EV-LEGACY-RUNTIME-DML-HELPER-DEPENDENCY": ("HelperExecuteArchitectureProofTests", "test_ev_legacy_runtime_dml_helper_dependency"),
    "EV-HELPER-COORDINATOR-DESIGN": ("HelperExecuteArchitectureProofTests", "test_ev_helper_coordinator_design"),
    "INSTALLER-MANAGED": None,
}


def _inventory():
    return json.loads((PKG / "runtime_inventory.json").read_text(encoding="utf-8"))


def _manifest():
    return json.loads((PKG / "manifest.json").read_text(encoding="utf-8"))


RECONCILIATION_DOC = REPO / "docs" / "reports" / "CATALOG_C8_1_ROUTINE_RECONCILIATION_2026-12-08.md"
ROW_BEGIN, ROW_END = "<!-- BEGIN ROUTINE TABLE -->", "<!-- END ROUTINE TABLE -->"


def final_routine_rows(q):
    """The 93 in-scope routines with their FINAL (post-install) identity, classification, ACL state and Runtime effective EXECUTE, as markdown rows."""
    classes = {f"{r['name']}({r['identity_args']})": r["class"] for r in _inventory()["routines"]}
    open_ = {r["signature"]: r["security_open"] for r in _manifest()["runtime_effective"]["routines"]}
    raw = q("SELECT p.proname || '(' || pg_get_function_identity_arguments(p.oid) || ')', pg_get_userbyid(p.proowner), p.prosecdef, "
            "CASE WHEN p.proacl IS NULL THEN 'default (PUBLIC EXECUTE)' ELSE p.proacl::text END, has_function_privilege('pinmarket_runtime', p.oid, 'EXECUTE') "
            "FROM pg_proc p WHERE p.pronamespace = 'public'::regnamespace AND (left(p.proname, 8) = 'catalog_' OR left(p.proname, 12) = 'measurement_') "
            "ORDER BY p.proname COLLATE \"C\", pg_get_function_identity_arguments(p.oid) COLLATE \"C\"")
    rows = []
    for i, line in enumerate(raw.splitlines(), 1):
        sig, owner, secdef, acl, eff = line.split("|")
        rows.append(f"| {i} | `{sig}` | {classes[sig]} | {owner} | {'yes' if secdef == 't' else 'no'} | `{acl}` | {'yes' if eff == 't' else 'no'} | "
                    f"{'OPEN finding' if open_[sig] else 'closed'} |")
    return rows


class RuntimeInventoryStaticTests(unittest.TestCase):
    def setUp(self):
        self.inv = _inventory()
        self.re = _manifest()["runtime_effective"]

    def test_inventory_file_is_deterministic(self):
        text = (PKG / "runtime_inventory.json").read_text(encoding="utf-8")
        self.assertEqual(text, json.dumps(self.inv, indent=1, ensure_ascii=False, sort_keys=True) + "\n")

    def test_inventory_is_sorted_unique_and_exact(self):
        inv = self.inv
        self.assertEqual(inv["counts"], {"tables": 49, "sequences": 49, "routines": 93})
        names = [t["name"] for t in inv["tables"]]
        self.assertEqual(names, sorted(names))
        self.assertEqual(len(set(names)), 49)
        sigs = [(r["name"], r["identity_args"]) for r in inv["routines"]]
        self.assertEqual(sigs, sorted(sigs))
        self.assertEqual(len(set(sigs)), 93)
        self.assertEqual(Counter(r["class"] for r in inv["routines"]),
                         {"attached_trigger_function": 88, "nested_trigger_helper": 3, "orphan_trigger_function": 2})
        for o in inv["tables"] + inv["sequences"] + inv["routines"]:
            self.assertEqual((o["schema"], o["owner"]), ("public", "pinmarket_owner"), o["name"])
        self.assertEqual(sorted(s["table"] for s in inv["sequences"]), names)
        self.assertTrue(all(s["name"] == s["table"] + "_id_seq" for s in inv["sequences"]))
        self.assertTrue(all(not r["security_definer"] for r in inv["routines"]), "migration-derived routines are all SECURITY INVOKER")

    def test_the_five_investigated_routines_are_classified_exactly(self):
        by_sig = {f"{r['name']}({r['identity_args']})": r["class"] for r in self.inv["routines"]}
        for sig in HELPERS:
            self.assertEqual(by_sig[sig], "nested_trigger_helper", sig)
        for sig in ORPHANS:
            self.assertEqual(by_sig[sig], "orphan_trigger_function", sig)

    def test_manifest_section_is_built_from_the_inventory(self):
        re_ = self.re
        self.assertEqual(re_["tables"], [t["name"] for t in self.inv["tables"]])
        self.assertEqual(re_["sequences"], [s["name"] for s in self.inv["sequences"]])
        self.assertEqual([r["signature"] for r in re_["routines"]], [f"{r['name']}({r['identity_args']})" for r in self.inv["routines"]])
        self.assertEqual(re_["role"], "pinmarket_runtime")
        self.assertEqual(re_["table_policy"]["privileges"], TABLE_PRIVILEGES)
        self.assertEqual(re_["sequence_policy"]["privileges"], ["USAGE", "SELECT", "UPDATE"])
        self.assertEqual(re_["routine_policy"]["privilege"], "EXECUTE")
        self.assertEqual(len({id(re_["table_policy"]), id(re_["sequence_policy"]), id(re_["routine_policy"])}), 3, "DML and EXECUTE policies are separate sections")

    def test_open_security_findings_are_exact_evidence_backed_and_not_blanket(self):
        open_ = [r for r in self.re["routines"] if r["security_open"]]
        closed = [r for r in self.re["routines"] if not r["security_open"]]
        self.assertEqual(Counter(r["class"] for r in open_),
                         {"attached_trigger_function": 87, "nested_trigger_helper": 3, "orphan_trigger_function": 2})
        self.assertEqual([r["signature"] for r in closed], [MANAGED], "only the Installer-managed function is closed")
        self.assertEqual(len(open_) + len(closed), 93)
        for r in self.re["routines"]:
            self.assertIs(r["runtime_execute"], False, "target policy: no effective Runtime EXECUTE on any in-scope routine")
            self.assertNotRegex(r["signature"], r"[*%]", "no wildcard / blanket entry")
            self.assertTrue(r["evidence"])
            self.assertLessEqual(set(r["evidence"]), set(KNOWN_EVIDENCE), r["signature"])
            if r["security_open"]:
                self.assertTrue(r["closure"].strip() and r["blocked_by"], r["signature"])
        # an open finding is a blocking security finding, never an accepted exception
        self.assertEqual((self.re["table_policy"]["exceptions"], self.re["sequence_policy"]["exceptions"],
                          self.re["routine_policy"]["exceptions"], self.re["default_acl_policy"]["exceptions"]), ([], [], [], []))
        helpers = [r for r in open_ if r["class"] == "nested_trigger_helper"]
        self.assertTrue(all("NOT safe yet" in r["closure"] for r in helpers), "helpers must not be presented as safely closable before the coordinators exist")

    def test_the_table_privilege_list_has_one_central_definition_including_maintain(self):
        """MAINTAIN is checked; build_manifest.RUNTIME_TABLE_PRIVILEGES is the only definition, and no stale seven-privilege list remains in code, SQL or tests."""
        self.assertEqual(build_manifest.RUNTIME_TABLE_PRIVILEGES, TABLE_PRIVILEGES)
        self.assertIn("MAINTAIN", self.re["table_policy"]["privileges"])
        self.assertEqual(len(self.re["table_policy"]["privileges"]), len(set(self.re["table_policy"]["privileges"])))
        stale = re.compile(r'["\']TRUNCATE["\']\s*,\s*["\']REFERENCES["\']\s*,\s*["\']TRIGGER["\']\s*\]')       # a list that ends at TRIGGER = the old seven
        for path in list(PKG.glob("*.py")) + list((PKG / "tests").glob("*.py")) + list((PKG / "sql").glob("*.sql")):
            self.assertIsNone(stale.search(path.read_text(encoding="utf-8")), f"stale seven-privilege table list in {path.name}")
        sql = (PKG / "sql" / "900_verify.sql").read_text(encoding="utf-8")
        self.assertNotRegex(sql, r"'(TRUNCATE|REFERENCES)'\s*,", "the verifier must take the table privileges from the manifest, not from its own list")

    def test_every_cited_evidence_id_has_a_test(self):
        import sys
        module = sys.modules[__name__]
        for ev, target in KNOWN_EVIDENCE.items():
            if target is not None:
                self.assertTrue(hasattr(getattr(module, target[0]), target[1]), ev)

    def test_verifier_covers_every_object_class_and_stays_read_only(self):
        text = (PKG / "sql" / "900_verify.sql").read_text(encoding="utf-8")
        for token in ("has_table_privilege", "has_sequence_privilege", "has_function_privilege", "has_any_column_privilege",
                      "pg_default_acl", "runtime_effective", "aclexplode", "'table_policy'", "'sequence_policy'", "'routine_policy'", "SECURITY STATUS: OPEN / BLOCKING - NO-GO"):
            self.assertIn(token, text)

    def test_ev_orphan_legacy_migrations(self):
        """EV-ORPHAN-LEGACY-MIGRATIONS: the two orphaned functions are still part of the migration history (so removal needs reverse-migration and
        restore evidence that does not exist), but no migration leaves a trigger attached to them at the end of the forward chain."""
        gtin = (REPO / "catalog" / "migrations" / "0015_gtin_integrity.py").read_text(encoding="utf-8")
        self.assertIn("CREATE OR REPLACE FUNCTION catalog_gtin_event_immutable_fn()", gtin)
        self.assertIn("DROP FUNCTION IF EXISTS catalog_gtin_event_immutable_fn()", gtin)           # reverse of 0015 removes it
        gtin16 = (REPO / "catalog" / "migrations" / "0016_gtin_workflow_hardening.py").read_text(encoding="utf-8")
        self.assertIn("catalog_gtin_event_guard_fn", gtin16)                                       # 0016 replaces the trigger, not the function
        self.assertNotIn("DROP FUNCTION IF EXISTS catalog_gtin_event_immutable_fn()", gtin16)
        meas = (REPO / "measurement" / "migrations" / "0002_measurement_unit_revisions.py").read_text(encoding="utf-8")
        self.assertIn("CREATE OR REPLACE FUNCTION measurement_sale_unit_identity_guard_fn()", meas)
        self.assertIn("DeleteModel", (REPO / "measurement" / "migrations" / "0004_remove_saleunit.py").read_text(encoding="utf-8"))


@needs_db
class PostgresTriggerExecuteSemanticsTests(unittest.TestCase):
    """Real PostgreSQL proofs, on a throwaway database with throwaway roles (never the project roles)."""

    def setUp(self):
        h.prepare_template()   # keeps cluster state identical to the other DB suites; creates nothing we depend on
        tag = uuid.uuid4().hex[:8]
        self.db = f"pm_f1_proof_{tag}"
        self.dml, self.nodml = f"pm_proof_dml_{tag}", f"pm_proof_nodml_{tag}"
        h.sh(f'CREATE DATABASE "{self.db}"')
        self.addCleanup(lambda: [h.sh(f'DROP ROLE IF EXISTS "{r}"', check=False) for r in (self.dml, self.nodml)])
        self.addCleanup(h.drop_db, self.db)
        self.addCleanup(lambda: [h.sh(f'DROP OWNED BY "{r}"', self.db, check=False) for r in (self.dml, self.nodml)])
        for r in (self.dml, self.nodml):
            h.sh(f'CREATE ROLE "{r}" NOLOGIN')
        h.sh(f"""
            CREATE TABLE t (id int GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY, v text);
            CREATE FUNCTION helper(x text) RETURNS text LANGUAGE sql AS $$ SELECT lower(x) $$;
            CREATE FUNCTION trg() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN NEW.v := helper(NEW.v); RETURN NEW; END $$;
            CREATE TRIGGER t_trg BEFORE INSERT ON t FOR EACH ROW EXECUTE FUNCTION trg();
            GRANT INSERT, SELECT ON t TO "{self.dml}";
            GRANT USAGE ON SCHEMA public TO "{self.dml}", "{self.nodml}";""", self.db)

    def as_role(self, role, sql):
        return h.sh(f'SET ROLE "{role}"; {sql}', self.db, check=False)

    def test_ev_trigger_direct_invocation_is_impossible(self):
        """EV-TRIGGER-DIRECT: even a role that HOLDS EXECUTE (here via PUBLIC) cannot invoke a trigger function directly."""
        self.assertEqual(h.q(f"SELECT has_function_privilege('{self.nodml}', 'trg()', 'EXECUTE')", self.db), "t")
        proc = self.as_role(self.nodml, "SELECT trg()")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("trigger functions can only be called as triggers", proc.stderr)

    def test_ev_trigger_firing_does_not_need_execute_on_the_trigger_function(self):
        """EV-TRIGGER-FIRING: with EXECUTE on the trigger function revoked from PUBLIC, the trigger still fires for a DML role."""
        h.sh("REVOKE EXECUTE ON FUNCTION trg() FROM PUBLIC", self.db)
        self.assertEqual(h.q(f"SELECT has_function_privilege('{self.dml}', 'trg()', 'EXECUTE')", self.db), "f")
        proc = self.as_role(self.dml, "INSERT INTO t(v) VALUES ('AbC')")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(h.q("SELECT v FROM t", self.db), "abc", "the trigger ran (it lower-cased the value) without EXECUTE")

    def test_ev_nested_helper_needs_execute_for_the_firing_role(self):
        """EV-NESTED-HELPER: a helper called from an invoker trigger needs EXECUTE for the role that fires the trigger."""
        h.sh("REVOKE EXECUTE ON FUNCTION helper(text) FROM PUBLIC", self.db)
        denied = self.as_role(self.dml, "INSERT INTO t(v) VALUES ('X')")
        self.assertNotEqual(denied.returncode, 0)
        self.assertIn("permission denied for function helper", denied.stderr)
        h.sh(f'GRANT EXECUTE ON FUNCTION helper(text) TO "{self.dml}"', self.db)
        self.assertEqual(self.as_role(self.dml, "INSERT INTO t(v) VALUES ('Y')").returncode, 0)

    def test_ev_no_dml_role_never_reaches_trigger_or_helper(self):
        """EV-NO-DML: a role with no DML privilege is stopped at the table, before any trigger or helper is involved."""
        proc = self.as_role(self.nodml, "INSERT INTO t(v) VALUES ('Z')")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("permission denied for table t", proc.stderr)


@needs_db
class RuntimeEffectiveDriftTests(DbCase):
    """Every mutation is applied as superuser AFTER a clean install; verify must report it, must not change anything, and re-running install must
    also fail (no self-healing). Runs on both fixtures (synthetic stubs and the real migrated schema)."""

    def setUp(self):
        super().setUp()
        self.install()
        self.verify()

    def defaults_snapshot(self):
        return self.q("SELECT coalesce(string_agg(defaclrole::regrole::text || '|' || defaclnamespace::text || '|' || defaclobjtype::text || '|' || defaclacl::text, ';' "
                      "ORDER BY defaclrole::regrole::text, defaclnamespace, defaclobjtype), '') FROM pg_default_acl")

    def assertDrift(self, mutation, *needles):
        for statement in ([mutation] if isinstance(mutation, str) else mutation):
            self.sql(statement)
        before, defaults = _snap(self.db), self.defaults_snapshot()
        err = self.expect(installer.EXIT_DRIFT, "VERIFY FAILED", self.verify)
        for needle in needles:
            self.assertIn(needle, str(err))
        self.assertEqual((_snap(self.db), self.defaults_snapshot()), (before, defaults), "verify must never change the database")
        with self.assertRaises(installer.InstallerError):
            self.install()                                   # install re-run: fails closed, no repair
        self.assertEqual((_snap(self.db), self.defaults_snapshot()), (before, defaults), "install re-run must not self-heal")

    # ---- clean state
    def test_clean_install_passes_integrity_but_the_security_result_is_open_no_go(self):
        before = _snap(self.db)
        _, proc = self.verify()
        self.assertEqual(proc.security, {"status": "OPEN", "findings": 92, "tables": 0, "sequences": 0, "routines": 92})
        for part in ("SECURITY STATUS: OPEN / BLOCKING - NO-GO; findings=92", "attached_trigger_function=87", "nested_trigger_helper=3", "orphan_trigger_function=2"):
            self.assertIn(part, proc.stderr)
        self.assertNotIn("SECURITY STATUS: CLOSED", proc.stderr)
        self.assertEqual(_snap(self.db), before)

    def test_runtime_has_no_effective_table_or_sequence_privilege_and_the_exact_routine_ledger_on_a_clean_install(self):
        re_ = _manifest()["runtime_effective"]
        for table in re_["tables"]:
            for priv in re_["table_policy"]["privileges"]:
                self.assertEqual(self.q(f"SELECT has_table_privilege('pinmarket_runtime', 'public.{table}', '{priv}')"), "f", f"{table} {priv}")
            for priv in ("SELECT", "INSERT", "UPDATE", "REFERENCES"):
                self.assertEqual(self.q(f"SELECT has_any_column_privilege('pinmarket_runtime', 'public.{table}', '{priv}')"), "f", f"{table} column {priv}")
        for seq in re_["sequences"]:
            for priv in re_["sequence_policy"]["privileges"]:
                self.assertEqual(self.q(f"SELECT has_sequence_privilege('pinmarket_runtime', 'public.{seq}', '{priv}')"), "f", f"{seq} {priv}")
        got = {r.split("|")[0]: r.split("|")[1] for r in self.q(
            "SELECT p.proname || '(' || pg_get_function_identity_arguments(p.oid) || ')' || '|' || has_function_privilege('pinmarket_runtime', p.oid, 'EXECUTE') "
            "FROM pg_proc p WHERE p.pronamespace = 'public'::regnamespace AND (left(p.proname, 8) = 'catalog_' OR left(p.proname, 12) = 'measurement_')").splitlines()}
        self.assertEqual(len(got), 93)
        self.assertEqual({sig for sig, eff in got.items() if eff == "false"}, {MANAGED})
        self.assertEqual({r["signature"] for r in re_["routines"] if r["security_open"]}, {sig for sig, eff in got.items() if eff == "true"},
                         "the open security findings list exactly the routines the Runtime can effectively execute")


    # ---- the default gate: CLI exit code and banner; no GUC involved
    def cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = installer.main(["--dsn", self.dsn, *argv])
        return rc, out.getvalue(), err.getvalue()

    def test_cli_verify_is_fail_closed_by_default_without_any_guc(self):
        self.assertNotIn("runtime_closure_strict", os.environ.get("PGOPTIONS", ""))
        rc, out, _ = self.cli("verify")
        self.assertEqual(rc, installer.EXIT_SECURITY_OPEN)
        self.assertIn("VERIFY OK (integrity)", out)
        self.assertIn("SECURITY STATUS: OPEN / BLOCKING - NO-GO; findings=92 (tables=0, sequences=0, routines=92)", out)
        self.assertIn("this is not a security pass", out)
        self.assertNotIn("CLOSED", out)

    def test_cli_integrity_only_is_never_displayed_as_a_security_pass(self):
        rc, out, _ = self.cli("verify", "--integrity-only")
        self.assertEqual(rc, installer.EXIT_OK)
        self.assertIn("SECURITY STATUS: NOT EVALUATED", out)
        self.assertIn("not a security pass", out)
        self.assertNotIn("CLOSED", out)

    def test_cli_install_reports_the_security_result_and_does_not_hide_it(self):
        rc, out, _ = self.cli("install", "--phase", "objects")
        self.assertEqual(rc, installer.EXIT_OK)                              # the installation itself succeeded ...
        self.assertIn("INSTALL OK", out)
        self.assertIn("SECURITY STATUS: OPEN / BLOCKING - NO-GO; findings=92", out)   # ... and the result is displayed
        self.assertNotIn("CLOSED", out)

    def test_cli_detail_lists_every_open_finding(self):
        rc, out, _ = self.cli("verify", "--detail")
        self.assertEqual(rc, installer.EXIT_SECURITY_OPEN)
        self.assertEqual(out.count("runtime_effective: FINDING routine "), 92)
        self.assertIn("blocked by: DQ-10-B coordinators / signed write operations are not implemented", out)
        self.assertIn("closure: NOT safe yet", out)

    def test_cli_counts_direct_grants_and_never_reports_closed_while_any_finding_exists(self):
        self.sql("GRANT SELECT ON public.catalog_category TO pinmarket_runtime; GRANT USAGE ON SEQUENCE public.catalog_category_id_seq TO pinmarket_runtime")
        rc, out, _ = self.cli("verify")
        self.assertEqual(rc, installer.EXIT_SECURITY_OPEN)
        self.assertIn("findings=94 (tables=1, sequences=1, routines=92)", out)

    def test_cli_integrity_failure_takes_precedence_over_the_security_gate(self):
        self.sql("GRANT SELECT ON public.catalog_category TO PUBLIC")
        rc, out, err = self.cli("verify")
        self.assertEqual(rc, installer.EXIT_DRIFT)
        self.assertIn("VERIFY FAILED", err)
        self.assertNotIn("SECURITY STATUS", out)

    def test_verify_is_read_only_in_every_mode(self):
        before, defaults = _snap(self.db), self.defaults_snapshot()
        for argv in (("verify",), ("verify", "--detail"), ("verify", "--integrity-only")):
            self.cli(*argv)
        self.verify_strict_safely()
        self.assertEqual((_snap(self.db), self.defaults_snapshot()), (before, defaults), "no verify mode may change the database")

    def verify_strict_safely(self):
        try:
            self.verify_strict()
        except installer.InstallerError:
            pass

    # ---- PUBLIC / direct / inherited access on tables and sequences
    def test_public_table_grants_are_detected(self):
        self.assertDrift("GRANT SELECT, INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER ON public.catalog_category TO PUBLIC",
                         "runtime_effective: table public.catalog_category: Runtime has effective {SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER} via {PUBLIC}")

    def test_public_sequence_grants_are_detected(self):
        self.assertDrift("GRANT USAGE, SELECT, UPDATE ON SEQUENCE public.catalog_category_id_seq TO PUBLIC",
                         "runtime_effective: sequence public.catalog_category_id_seq: Runtime has effective {USAGE,SELECT,UPDATE} via {PUBLIC}")

    def test_public_column_level_grant_is_detected(self):
        self.assertDrift("GRANT SELECT (id) ON public.catalog_category TO PUBLIC", "Runtime has effective {column:SELECT} via {PUBLIC}")

    def verify_strict(self):
        with mock.patch.dict(os.environ, {"PGOPTIONS": "-c pm.runtime_closure_strict=1"}):
            return installer.verify(dsn=self.dsn, psql=h.PSQL)

    def test_strict_in_sql_enforcement_also_fails_a_clean_install_on_exactly_the_open_findings(self):
        """Secondary mechanism (raw-verifier callers): pm.runtime_closure_strict raises inside the SQL. The default CLI gate does not need it."""
        before = _snap(self.db)
        err = str(self.expect(installer.EXIT_DRIFT, "VERIFY FAILED", self.verify_strict))
        self.assertIn("runtime_effective: strict closure: SECURITY STATUS: OPEN / BLOCKING - NO-GO; findings=92; tables=0; sequences=0; routines=92", err)
        self.assertEqual(err.count("runtime_effective: strict finding: routine "), 92)
        for banned in ("unexpected", "missing", "owner expected", "ACL differs", "via {PUBLIC"):
            self.assertNotIn(banned, err)
        self.assertEqual(_snap(self.db), before)

    def test_direct_runtime_grants_are_open_security_findings_by_default(self):
        """Direct grants to the Runtime role (the legacy ops-domain boundary, design P8) are NOT tolerated as a pass: the security result counts them."""
        self.sql("GRANT SELECT, INSERT, UPDATE, DELETE ON public.catalog_category, public.catalog_brand TO pinmarket_runtime; "
                 "GRANT USAGE, SELECT ON SEQUENCE public.catalog_category_id_seq TO pinmarket_runtime")
        _, proc = self.verify()                                      # integrity holds (the Installer contract tolerates the grants) ...
        self.assertEqual(proc.security, {"status": "OPEN", "findings": 95, "tables": 2, "sequences": 1, "routines": 92})   # ... the security result does not
        self.assertIn("SECURITY STATUS: OPEN / BLOCKING - NO-GO; findings=95", proc.stderr)
        err = str(self.expect(installer.EXIT_DRIFT, "VERIFY FAILED", self.verify_strict))
        self.assertIn('runtime_effective: strict finding: table public.catalog_category: Runtime has effective {SELECT,INSERT,UPDATE,DELETE} via {"direct grant to the Runtime role"}', err)
        self.assertIn('runtime_effective: strict finding: sequence public.catalog_category_id_seq: Runtime has effective {USAGE,SELECT} via {"direct grant to the Runtime role"}', err)

    def test_direct_runtime_grant_combined_with_public_is_always_a_violation(self):
        self.assertDrift(["GRANT SELECT ON public.catalog_category TO pinmarket_runtime", "GRANT SELECT ON public.catalog_category TO PUBLIC"],
                         'Runtime has effective {SELECT} via {PUBLIC,"direct grant to the Runtime role"}')

    def test_inherited_privilege_through_role_membership_is_detected(self):
        self.addCleanup(lambda: (h.sh("DROP OWNED BY drift_reader", self.db, check=False), h.sh("DROP ROLE IF EXISTS drift_reader", check=False)))
        h.sh("DROP ROLE IF EXISTS drift_reader", check=False)
        self.assertDrift(["CREATE ROLE drift_reader NOLOGIN", "GRANT SELECT ON public.catalog_category TO drift_reader",
                          "GRANT drift_reader TO pinmarket_runtime"],
                         'Runtime has effective {SELECT} via {"role membership / inheritance"}')

    def test_other_roles_own_grants_are_tolerated_but_giving_the_runtime_access_to_them_is_not(self):
        """The Installer contract tolerates other roles' grants on in-scope objects (see test_real_schema_contract); only the Runtime's effective
        access matters. Membership of the Runtime in such a role is rejected."""
        h.sh("DROP ROLE IF EXISTS drift_other", check=False)
        self.addCleanup(lambda: (h.sh("DROP OWNED BY drift_other", self.db, check=False), h.sh("DROP ROLE IF EXISTS drift_other", check=False)))
        self.sql("CREATE ROLE drift_other NOLOGIN; GRANT SELECT ON public.catalog_category TO drift_other; GRANT USAGE ON SEQUENCE public.catalog_category_id_seq TO drift_other")
        self.verify()
        self.install()
        self.assertDrift("GRANT drift_other TO pinmarket_runtime", 'Runtime has effective {SELECT} via {"role membership / inheritance"}',
                         'sequence public.catalog_category_id_seq: Runtime has effective {USAGE}')

    def test_table_owner_drift_is_detected(self):
        self.assertDrift("ALTER TABLE public.catalog_category OWNER TO pinmarket_migrator",
                         "table public.catalog_category owner expected pinmarket_owner got pinmarket_migrator")

    # ---- routines
    def test_public_execute_grant_on_the_managed_function_is_detected(self):
        self.assertDrift(f"GRANT EXECUTE ON FUNCTION {FN} TO PUBLIC",
                         f"runtime_effective: routine {MANAGED}: Runtime effective EXECUTE expected false got t (PUBLIC; class attached_trigger_function)")

    def test_explicit_runtime_execute_grant_on_a_ledger_routine_is_detected(self):
        self.assertDrift("GRANT EXECUTE ON FUNCTION public.catalog_normalize_brand_alias_fn(text) TO pinmarket_runtime",
                         "routine catalog_normalize_brand_alias_fn(value text) ACL differs from the reviewed default")

    def test_revoking_public_execute_from_a_nested_helper_makes_the_ledger_stale(self):
        self.assertDrift("REVOKE EXECUTE ON FUNCTION public.catalog_normalize_brand_alias_fn(text) FROM PUBLIC",
                         "routine catalog_normalize_brand_alias_fn(value text): security finding is stale",
                         "class nested_trigger_helper")

    def test_revoking_public_execute_from_a_trigger_function_makes_the_ledger_stale(self):
        self.assertDrift("REVOKE EXECUTE ON FUNCTION public.catalog_identity_lifecycle_guard_fn() FROM PUBLIC",
                         "routine catalog_identity_lifecycle_guard_fn(): security finding is stale")

    def test_routine_owner_and_security_attribute_drift_are_detected(self):
        self.assertDrift(["ALTER FUNCTION public.catalog_identity_lifecycle_guard_fn() SECURITY DEFINER"],
                         "routine catalog_identity_lifecycle_guard_fn() SECURITY DEFINER expected false got t")

    # ---- inventory: missing / unexpected / ambiguous
    def test_missing_and_unexpected_tables_are_detected(self):
        self.assertDrift("ALTER TABLE public.catalog_brandalias RENAME TO catalog_brandalias_renamed",
                         "missing in-scope tables {catalog_brandalias}", "unexpected in-scope tables {catalog_brandalias_renamed}")

    def test_unexpected_table_and_its_sequence_are_detected(self):
        self.assertDrift("CREATE TABLE public.catalog_drift_extra (id bigint GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY)",
                         "unexpected in-scope tables {catalog_drift_extra}", "unexpected in-scope sequences {catalog_drift_extra_id_seq}")

    def test_missing_sequence_is_detected(self):
        self.assertDrift(["ALTER TABLE public.catalog_brandalias ALTER COLUMN id DROP IDENTITY"], "missing in-scope sequences {catalog_brandalias_id_seq}")

    def test_unexpected_view_in_scope_is_detected(self):
        self.assertDrift("CREATE VIEW public.catalog_drift_view AS SELECT 1 AS x", "unexpected in-scope view / materialized view / foreign table relations {catalog_drift_view:v}")

    def test_missing_routine_is_detected(self):
        self.assertDrift("DROP FUNCTION public.catalog_gtin_event_immutable_fn()", "missing in-scope routines {catalog_gtin_event_immutable_fn()}")

    def test_unexpected_routine_and_ambiguous_overload_are_detected(self):
        self.assertDrift(["CREATE FUNCTION public.catalog_drift_fn() RETURNS int LANGUAGE sql AS 'SELECT 1'",
                          "CREATE FUNCTION public.catalog_normalize_brand_alias_fn(a integer) RETURNS integer LANGUAGE sql AS 'SELECT a'"],
                         "unexpected in-scope routines", "catalog_drift_fn()", "catalog_normalize_brand_alias_fn(a integer)")

    # ---- default-privilege drift
    def test_default_acl_drift_for_schema_public_is_detected(self):
        self.assertDrift("ALTER DEFAULT PRIVILEGES FOR ROLE pinmarket_owner IN SCHEMA public GRANT SELECT ON TABLES TO pinmarket_runtime",
                         "runtime_effective: default privileges drift (role|schema|objtype|acl) pinmarket_owner|public|r|")

    def test_global_default_acl_drift_for_a_pinmarket_role_is_detected(self):
        self.assertDrift("ALTER DEFAULT PRIVILEGES FOR ROLE pinmarket_owner REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC",
                         "runtime_effective: default privileges drift (role|schema|objtype|acl) pinmarket_owner|*|f|")

    def test_default_acl_for_sequences_is_detected(self):
        self.assertDrift("ALTER DEFAULT PRIVILEGES FOR ROLE pinmarket_owner IN SCHEMA public GRANT USAGE ON SEQUENCES TO PUBLIC",
                         "default privileges drift (role|schema|objtype|acl) pinmarket_owner|public|S|")


@needs_db
@real_only
class RealSchemaInventoryReconciliationTests(DbCase):
    """Re-derives EVERY inventory field from the Django-migrated schema (before the Installer objects phase). Counts are never trusted alone."""

    def derive(self):
        def rows(sql):
            return [line.split("\t") for line in h.sh(sql, self.db, extra=("-F", "\t")).stdout.splitlines()]
        pfx = "(left({a}.relname, 8) = 'catalog_' OR left({a}.relname, 12) = 'measurement_')"
        tables = rows("SELECT n.nspname, c.relname, pg_get_userbyid(c.relowner) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                      f"WHERE n.nspname = 'public' AND c.relkind IN ('r','p') AND {pfx.format(a='c')} ORDER BY c.relname COLLATE \"C\"")
        seqs = rows("SELECT n.nspname, s.relname, t.relname, pg_get_userbyid(s.relowner) FROM pg_class s JOIN pg_namespace n ON n.oid = s.relnamespace "
                    "JOIN pg_depend d ON d.objid = s.oid AND d.classid = 'pg_class'::regclass AND d.deptype IN ('i','a') JOIN pg_class t ON t.oid = d.refobjid "
                    f"WHERE s.relkind = 'S' AND n.nspname = 'public' AND {pfx.format(a='t')} ORDER BY s.relname COLLATE \"C\"")
        rtn = rows("SELECT n.nspname, p.proname, pg_get_function_identity_arguments(p.oid), pg_get_function_result(p.oid), pg_get_userbyid(p.proowner), "
                   "p.prosecdef::text, l.lanname, CASE WHEN p.prorettype = 'trigger'::regtype THEN (CASE WHEN EXISTS (SELECT 1 FROM pg_trigger t "
                   "WHERE t.tgfoid = p.oid AND NOT t.tgisinternal) THEN 'attached_trigger_function' ELSE 'orphan_trigger_function' END) "
                   "ELSE 'nested_trigger_helper' END FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace JOIN pg_language l ON l.oid = p.prolang "
                   "WHERE n.nspname = 'public' AND (left(p.proname, 8) = 'catalog_' OR left(p.proname, 12) = 'measurement_') AND NOT EXISTS "
                   "(SELECT 1 FROM pg_depend d WHERE d.classid = 'pg_proc'::regclass AND d.objid = p.oid AND d.deptype = 'e') "
                   "ORDER BY p.proname COLLATE \"C\", pg_get_function_identity_arguments(p.oid) COLLATE \"C\"")
        return {"tables": [{"schema": a, "name": b, "owner": c} for a, b, c in tables],
                "sequences": [{"schema": a, "name": b, "table": c, "owner": d} for a, b, c, d in seqs],
                "routines": [{"schema": a, "name": b, "identity_args": c, "result": d, "owner": e, "security_definer": f == "true", "language": g, "class": k}
                             for a, b, c, d, e, f, g, k in rtn]}

    def test_inventory_matches_the_migrated_schema_object_by_object(self):
        live, inv = self.derive(), _inventory()
        for kind, key in (("tables", lambda o: o["name"]), ("sequences", lambda o: o["name"]),
                          ("routines", lambda o: f"{o['name']}({o['identity_args']})")):
            want, got = {key(o): o for o in inv[kind]}, {key(o): o for o in live[kind]}
            self.assertEqual(sorted(set(want) - set(got)), [], f"{kind}: inventory objects missing from the migrated schema")
            self.assertEqual(sorted(set(got) - set(want)), [], f"{kind}: unexpected objects in the migrated schema not in the inventory")
            wrong = sorted(k for k in want if want[k] != got[k])
            self.assertEqual(wrong, [], f"{kind}: objects whose recorded identity / owner / classification differ: {[(k, want[k], got[k]) for k in wrong][:3]}")
        self.assertEqual({k: len(v) for k, v in live.items()}, {"tables": 49, "sequences": 49, "routines": 93})
        self.assertEqual(Counter(r["class"] for r in live["routines"]),
                         {"attached_trigger_function": 88, "nested_trigger_helper": 3, "orphan_trigger_function": 2})

    def test_routines_outside_the_scope_prefixes_are_not_silently_ignored(self):
        """media_assets routines exist outside catalog_/measurement_: record them so a future prefix change cannot hide them."""
        other = self.q("SELECT count(*) FROM pg_proc p WHERE p.pronamespace = 'public'::regnamespace AND p.proname NOT LIKE 'catalog\\_%' AND p.proname NOT LIKE 'measurement\\_%' "
                       "AND NOT EXISTS (SELECT 1 FROM pg_depend d WHERE d.classid = 'pg_proc'::regclass AND d.objid = p.oid AND d.deptype = 'e')")
        self.assertEqual(other, "3", "3 routines (media_assets) are outside this scope and outside this task; a different count must be reviewed")


@needs_db
@real_only
class RealSchemaTriggerHelperDependencyTests(DbCase):
    """Trigger execution and nested helper execution on the REAL catalog_brandalias trigger, with roles that are not the project roles."""

    def setUp(self):
        super().setUp()
        self.role = "pm_proof_brand_dml"
        self.addCleanup(lambda: (h.sh(f'DROP OWNED BY "{self.role}"', self.db, check=False), h.sh(f'DROP ROLE IF EXISTS "{self.role}"', check=False)))
        h.sh(f'DROP ROLE IF EXISTS "{self.role}"', check=False)
        self.sql(f'CREATE ROLE "{self.role}" NOLOGIN')
        self.sql(f'GRANT USAGE ON SCHEMA public TO "{self.role}"')
        self.sql(f'GRANT INSERT ON public.catalog_brandalias TO "{self.role}"')
        self.sql("INSERT INTO public.catalog_brand (id, created_at) OVERRIDING SYSTEM VALUE VALUES (9001, now())")
        self.n = 0

    def insert_alias(self):
        self.n += 1
        return h.sh(f"SET ROLE \"{self.role}\"; INSERT INTO public.catalog_brandalias (id, namespace, alias, normalized_alias, created_at, brand_id) "
                    f"OVERRIDING SYSTEM VALUE VALUES ({9000 + self.n}, 'proof', ' AbC {self.n} ', 'forged', now(), 9001)", self.db, check=False)

    def test_ev_helper_callers_are_attached_invoker_triggers(self):
        """EV-HELPER-CALLERS: each nested helper is referenced only from attached SECURITY INVOKER trigger functions, never from a constraint/default."""
        expected = {"catalog_category_is_valid_published_leaf_fn": 2, "catalog_effective_category_attribute": 4, "catalog_normalize_brand_alias_fn": 1}
        for helper, n in expected.items():
            callers = self.q("SELECT p.proname || '|' || p.prosecdef || '|' || EXISTS (SELECT 1 FROM pg_trigger t WHERE t.tgfoid = p.oid AND NOT t.tgisinternal) "
                             f"FROM pg_proc p WHERE p.pronamespace = 'public'::regnamespace AND p.prosrc LIKE '%{helper}%' AND p.proname <> '{helper}'").splitlines()
            self.assertEqual(len(callers), n, f"{helper}: {callers}")
            self.assertTrue(all(c.endswith("|false|true") for c in callers), callers)
            self.assertEqual(self.q(f"SELECT count(*) FROM pg_depend d WHERE d.refclassid = 'pg_proc'::regclass AND d.refobjid = "
                                    f"(SELECT oid FROM pg_proc WHERE proname = '{helper}') AND d.classid IN ('pg_constraint'::regclass, 'pg_attrdef'::regclass, "
                                    "'pg_class'::regclass, 'pg_trigger'::regclass)"), "0")

    def test_trigger_fires_after_execute_is_revoked_on_the_trigger_function_and_needs_the_nested_helper(self):
        self.assertEqual(self.insert_alias().returncode, 0)                              # baseline: PUBLIC default EXECUTE
        self.sql("REVOKE EXECUTE ON FUNCTION public.catalog_brand_alias_normalization_guard_fn() FROM PUBLIC")
        ok = self.insert_alias()
        self.assertEqual(ok.returncode, 0, ok.stderr)                                    # trigger function EXECUTE is not needed to fire it
        self.assertEqual(self.q("SELECT normalized_alias FROM public.catalog_brandalias WHERE id = 9002"), self.q("SELECT catalog_normalize_brand_alias_fn(' AbC 2 ')"),
                         "the trigger ran: the forged normalized_alias was canonicalized")
        self.sql("REVOKE EXECUTE ON FUNCTION public.catalog_normalize_brand_alias_fn(text) FROM PUBLIC")
        denied = self.insert_alias()
        self.assertNotEqual(denied.returncode, 0)
        self.assertIn("permission denied for function catalog_normalize_brand_alias_fn", denied.stderr)   # the nested helper needs it
        self.sql(f'GRANT EXECUTE ON FUNCTION public.catalog_normalize_brand_alias_fn(text) TO "{self.role}"')
        self.assertEqual(self.insert_alias().returncode, 0)

    def test_runtime_cannot_perform_the_dml_that_would_fire_these_triggers(self):
        """The Runtime role holds no DML privilege on the table (before and after the Installer objects phase)."""
        proc = h.sh("SET ROLE pinmarket_runtime; INSERT INTO public.catalog_brandalias (id, namespace, alias, normalized_alias, created_at, brand_id) "
                    "VALUES (9100, 'proof', 'x', 'x', now(), 9001)", self.db, check=False)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("permission denied for table catalog_brandalias", proc.stderr)
        self.sql(f'REVOKE INSERT ON public.catalog_brandalias FROM "{self.role}"')   # the Installer rejects unexpected grantees on in-scope tables
        self.install()
        proc = h.sh("SET ROLE pinmarket_runtime; INSERT INTO public.catalog_brandalias (id, namespace, alias, normalized_alias, created_at, brand_id) "
                    "VALUES (9100, 'proof', 'x', 'x', now(), 9001)", self.db, check=False)
        self.assertIn("permission denied for table catalog_brandalias", proc.stderr)


@needs_db
class ClosedPathTests(DbCase):
    """The security result can only become CLOSED when every finding is really closed; a closed claim is itself verified against the database."""

    def closed_package(self, tmp):
        shutil.copytree(PKG / "sql", Path(tmp) / "sql")
        shutil.copy(PKG / "manifest_v5.json", Path(tmp) / "manifest_v5.json")
        m = _manifest()
        for r in m["runtime_effective"]["routines"]:
            if r["security_open"]:
                r.update(security_open=False, acl="closed", blocked_by=[], closure="closed in this disposable test copy")
        for f in m["functions"]:                      # the existing direct function-ACL census pins 6 of these routines to the default ACL
            if f["schema"] == "public" and f["acl"] == [] and f["name"] in build_manifest.CENSUS_PINNED:
                f["acl"] = [f"{f['owner']}=X/{f['owner']}"]
        path = Path(tmp) / "manifest.json"
        path.write_text(json.dumps(m))
        return path, [r["signature"] for r in _manifest()["runtime_effective"]["routines"] if r["security_open"]]

    def test_exact_closure_yields_closed_and_a_closed_claim_is_verified(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, sigs = self.closed_package(tmp)
            self.assertEqual(len(sigs), 92)
            for sig in sigs:                                                # EXACT signatures only, in a disposable database; never ALL FUNCTIONS
                self.sql(f"REVOKE EXECUTE ON FUNCTION public.{sig} FROM PUBLIC")
            self.install(manifest_path=path)
            _, proc = installer.verify(self.dsn, h.PSQL, path)
            self.assertEqual(proc.security, {"status": "CLOSED", "findings": 0, "tables": 0, "sequences": 0, "routines": 0})
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = installer.main(["--dsn", self.dsn, "--manifest", str(path), "verify"])
            self.assertEqual(rc, installer.EXIT_OK)
            self.assertIn("SECURITY STATUS: CLOSED; findings=0", out.getvalue())
            # the closed claim is verified: re-opening a single routine fails the integrity verification
            self.sql(f"GRANT EXECUTE ON FUNCTION public.{sigs[0]} TO PUBLIC")
            err = self.expect(installer.EXIT_DRIFT, "VERIFY FAILED", lambda: installer.verify(self.dsn, h.PSQL, path))
            self.assertIn("Runtime effective EXECUTE expected false got t", str(err))


@needs_db
@real_only
class HelperExecuteArchitectureProofTests(DbCase):
    """Architecture proof for the three nested helpers under DQ-10-B, on the REAL migrated schema in a disposable database with proof-only roles.

    Design (not applied by this change): the helpers keep NO PUBLIC and NO Runtime EXECUTE; EXECUTE is granted explicitly to the SECURITY DEFINER
    coordinator owner roles that perform the dependent writes; the Runtime reaches the data only through the coordinator. It cannot be applied before the
    coordinators exist, because the legacy Runtime DML path (design P8) still fires the same triggers (EV-LEGACY-RUNTIME-DML-HELPER-DEPENDENCY)."""

    HELPER_SIGS = ["catalog_category_is_valid_published_leaf_fn(bigint)", "catalog_effective_category_attribute(bigint, bigint)",
                   "catalog_normalize_brand_alias_fn(text)"]

    def setUp(self):
        super().setUp()
        self.coord = "pm_proof_coord"
        h.sh(f"DROP ROLE IF EXISTS {self.coord}", check=False)
        self.addCleanup(lambda: (h.sh(f"DROP OWNED BY {self.coord}", self.db, check=False), h.sh(f"DROP ROLE IF EXISTS {self.coord}", check=False)))
        self.sql(f"CREATE ROLE {self.coord} NOLOGIN; GRANT USAGE ON SCHEMA public TO {self.coord}, pinmarket_runtime")
        self.sql(f"GRANT INSERT ON public.catalog_brandalias TO {self.coord}; GRANT SELECT ON ALL TABLES IN SCHEMA public TO {self.coord}")
        self.sql("INSERT INTO public.catalog_brand (id, created_at) OVERRIDING SYSTEM VALUE VALUES (9001, now())")
        self.sql("CREATE FUNCTION public.pm_proof_create_alias(p_id bigint, p_alias text) RETURNS void LANGUAGE sql SECURITY DEFINER "
                 "SET search_path = pg_catalog, public AS $$ INSERT INTO public.catalog_brandalias (id, namespace, alias, normalized_alias, created_at, brand_id) "
                 "OVERRIDING SYSTEM VALUE VALUES (p_id, 'proof', p_alias, 'forged', now(), 9001) $$")
        self.sql("CREATE FUNCTION public.pm_proof_call_helpers() RETURNS boolean LANGUAGE sql SECURITY DEFINER SET search_path = pg_catalog, public AS "
                 "$$ SELECT public.catalog_category_is_valid_published_leaf_fn(1) IS NOT NULL AND (SELECT count(*) >= 0 FROM public.catalog_effective_category_attribute(1, 1)) "
                 "AND public.catalog_normalize_brand_alias_fn(' X ') IS NOT NULL $$")
        for fn in ("pm_proof_create_alias(bigint, text)", "pm_proof_call_helpers()"):
            self.sql(f"ALTER FUNCTION public.{fn} OWNER TO {self.coord}; REVOKE ALL ON FUNCTION public.{fn} FROM PUBLIC; GRANT EXECUTE ON FUNCTION public.{fn} TO pinmarket_runtime")

    def as_runtime(self, sql):
        return h.sh(f"SET ROLE pinmarket_runtime; {sql}", self.db, check=False)

    def test_ev_legacy_runtime_dml_helper_dependency(self):
        """EV-LEGACY-RUNTIME-DML-HELPER-DEPENDENCY: while the Runtime still has ordinary DML (design P8), closing the helper breaks its workflows."""
        self.sql("GRANT INSERT ON public.catalog_brandalias TO pinmarket_runtime")
        insert = lambda i: self.as_runtime(f"INSERT INTO public.catalog_brandalias (id, namespace, alias, normalized_alias, created_at, brand_id) "
                                           f"VALUES ({i}, 'proof', 'a{i}', 'x', now(), 9001)")
        self.assertEqual(insert(9101).returncode, 0)
        self.sql("REVOKE EXECUTE ON FUNCTION public.catalog_normalize_brand_alias_fn(text) FROM PUBLIC")
        proc = insert(9102)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("permission denied for function catalog_normalize_brand_alias_fn", proc.stderr)

    def test_ev_helper_coordinator_design(self):
        """EV-HELPER-COORDINATOR-DESIGN: no PUBLIC and no Runtime EXECUTE on the helpers; EXECUTE only for the definer coordinator owner; the Runtime
        still reaches the data through the coordinator, trigger and nested helper included."""
        for sig in self.HELPER_SIGS:
            self.sql(f"REVOKE EXECUTE ON FUNCTION public.{sig} FROM PUBLIC; GRANT EXECUTE ON FUNCTION public.{sig} TO {self.coord}")
        for sig in self.HELPER_SIGS:                                         # effective matrix
            self.assertEqual(self.q(f"SELECT has_function_privilege('pinmarket_runtime', 'public.{sig}', 'EXECUTE')"), "f", sig)
            self.assertEqual(self.q(f"SELECT has_function_privilege('{self.coord}', 'public.{sig}', 'EXECUTE')"), "t", sig)
            self.assertEqual(self.q(f"SELECT count(*) FROM pg_proc p, aclexplode(p.proacl) a WHERE p.oid = 'public.{sig}'::regprocedure AND a.grantee = 0"), "0", sig)
        ok = self.as_runtime("SELECT public.pm_proof_create_alias(9201, ' AbC ')")
        self.assertEqual(ok.returncode, 0, ok.stderr)                        # trigger + nested helper ran as the definer
        self.assertEqual(self.q("SELECT normalized_alias <> 'forged' FROM public.catalog_brandalias WHERE id = 9201"), "t")
        self.assertEqual(self.as_runtime("SELECT public.pm_proof_call_helpers()").returncode, 0)   # the other two helpers, through the coordinator
        for direct in ("SELECT public.catalog_normalize_brand_alias_fn('x')", "SELECT public.catalog_category_is_valid_published_leaf_fn(1)",
                       "SELECT * FROM public.catalog_effective_category_attribute(1, 1)"):
            proc = self.as_runtime(direct)
            self.assertNotEqual(proc.returncode, 0, direct)
            self.assertIn("permission denied for function", proc.stderr)
        proc = self.as_runtime("INSERT INTO public.catalog_brandalias (id, namespace, alias, normalized_alias, created_at, brand_id) VALUES (9202, 'p', 'x', 'x', now(), 9001)")
        self.assertIn("permission denied for table catalog_brandalias", proc.stderr)          # the Runtime has no DML in the target design
        # the explicit EXECUTE for the definer owner is necessary: without it the coordinator itself fails
        self.sql(f"REVOKE EXECUTE ON FUNCTION public.catalog_normalize_brand_alias_fn(text) FROM {self.coord}")
        proc = self.as_runtime("SELECT public.pm_proof_create_alias(9203, 'y')")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("permission denied for function catalog_normalize_brand_alias_fn", proc.stderr)


@needs_db
@real_only
class RoutineFinalStateReconciliationTests(DbCase):
    """The 93 routines reconciled one by one on the FINAL (post-install) database: identity, classification, ownership, ACL state, Runtime effective
    EXECUTE and finding status. The committed reconciliation report must equal the live result."""

    def setUp(self):
        super().setUp()
        self.install()

    def test_every_routine_final_state_matches_the_manifest_and_the_report(self):
        rows = final_routine_rows(self.q)
        self.assertEqual(len(rows), 93)
        manifest = {r["signature"]: r for r in _manifest()["runtime_effective"]["routines"]}
        for row in rows:
            cells = [c.strip().strip("`") for c in row.strip("|").split("|")]
            sig, klass, owner, secdef, acl, eff, status = cells[1], cells[2], cells[3], cells[4], cells[5], cells[6], cells[7]
            m = manifest[sig]
            self.assertEqual((klass, owner, secdef == "yes"), (m["class"], m["owner"], m["security_definer"]), sig)
            self.assertEqual(eff == "yes", status == "OPEN finding", sig)
            self.assertEqual(status == "OPEN finding", m["security_open"], sig)
            self.assertEqual(acl.startswith("default"), m["acl"] == "default", sig)
        classes = Counter(r.split("|")[3].strip() for r in rows)
        self.assertEqual(classes, {"attached_trigger_function": 88, "nested_trigger_helper": 3, "orphan_trigger_function": 2})
        attached = [r for r in rows if "| attached_trigger_function |" in r]
        self.assertEqual((len(attached), sum("closed |" in r for r in attached), sum("OPEN finding" in r for r in attached)), (88, 1, 87),
                         "88 attached trigger functions = 1 closed (Installer-managed) + 87 open")
        text = RECONCILIATION_DOC.read_text(encoding="utf-8")
        committed = text[text.index(ROW_BEGIN) + len(ROW_BEGIN):text.index(ROW_END)].strip().splitlines()
        self.assertEqual(committed[2:], rows, "docs/reports/CATALOG_C8_1_ROUTINE_RECONCILIATION_2026-12-08.md must equal the live final state")


@needs_db
class MaintainPrivilegeTests(DbCase):
    """PostgreSQL 17+ MAINTAIN on the in-scope tables: effective access through a direct grant, PUBLIC, an intermediate role, the predefined role pg_maintain,
    and the whole inventory. The verifier reports; it never revokes (every revoke below is the test's own action in a disposable database)."""

    def setUp(self):
        super().setUp()
        self.tables = _manifest()["runtime_effective"]["tables"]
        self.install()
        self.verify()
        for role in ("drift_maint",):
            h.sh(f"DROP ROLE IF EXISTS {role}", check=False)
        self.addCleanup(lambda: (h.sh("DROP OWNED BY drift_maint", self.db, check=False), h.sh("DROP ROLE IF EXISTS drift_maint", check=False),
                                 h.sh("REVOKE pg_maintain FROM pinmarket_runtime", check=False)))

    def cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = installer.main(["--dsn", self.dsn, *argv])
        return rc, out.getvalue(), err.getvalue()

    def security(self, detail=False):
        _, proc = installer.verify(self.dsn, h.PSQL, detail=detail)
        return proc

    def acl_state(self):
        """ACLs, memberships and data that verify must never change."""
        return (_snap(self.db),
                self.q("SELECT md5(string_agg(c.relname || coalesce(c.relacl::text, ''), ',' ORDER BY c.relname)) FROM pg_class c WHERE c.relnamespace = 'public'::regnamespace"),
                self.q("SELECT md5(string_agg(roleid::regrole::text || ':' || member::regrole::text || ':' || coalesce(admin_option::text, ''), ',' ORDER BY roleid, member)) FROM pg_auth_members"),
                self.q("SELECT count(*) FROM public.catalog_category") + "/" + self.q("SELECT count(*) FROM public.catalog_brand"))

    def test_01_baseline_has_no_maintain_and_produces_no_new_finding(self):
        for table in self.tables:
            self.assertEqual(self.q(f"SELECT has_table_privilege('pinmarket_runtime', 'public.{table}', 'MAINTAIN')"), "f", table)
        proc = self.security(detail=True)
        self.assertEqual(proc.security, BASELINE)
        self.assertNotIn("MAINTAIN", proc.stderr)

    def test_02_direct_grant_to_the_runtime_is_a_blocking_finding(self):
        self.sql("GRANT MAINTAIN ON public.catalog_category TO pinmarket_runtime")
        proc = self.security(detail=True)
        self.assertEqual(proc.security, {**BASELINE, "findings": 93, "tables": 1})
        self.assertIn('runtime_effective: FINDING table public.catalog_category: Runtime has effective {MAINTAIN} via {"direct grant to the Runtime role"}', proc.stderr)
        rc, out, _ = self.cli("verify")
        self.assertEqual(rc, installer.EXIT_SECURITY_OPEN)
        self.assertIn("SECURITY STATUS: OPEN / BLOCKING - NO-GO; findings=93 (tables=1, sequences=0, routines=92)", out)
        self.assertNotIn("CLOSED", out)
        err = str(self.expect(installer.EXIT_DRIFT, "VERIFY FAILED", self.verify_strict))
        self.assertIn('runtime_effective: strict finding: table public.catalog_category: Runtime has effective {MAINTAIN}', err)

    def verify_strict(self):
        with mock.patch.dict(os.environ, {"PGOPTIONS": "-c pm.runtime_closure_strict=1"}):
            return installer.verify(dsn=self.dsn, psql=h.PSQL)

    def test_03_public_grant_is_detected(self):
        self.sql("GRANT MAINTAIN ON public.catalog_category TO PUBLIC")
        err = str(self.expect(installer.EXIT_DRIFT, "VERIFY FAILED", self.verify))
        self.assertIn("runtime_effective: table public.catalog_category: Runtime has effective {MAINTAIN} via {PUBLIC}; must be denied", err)
        rc, out, cli_err = self.cli("verify")
        self.assertEqual(rc, installer.EXIT_DRIFT)
        self.assertIn("VERIFY FAILED", cli_err)
        self.assertNotIn("CLOSED", out)

    def test_04_intermediate_role_with_runtime_membership_is_detected(self):
        self.sql("CREATE ROLE drift_maint NOLOGIN; GRANT MAINTAIN ON public.catalog_category TO drift_maint; GRANT drift_maint TO pinmarket_runtime")
        self.assertEqual(self.q("SELECT has_table_privilege('pinmarket_runtime', 'public.catalog_category', 'MAINTAIN')"), "t")
        err = str(self.expect(installer.EXIT_DRIFT, "VERIFY FAILED", self.verify))
        self.assertIn('runtime_effective: table public.catalog_category: Runtime has effective {MAINTAIN} via {"role membership / inheritance"}; must be denied', err)

    def test_05_predefined_role_pg_maintain_covers_the_whole_inventory(self):
        """pg_maintain gives MAINTAIN on every relation with NO ACL entry; the effective check must report every in-scope table."""
        self.sql("GRANT pg_maintain TO pinmarket_runtime")
        err = str(self.expect(installer.EXIT_DRIFT, "VERIFY FAILED", self.verify))
        reported = set(re.findall(r"runtime_effective: table public\.(\w+): Runtime has effective \{MAINTAIN\} via", err))
        self.assertEqual(reported, set(self.tables), "all 49 in-scope tables are covered")
        self.assertEqual(len(reported), 49)

    def test_06_the_whole_inventory_is_covered_for_direct_grants(self):
        self.sql("GRANT MAINTAIN ON " + ", ".join(f"public.{t}" for t in self.tables) + " TO pinmarket_runtime")
        proc = self.security(detail=True)
        self.assertEqual(proc.security, {**BASELINE, "findings": 141, "tables": 49})
        listed = set(re.findall(r"FINDING table public\.(\w+): Runtime has effective \{MAINTAIN\}", proc.stderr))
        self.assertEqual(listed, set(self.tables))
        err = str(self.expect(installer.EXIT_DRIFT, "VERIFY FAILED", self.verify_strict))
        self.assertEqual(len(re.findall(r"strict finding: table public\.\w+: Runtime has effective \{MAINTAIN\}", err)), 49)

    def test_07_revoking_in_the_disposable_database_clears_each_finding(self):
        self.sql("GRANT MAINTAIN ON public.catalog_category TO pinmarket_runtime")                       # direct
        self.assertEqual(self.security().security["tables"], 1)
        self.sql("REVOKE MAINTAIN ON public.catalog_category FROM pinmarket_runtime")
        self.assertEqual(self.security().security, BASELINE)
        self.sql("GRANT MAINTAIN ON public.catalog_category TO PUBLIC")                                  # PUBLIC
        self.expect(installer.EXIT_DRIFT, "VERIFY FAILED", self.verify)
        self.sql("REVOKE MAINTAIN ON public.catalog_category FROM PUBLIC")
        self.assertEqual(self.security().security, BASELINE)
        self.sql("CREATE ROLE drift_maint NOLOGIN; GRANT MAINTAIN ON public.catalog_category TO drift_maint; GRANT drift_maint TO pinmarket_runtime")   # membership
        self.expect(installer.EXIT_DRIFT, "VERIFY FAILED", self.verify)
        self.sql("REVOKE drift_maint FROM pinmarket_runtime")
        self.assertEqual(self.security().security, BASELINE)
        self.sql("GRANT pg_maintain TO pinmarket_runtime")                                               # predefined role
        self.expect(installer.EXIT_DRIFT, "VERIFY FAILED", self.verify)
        self.sql("REVOKE pg_maintain FROM pinmarket_runtime")
        self.assertEqual(self.security().security, BASELINE)

    def test_08_verify_never_changes_acls_memberships_or_data_in_any_mode(self):
        self.sql("GRANT MAINTAIN ON public.catalog_category, public.catalog_brand TO pinmarket_runtime")
        before = self.acl_state()
        for argv in (("verify",), ("verify", "--detail"), ("verify", "--integrity-only")):
            self.cli(*argv)
        with self.assertRaises(installer.InstallerError):
            self.verify_strict()
        self.assertEqual(self.acl_state(), before)
        self.sql("GRANT MAINTAIN ON public.catalog_category TO PUBLIC")                                  # also when verification FAILS
        before = self.acl_state()
        self.cli("verify")
        self.assertEqual(self.acl_state(), before)
        self.assertEqual(self.q("SELECT has_table_privilege('pinmarket_runtime', 'public.catalog_category', 'MAINTAIN')"), "t",
                         "nothing was revoked automatically")

    def test_09_integrity_only_is_still_not_a_security_pass_while_maintain_is_effective(self):
        self.sql("GRANT MAINTAIN ON public.catalog_category TO pinmarket_runtime")
        rc, out, _ = self.cli("verify", "--integrity-only")
        self.assertEqual(rc, installer.EXIT_OK)
        self.assertIn("SECURITY STATUS: NOT EVALUATED", out)
        self.assertIn("not a security pass", out)
        for banned in ("CLOSED", "SECURITY PASS", "SECURITY STATUS: OK"):
            self.assertNotIn(banned, out)
        rc, out, _ = self.cli("verify")                                   # and the default gate still blocks, now with the MAINTAIN finding counted
        self.assertEqual(rc, installer.EXIT_SECURITY_OPEN)
        self.assertIn("findings=93 (tables=1", out)


if __name__ == "__main__":
    unittest.main()
