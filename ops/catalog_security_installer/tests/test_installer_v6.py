"""Installer v6: immutable-v5 predecessor compatibility and fail-closed upgrade tests."""
import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from ops.catalog_security_installer import installer
from ops.catalog_security_installer.migration_bodies import last_definition
from ops.catalog_security_installer.tests import harness as h
from ops.catalog_security_installer.tests.test_installer import DbCase, PKG, needs_db
from ops.catalog_security_installer.tests.test_installer_v5 import V4, V5, V5_PACKAGE, V5Case

V5_ROOT = PKG / "manifest_v5.json"
V6_MANIFEST = PKG / "manifest.json"
V5_GUARD_SHA = "58145e0b8e58a106473751573f3fda655ab22b2d877d60d2186f42d76bea539f"
V6_GUARD_SHA = "d0ca0f3863c9ddfb66f896b6491b343278300fcab350188a101ce2983156e514"
GUARD = "catalog_product_category_assignment_insert_guard_fn"
MIGRATION_0050 = "0050_product_category_assignment_lock_order"


def _leaf_diffs(left, right, path=()):
    if isinstance(left, dict) and isinstance(right, dict):
        out = []
        for key in sorted(set(left) | set(right)):
            if key not in left or key not in right:
                out.append(path + (key,))
            else:
                out.extend(_leaf_diffs(left[key], right[key], path + (key,)))
        return out
    if isinstance(left, list) and isinstance(right, list):
        if len(left) != len(right):
            return [path]
        out = []
        for index, (a, b) in enumerate(zip(left, right)):
            out.extend(_leaf_diffs(a, b, path + (index,)))
        return out
    return [] if left == right else [path]


class V6StaticTests(unittest.TestCase):
    def setUp(self):
        self.v5 = json.loads(V5_ROOT.read_text(encoding="utf-8"))
        self.v6 = json.loads(V6_MANIFEST.read_text(encoding="utf-8"))

    def test_v5_manifest_and_fixture_are_byte_identical_and_pinned(self):
        self.assertEqual(V5_ROOT.read_bytes(), V5.read_bytes())
        self.assertEqual((PKG / "manifest_v4.json").read_bytes(),
                         (V5_PACKAGE / "manifest_v4.json").read_bytes())
        self.assertEqual(self.v5["installer_version"], 5)
        self.assertEqual(self.v6["previous_manifest_sha256"], installer.canonical_sha256(self.v5))
        self.assertEqual(installer.canonical_sha256(self.v5), "4060e6e551e38965a542b3b9ffb04aa739e325aecf56f87b2fa3013431f8ad39")
        for rel, digest in self.v5["files"].items():
            data = (V5_PACKAGE / rel).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), digest, rel)

    def test_v6_builder_manifest_version_and_predecessor_pin(self):
        self.assertEqual(self.v6["installer_version"], 6)
        self.assertEqual(self.v6["previous_manifest_sha256"], installer.canonical_sha256(self.v5))
        manifest, _, _ = installer.load_package(V6_MANIFEST)
        self.assertEqual(manifest["installer_version"], 6)

    def test_v6_has_no_role_or_membership_delta(self):
        self.assertEqual(self.v6["roles"], self.v5["roles"])
        self.assertEqual(self.v6["memberships"], self.v5["memberships"])
        self.assertEqual((PKG / "sql" / "010_roles.sql").read_bytes(),
                         (V5_PACKAGE / "sql" / "010_roles.sql").read_bytes())

    def test_v6_requires_catalog_migration_0050(self):
        self.assertIn({"app": "catalog", "name": MIGRATION_0050}, self.v6["required_migrations"])

    def test_compatibility_overlay_changes_exactly_one_body_hash_leaf(self):
        previous = copy.deepcopy(self.v5)
        entries = [(i, f) for i, f in enumerate(previous["functions"])
                   if f.get("schema") == "public" and f.get("name") == GUARD and f.get("args", "") == ""]
        self.assertEqual(len(entries), 1)
        index, entry = entries[0]
        self.assertEqual(entry["body_sha256"], V5_GUARD_SHA)
        overlay = copy.deepcopy(previous)
        overlay["functions"][index]["body_sha256"] = V6_GUARD_SHA
        self.assertEqual(_leaf_diffs(previous, overlay), [("functions", index, "body_sha256")])

        sql = (PKG / "sql" / "020_objects.sql").read_text(encoding="utf-8")
        self.assertIn("jsonb_set(previous_m", sql)
        self.assertIn("ARRAY['functions', v_index::text, 'body_sha256']", sql)
        self.assertIn(V5_GUARD_SHA, sql)
        self.assertIn(V6_GUARD_SHA, sql)

    def test_predecessor_verification_uses_selected_manifest_allow_list(self):
        sql = (PKG / "sql" / "900_verify.sql").read_text(encoding="utf-8")
        self.assertIn("jsonb_array_elements(coalesce(m -> 'restore_equivalent_constraints'", sql)
        self.assertNotIn("current_setting('pm.manifest')::jsonb -> 'restore_equivalent_constraints'", sql)

    def test_f1_workflow_propagates_failures_from_tee_pipelines(self):
        workflow = (PKG.parents[1] / ".github" / "workflows" / "f1-provisioning-installer.yml").read_text(encoding="utf-8")
        synthetic = workflow.split("name: Installer tests on a synthetic schema", 1)[1].split("- name: Upload logs", 1)[0]
        django = workflow.split("name: Django tests - P3 lock order", 1)[1].split("- name: Project signer", 1)[0]
        adapter = workflow.split("name: Django adapter end-to-end", 1)[1].split("- name: Upload logs", 1)[0]
        self.assertIn("set -o pipefail", synthetic)
        self.assertIn("tee installer-synthetic.log", synthetic)
        self.assertIn("set -o pipefail", django)
        self.assertIn("tee django-tests.log", django)
        self.assertIn("set -o pipefail", adapter)
        self.assertIn("tee django-adapter-e2e.log", adapter)
        self.assertEqual(workflow.count("ops.catalog_security_installer.tests.test_installer_v6"), 2)

    def test_tampered_v5_manifest_is_rejected_before_psql(self):
        with tempfile.TemporaryDirectory() as tmp:
            package = Path(tmp)
            (package / "sql").mkdir()
            for source in (PKG / "sql").glob("*.sql"):
                (package / "sql" / source.name).write_bytes(source.read_bytes())
            (package / "manifest_v5.json").write_bytes(V5_ROOT.read_bytes())
            current = json.loads(V6_MANIFEST.read_text(encoding="utf-8"))
            (package / "manifest.json").write_text(json.dumps(current), encoding="utf-8")
            previous = json.loads((package / "manifest_v5.json").read_text(encoding="utf-8"))
            previous["description"] = previous.get("description", "") + " tampered"
            (package / "manifest_v5.json").write_text(json.dumps(previous), encoding="utf-8")
            with self.assertRaises(installer.InstallerError) as cm:
                installer.install("objects", dsn="dbname=must-not-connect", psql="missing-psql",
                                  manifest_path=package / "manifest.json")
            self.assertIn("does not match the checksum pinned", str(cm.exception))


@needs_db
class V6UpgradeTests(V5Case):
    """Build a real v5 state, apply migration 0050, then exercise the v6 transition."""

    def apply_0050(self, record_migration=True, body_override=None):
        found = last_definition(GUARD)
        if found is None:
            raise AssertionError("current migration definition not found")
        _, head, body = found
        body = body if body_override is None else body_override
        sql = f"CREATE OR REPLACE FUNCTION public.{GUARD}(){head}$v6body${body}$v6body$;"
        self.sql(sql)
        if record_migration:
            self.sql(f"""INSERT INTO public.django_migrations (app, name, applied)
                         SELECT 'catalog', '{MIGRATION_0050}', now()
                         WHERE NOT EXISTS (SELECT 1 FROM public.django_migrations
                                           WHERE app = 'catalog' AND name = '{MIGRATION_0050}')""")

    def prepare_v5(self, history="5"):
        if history == "4,5":
            self.install_v4()
        elif history != "5":
            raise AssertionError(history)
        self.install()
        self.verify()
        self.assertEqual(self.states(), history)
        self.apply_0050()
        self.assertEqual(self.states(), history)

    def install_v6(self, phase="all", manifest_path=V6_MANIFEST):
        return installer.install(phase, dsn=self.dsn, psql=h.PSQL, manifest_path=manifest_path)

    def verify_v6(self, db=None):
        return installer.verify(dsn=h.as_dsn(db or self.db), psql=h.PSQL, manifest_path=V6_MANIFEST)

    def role_snapshot(self):
        return h.q("""SELECT md5(string_agg(x, E'\\n' ORDER BY x)) FROM (
            SELECT 'role:' || rolname || ':' || rolcanlogin::int || ':' || rolsuper::int || ':' || rolcreatedb::int || ':' ||
                   rolcreaterole::int || ':' || rolreplication::int || ':' || rolbypassrls::int || ':' || coalesce(rolconfig::text, '')
              FROM pg_roles WHERE rolname LIKE 'pinmarket\\_%'
            UNION ALL
            SELECT 'member:' || roleid::regrole::text || '<-' || member::regrole::text || ':' ||
                   admin_option::int || ':' || inherit_option::int || ':' || set_option::int
              FROM pg_auth_members
             WHERE roleid::regrole::text LIKE 'pinmarket%' OR member::regrole::text LIKE 'pinmarket%'
            UNION ALL
            SELECT 'setting:' || setrole::regrole::text || ':' || setdatabase::text || ':' || setconfig::text
              FROM pg_db_role_setting WHERE setrole::regrole::text LIKE 'pinmarket%'
        ) AS s(x)""", self.db)

    def data_snapshot(self):
        return h.q("""SELECT md5(
            coalesce((SELECT string_agg(to_jsonb(t)::text, E'\\n' ORDER BY to_jsonb(t)::text) FROM catalog_security.public_keys t), '') || E'\\n' ||
            coalesce((SELECT string_agg(to_jsonb(t)::text, E'\\n' ORDER BY to_jsonb(t)::text) FROM catalog_security.key_audit_log t), '') || E'\\n' ||
            coalesce((SELECT string_agg(to_jsonb(t)::text, E'\\n' ORDER BY to_jsonb(t)::text) FROM catalog_security.command_ledger t), '') || E'\\n' ||
            coalesce((SELECT string_agg(to_jsonb(t)::text, E'\\n' ORDER BY to_jsonb(t)::text) FROM catalog_security.nonce_ledger t), '') || E'\\n' ||
            coalesce((SELECT string_agg(to_jsonb(t)::text, E'\\n' ORDER BY to_jsonb(t)::text) FROM catalog_security.command_outcomes t), '')
        )""", self.db)

    def test_v5_to_v6_from_history_5_preserves_roles_acl_ledgers_and_domain_state(self):
        self.prepare_v5("5")
        self.add_operator_and_key()
        before_roles = self.role_snapshot()
        before_meta = self.snap_nostate()
        before_data = self.data_snapshot()
        before_counts = self.counts()
        before_acl = self.pgsodium_acl()
        v5_sha = installer.load_package(V5)[1]

        # The v5 package must now reject the post-0050 body drift; v6 alone has the narrow exception.
        with self.assertRaises(installer.InstallerError) as cm:
            installer.verify(dsn=self.dsn, psql=h.PSQL, manifest_path=V5)
        self.assertEqual(cm.exception.code, installer.EXIT_DRIFT)
        self.assertIn(GUARD, str(cm.exception))

        self.install_v6("all")
        self.verify_v6()
        self.assertEqual(self.states(), "5,6")
        self.assertEqual(self.q("SELECT manifest_sha256 FROM catalog_security.installer_state WHERE installer_version = 5"), v5_sha)
        self.assertEqual(self.role_snapshot(), before_roles, "v6 roles phase must be a no-op on a v5 estate")
        self.assertEqual(self.snap_nostate(), before_meta)
        self.assertEqual(self.data_snapshot(), before_data)
        self.assertEqual(self.counts(), before_counts)
        self.assertEqual(self.pgsodium_acl(), before_acl)

        after = self.snap()
        self.install_v6("all")
        self.verify_v6()
        self.assertEqual(self.states(), "5,6")
        self.assertEqual(self.snap(), after, "same-version/same-checksum v6 rerun must be verify-only")

    def test_v5_to_v6_from_history_4_5(self):
        self.prepare_v5("4,5")
        before = self.snap_nostate()
        self.install_v6("all")
        self.verify_v6()
        self.assertEqual(self.states(), "4,5,6")
        self.assertEqual(self.snap_nostate(), before)

    def test_missing_migration_0050_fails_closed(self):
        self.prepare_v5("5")
        self.sql(f"DELETE FROM public.django_migrations WHERE app = 'catalog' AND name = '{MIGRATION_0050}'")
        self.apply_0050(record_migration=False)
        before = self.snap()
        with self.assertRaises(installer.InstallerError) as cm:
            self.install_v6("objects")
        self.assertEqual(cm.exception.code, installer.EXIT_PRECONDITION)
        self.assertIn("migration catalog.0050_product_category_assignment_lock_order is not applied", str(cm.exception))
        self.assertEqual(self.states(), "5")
        self.assertEqual(self.snap(), before)

    def test_wrong_migration_0050_function_body_fails_closed(self):
        self.prepare_v5("5")
        found = last_definition(GUARD)
        _, _, body = found
        self.apply_0050(body_override=body + "\n-- unapproved body drift")
        before = self.snap()
        with self.assertRaises(installer.InstallerError) as cm:
            self.install_v6("objects")
        self.assertEqual(cm.exception.code, installer.EXIT_PRECONDITION)
        self.assertIn("guard function identity/body/metadata differs", str(cm.exception))
        self.assertEqual(self.states(), "5")
        self.assertEqual(self.snap(), before)

    def test_changed_function_owner_fails_closed(self):
        self.prepare_v5("5")
        self.sql(f"ALTER FUNCTION public.{GUARD}() OWNER TO pinmarket_initial_history_writer")
        before = self.snap()
        with self.assertRaises(installer.InstallerError) as cm:
            self.install_v6("objects")
        self.assertEqual(cm.exception.code, installer.EXIT_PRECONDITION)
        self.assertIn("guard function identity/body/metadata differs", str(cm.exception))
        self.assertEqual(self.states(), "5")
        self.assertEqual(self.snap(), before)

    def test_unrelated_v5_drift_fails_before_state_append(self):
        self.prepare_v5("5")
        self.sql("GRANT EXECUTE ON FUNCTION catalog_security.find_nonce(uuid) TO pinmarket_runtime")
        before = self.snap()
        with self.assertRaises(installer.InstallerError) as cm:
            self.install_v6("objects")
        self.assertEqual(cm.exception.code, installer.EXIT_DRIFT)
        self.assertIn("VERIFY FAILED", str(cm.exception))
        self.assertIn("find_nonce", str(cm.exception))
        self.assertEqual(self.states(), "5")
        self.assertEqual(self.snap(), before)

    def test_wrong_v5_checksum_fails_closed(self):
        self.prepare_v5("5")
        self.sql("""ALTER TABLE catalog_security.installer_state DISABLE TRIGGER USER;
                    UPDATE catalog_security.installer_state SET manifest_sha256 = repeat('0', 64) WHERE installer_version = 5;
                    ALTER TABLE catalog_security.installer_state ENABLE TRIGGER USER""")
        before = self.snap()
        with self.assertRaises(installer.InstallerError) as cm:
            self.install_v6("objects")
        self.assertEqual(cm.exception.code, installer.EXIT_PRECONDITION)
        self.assertIn("upgrades only the pinned version 5 manifest", str(cm.exception))
        self.assertEqual(self.states(), "5")
        self.assertEqual(self.snap(), before)

    def test_unsupported_v5_history_fails_closed(self):
        self.prepare_v5("5")
        self.sql("""ALTER TABLE catalog_security.installer_state DISABLE TRIGGER USER;
                    INSERT INTO catalog_security.installer_state (installer_version, manifest_sha256)
                    VALUES (4, repeat('0', 64));
                    ALTER TABLE catalog_security.installer_state ENABLE TRIGGER USER""")
        before = self.snap()
        with self.assertRaises(installer.InstallerError) as cm:
            self.install_v6("objects")
        self.assertEqual(cm.exception.code, installer.EXIT_PRECONDITION)
        self.assertIn("supports only fresh install or exact v5 predecessor", str(cm.exception))
        self.assertEqual(self.snap(), before)

    def test_direct_v4_to_v6_is_rejected(self):
        self.install_v4()
        self.apply_0050()
        before = self.snap()
        with self.assertRaises(installer.InstallerError) as cm:
            self.install_v6("objects")
        self.assertEqual(cm.exception.code, installer.EXIT_PRECONDITION)
        self.assertIn("supports only fresh install or exact v5 predecessor", str(cm.exception))
        self.assertEqual(self.states(), "4")
        self.assertEqual(self.snap(), before)

    def test_failure_during_final_v6_verification_rolls_back_state_append(self):
        self.prepare_v5("5")
        before = self.snap()
        with tempfile.TemporaryDirectory() as tmp:
            package = Path(tmp)
            (package / "sql").mkdir()
            for source in (PKG / "sql").glob("*.sql"):
                (package / "sql" / source.name).write_bytes(source.read_bytes())
            (package / "manifest_v5.json").write_bytes(V5_ROOT.read_bytes())
            manifest = json.loads(V6_MANIFEST.read_text(encoding="utf-8"))
            table = next(t for t in manifest["table_defs"] if t.get("constraints"))
            table["constraints"][0]["def"] = "CHECK (false)"
            manifest_path = package / "manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(installer.InstallerError) as cm:
                installer.install("objects", dsn=self.dsn, psql=h.PSQL, manifest_path=manifest_path)
            self.assertEqual(cm.exception.code, installer.EXIT_DRIFT)
            self.assertIn("VERIFY FAILED", str(cm.exception))
        self.assertEqual(self.states(), "5")
        self.assertEqual(self.snap(), before)


@needs_db
class FreshV6InstallTests(DbCase):
    def test_fresh_v6_install_does_not_use_predecessor_overlay(self):
        installer.install("all", dsn=self.dsn, psql=h.PSQL, manifest_path=V6_MANIFEST)
        installer.verify(dsn=self.dsn, psql=h.PSQL, manifest_path=V6_MANIFEST)
        self.assertEqual(h.q("SELECT string_agg(installer_version::text, ',' ORDER BY id) FROM catalog_security.installer_state", self.db), "6")
        self.assertEqual(h.q("SELECT manifest_sha256 FROM catalog_security.installer_state WHERE installer_version = 6", self.db),
                         installer.load_package(V6_MANIFEST)[1])
        before = h.q("SELECT count(*) || ':' || min(manifest_sha256) || ':' || max(manifest_sha256) FROM catalog_security.installer_state", self.db)
        installer.install("all", dsn=self.dsn, psql=h.PSQL, manifest_path=V6_MANIFEST)
        installer.verify(dsn=self.dsn, psql=h.PSQL, manifest_path=V6_MANIFEST)
        after = h.q("SELECT count(*) || ':' || min(manifest_sha256) || ':' || max(manifest_sha256) FROM catalog_security.installer_state", self.db)
        self.assertEqual(after, before, "fresh v6 same-version rerun must be verify-only")
