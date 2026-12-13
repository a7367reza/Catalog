-- PinMarket catalog_security Installer v2 -- full drift verification.
-- READ-ONLY by construction: this file contains only SELECT/set_config and a
-- DO block that never writes.  `verify` additionally runs it inside
-- `SET TRANSACTION READ ONLY`.  There is NO repair path: any deviation raises
-- "VERIFY FAILED" listing EVERY violation found.
SELECT set_config('pm.manifest', :'manifest', false) AS pm_ignored \gset
SELECT set_config('pm.manifest_sha', :'manifest_sha', false) AS pm_ignored \gset

-- `install` may point this file at the PINNED PREVIOUS manifest (pm.verify_manifest) to verify the installed
-- state before an upgrade, or skip it (pm.verify_skip = '1'); a standalone `verify` uses the package manifest.
DO $verify$
DECLARE
    m jsonb := coalesce(nullif(current_setting('pm.verify_manifest', true), ''), current_setting('pm.manifest'))::jsonb;
    v_expected_sha text := coalesce(nullif(current_setting('pm.verify_manifest_sha', true), ''), current_setting('pm.manifest_sha'));
    v text[] := ARRAY[]::text[];
    r record;
    j jsonb;
    k jsonb;
    t jsonb;
    rid oid;
    n int;
    got text;
    exp text;
    got_a text[];
    exp_a text[];
    v_db_oid oid := (SELECT oid FROM pg_database WHERE datname = current_database());
    v_dbowner text := (SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname = current_database());
    v_sig text;
    v_state_version int;
    v_state_sha text;
    nm_verifier text := m #>> '{names,verifier}';
    ce jsonb;
    ca jsonb;
    k2 jsonb;
    v_accepted text[] := ARRAY[]::text[];
    ea jsonb;
    fc jsonb;
    fr record;
    v_c text[] := ARRAY[]::text[];
BEGIN
    IF coalesce(current_setting('pm.verify_skip', true), '0') = '1' THEN
        RETURN;
    END IF;
    -- deterministic, schema-qualified pg_describe_object() output
    PERFORM set_config('search_path', 'pg_catalog', true);
    ---------------------------------------------------------------- roles
    FOR j IN SELECT jsonb_array_elements(m -> 'roles') LOOP
        SELECT * INTO r FROM pg_roles WHERE rolname = j ->> 'name';
        IF NOT FOUND THEN
            IF NOT coalesce((j ->> 'optional')::boolean, false) THEN
                v := v || format('role %s: missing', j ->> 'name');
            END IF;
        ELSE
            IF r.rolsuper OR r.rolcreatedb OR r.rolcreaterole OR r.rolreplication OR r.rolbypassrls THEN
                v := v || format('role %s: privileged attribute set (super=%s createdb=%s createrole=%s replication=%s bypassrls=%s)',
                                 r.rolname, r.rolsuper, r.rolcreatedb, r.rolcreaterole, r.rolreplication, r.rolbypassrls);
            END IF;
            IF r.rolcanlogin IS DISTINCT FROM (j ->> 'login')::boolean THEN
                v := v || format('role %s: login expected %s got %s', r.rolname, j ->> 'login', r.rolcanlogin);
            END IF;
        END IF;
    END LOOP;
    FOR r IN SELECT rolname FROM pg_roles WHERE rolname LIKE 'pinmarket\_%' LOOP
        IF NOT EXISTS (SELECT 1 FROM jsonb_array_elements(m -> 'roles') e WHERE e ->> 'name' = r.rolname)
           AND r.rolname <> ALL (string_to_array(coalesce(current_setting('pm.verify_new_roles', true), ''), ',')) THEN
            v := v || format('role %s: unexpected pinmarket_* role', r.rolname);
        END IF;
    END LOOP;

    ---------------------------------------------------- role configuration
    FOR j IN SELECT jsonb_array_elements(m -> 'roles') LOOP
        FOR r IN SELECT s.setdatabase, s.setconfig FROM pg_db_role_setting s JOIN pg_roles ro ON ro.oid = s.setrole
                  WHERE ro.rolname = j ->> 'name' LOOP
            SELECT coalesce(array_agg(c ORDER BY c COLLATE "C"), ARRAY[]::text[]) INTO got_a FROM unnest(r.setconfig) c;
            SELECT coalesce(array_agg(c ORDER BY c COLLATE "C"), ARRAY[]::text[]) INTO exp_a FROM jsonb_array_elements_text(j -> 'config') c;
            IF r.setdatabase <> 0 OR got_a IS DISTINCT FROM exp_a THEN
                v := v || format('role %s: role-level configuration (database oid %s) expected %s got %s', j ->> 'name', r.setdatabase, exp_a, got_a);
            END IF;
        END LOOP;
        IF jsonb_array_length(j -> 'config') > 0 AND EXISTS (SELECT 1 FROM pg_roles WHERE rolname = j ->> 'name')
           AND NOT EXISTS (SELECT 1 FROM pg_db_role_setting s JOIN pg_roles ro ON ro.oid = s.setrole
                            WHERE ro.rolname = j ->> 'name' AND s.setdatabase = 0) THEN
            v := v || format('role %s: expected role-level configuration is missing', j ->> 'name');
        END IF;
    END LOOP;

    ------------------------------------------------------------ event triggers
    FOR r IN SELECT evtname::text AS name, evtevent::text AS event, evtenabled::text AS enabled FROM pg_event_trigger
              WHERE evtname NOT IN (SELECT jsonb_array_elements_text(m -> 'event_triggers'))
                AND evtname <> ALL (string_to_array(coalesce(current_setting('pm.verify_extra_event_triggers', true), ''), ',')) LOOP
        v := v || format('event trigger %s (event %s, enabled %s): not approved by the manifest', r.name, r.event, r.enabled);
    END LOOP;

    ---------------------------------------------------------- memberships
    FOR r IN
        SELECT gr.rolname AS role, mr.rolname AS member, am.admin_option AS a, am.inherit_option AS i, am.set_option AS s
          FROM pg_auth_members am
          JOIN pg_roles gr ON gr.oid = am.roleid
          JOIN pg_roles mr ON mr.oid = am.member
         WHERE gr.rolname LIKE 'pinmarket\_%' OR mr.rolname LIKE 'pinmarket\_%'
    LOOP
        IF NOT EXISTS (SELECT 1 FROM jsonb_array_elements(m -> 'memberships') e
                        WHERE e ->> 'role' = r.role AND e ->> 'member' = r.member
                          AND (e ->> 'admin')::boolean = r.a AND (e ->> 'inherit')::boolean = r.i
                          AND (e ->> 'set')::boolean = r.s) THEN
            v := v || format('membership %s -> %s (admin=%s inherit=%s set=%s): not in the closed membership set',
                             r.role, r.member, r.a, r.i, r.s);
        END IF;
    END LOOP;
    FOR j IN SELECT jsonb_array_elements(m -> 'memberships') LOOP
        IF (j ->> 'required')::boolean AND NOT EXISTS (
            SELECT 1 FROM pg_auth_members am
              JOIN pg_roles gr ON gr.oid = am.roleid JOIN pg_roles mr ON mr.oid = am.member
             WHERE gr.rolname = j ->> 'role' AND mr.rolname = j ->> 'member') THEN
            v := v || format('membership %s -> %s: required but missing', j ->> 'role', j ->> 'member');
        END IF;
    END LOOP;

    ----------------------------------------------------- schema + objects
    SELECT pg_get_userbyid(nspowner) AS owner INTO r FROM pg_namespace WHERE nspname = 'catalog_security';
    IF NOT FOUND THEN
        v := v || 'schema catalog_security: missing'::text;
    ELSE
        IF r.owner IS DISTINCT FROM coalesce(m #>> '{schema,owner}', nm_verifier) THEN
            v := v || format('schema catalog_security: owner expected %s got %s', coalesce(m #>> '{schema,owner}', nm_verifier), r.owner);
        END IF;
        exp := coalesce((SELECT string_agg(x, ',' ORDER BY x COLLATE "C") FROM jsonb_array_elements_text(m #> '{schema,acl}') x), 'NULL');
        SELECT string_agg(a::text, ',' ORDER BY a::text COLLATE "C") INTO got
          FROM unnest((SELECT nspacl FROM pg_namespace WHERE nspname = 'catalog_security')) a;
        IF coalesce(got, 'NULL') IS DISTINCT FROM exp THEN
            v := v || format('schema catalog_security: ACL expected {%s} got {%s}', exp, coalesce(got, 'NULL'));
        END IF;
    END IF;
    -- exact set of relations (tables, sequences, indexes) in catalog_security
    SELECT coalesce(array_agg(c.relname ORDER BY c.relname COLLATE "C"), ARRAY[]::text[]) INTO got_a
      FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = 'catalog_security';
    SELECT coalesce(array_agg(x ORDER BY x COLLATE "C"), ARRAY[]::text[]) INTO exp_a
      FROM jsonb_array_elements_text(m #> '{schema,relations}') x;
    IF got_a IS DISTINCT FROM exp_a THEN
        v := v || format('schema catalog_security: relations expected %s got %s', exp_a, got_a);
    END IF;
    FOR j IN SELECT jsonb_array_elements(m #> '{schema,table_acls}') LOOP
        SELECT pg_get_userbyid(c.relowner) AS owner,
               (SELECT coalesce(string_agg(a::text, ',' ORDER BY a::text COLLATE "C"), 'NULL') FROM unnest(c.relacl) a) AS acl
          INTO r FROM pg_class c WHERE c.oid = to_regclass(j ->> 'name');
        IF NOT FOUND OR r.owner IS NULL THEN
            v := v || format('table %s: missing', j ->> 'name');
        ELSE
            IF r.owner <> coalesce(j ->> 'owner', nm_verifier) THEN
                v := v || format('table %s: owner expected %s got %s', j ->> 'name', coalesce(j ->> 'owner', nm_verifier), r.owner);
            END IF;
            IF coalesce(r.acl, 'NULL') <> coalesce((SELECT string_agg(x, ',' ORDER BY x COLLATE "C") FROM jsonb_array_elements_text(j -> 'acl') x), 'NULL') THEN
                v := v || format('table %s: ACL drift (got %s)', j ->> 'name', coalesce(r.acl, 'NULL'));
            END IF;
        END IF;
    END LOOP;
    -- exact set of functions in catalog_security
    SELECT coalesce(array_agg(p.proname ORDER BY p.proname COLLATE "C"), ARRAY[]::text[]) INTO got_a
      FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace WHERE n.nspname = 'catalog_security';
    SELECT coalesce(array_agg(f ->> 'name' ORDER BY f ->> 'name' COLLATE "C"), ARRAY[]::text[]) INTO exp_a
      FROM jsonb_array_elements(m -> 'functions') f WHERE f ->> 'schema' = 'catalog_security';
    IF got_a IS DISTINCT FROM exp_a THEN
        v := v || format('schema catalog_security: functions expected %s got %s', exp_a, got_a);
    END IF;

    ------------------------------------------------- public schema / tables
    FOR r IN
        SELECT ro.rolname FROM pg_roles ro
         WHERE NOT ro.rolsuper AND ro.rolname !~ '^pg_' AND ro.rolname <> v_dbowner
           AND has_schema_privilege(ro.oid, 'public', 'CREATE')
    LOOP
        v := v || format('schema public: role %s has CREATE (search_path shadowing risk)', r.rolname);
    END LOOP;
    FOR j IN SELECT jsonb_array_elements(m -> 'domain_tables') LOOP
        IF to_regclass('public.' || (j ->> 'name')) IS NULL THEN
            v := v || format('table public.%s: missing', j ->> 'name');
        ELSE
            SELECT pg_get_userbyid(relowner) INTO got FROM pg_class WHERE oid = to_regclass('public.' || (j ->> 'name'));
            IF got <> m #>> '{names,owner}' AND NOT coalesce((j ->> 'no_owner_check')::boolean, false) THEN
                v := v || format('table public.%s: owner expected %s got %s', j ->> 'name', m #>> '{names,owner}', got);
            END IF;
            FOR v_sig IN SELECT jsonb_array_elements_text(coalesce(j -> 'columns', '[]'::jsonb)) LOOP
                IF NOT EXISTS (SELECT 1 FROM pg_attribute WHERE attrelid = to_regclass('public.' || (j ->> 'name')) AND attname = v_sig
                                  AND attnum > 0 AND NOT attisdropped) THEN
                    v := v || format('table public.%s: required column %s is missing', j ->> 'name', v_sig);
                END IF;
            END LOOP;
        END IF;
    END LOOP;

    ------------------------------------------------------------ functions
    FOR j IN SELECT jsonb_array_elements(m -> 'functions') LOOP
        v_sig := format('%s.%s', j ->> 'schema', j ->> 'name');
        SELECT count(*) INTO n FROM pg_proc p JOIN pg_namespace ns ON ns.oid = p.pronamespace
         WHERE ns.nspname = j ->> 'schema' AND p.proname = j ->> 'name';
        IF n <> 1 THEN
            v := v || format('function %s: expected exactly 1 definition, found %s', v_sig, n);
            CONTINUE;
        END IF;
        SELECT p.oid AS oid, pg_get_userbyid(p.proowner) AS owner, p.prosecdef AS secdef,
               coalesce(to_jsonb(p.proconfig), '[]'::jsonb) AS config,
               (SELECT coalesce(array_agg(a::text ORDER BY a::text COLLATE "C"), ARRAY[]::text[]) FROM unnest(p.proacl) a) AS acl,
               l.lanname AS lang, pg_get_function_identity_arguments(p.oid) AS args,
               pg_get_function_result(p.oid) AS result,
               encode(sha256(convert_to(p.prosrc, 'UTF8')), 'hex') AS body,
               p.provolatile::text AS vol, p.proisstrict AS is_strict
          INTO r
          FROM pg_proc p JOIN pg_namespace ns ON ns.oid = p.pronamespace JOIN pg_language l ON l.oid = p.prolang
         WHERE ns.nspname = j ->> 'schema' AND p.proname = j ->> 'name';
        IF r.owner <> j ->> 'owner' THEN
            v := v || format('function %s: owner expected %s got %s', v_sig, j ->> 'owner', r.owner);
        END IF;
        IF r.secdef IS DISTINCT FROM (j ->> 'security_definer')::boolean THEN
            v := v || format('function %s: SECURITY DEFINER expected %s got %s', v_sig, j ->> 'security_definer', r.secdef);
        END IF;
        IF r.config IS DISTINCT FROM (j -> 'config') THEN
            v := v || format('function %s: proconfig (search_path) expected %s got %s', v_sig, j -> 'config', r.config);
        END IF;
        SELECT coalesce(array_agg(x ORDER BY x COLLATE "C"), ARRAY[]::text[]) INTO exp_a FROM jsonb_array_elements_text(j -> 'acl') x;
        IF r.acl IS DISTINCT FROM exp_a THEN
            v := v || format('function %s: ACL expected %s got %s', v_sig, exp_a, r.acl);
        END IF;
        IF r.lang <> j ->> 'language' OR r.args <> j ->> 'args' OR r.result <> j ->> 'returns' THEN
            v := v || format('function %s: signature/language drift (lang=%s args=%s returns=%s)', v_sig, r.lang, r.args, r.result);
        END IF;
        IF (j ? 'volatility' AND r.vol IS DISTINCT FROM j ->> 'volatility')
           OR (j ? 'strict' AND r.is_strict IS DISTINCT FROM (j ->> 'strict')::boolean) THEN
            v := v || format('function %s: volatility/strictness drift (volatility=%s strict=%s)', v_sig, r.vol, r.is_strict);
        END IF;
        IF r.body <> j ->> 'body_sha256' THEN
            v := v || format('function %s: body hash expected %s got %s', v_sig, j ->> 'body_sha256', r.body);
        END IF;
    END LOOP;

    ---------------------------------------------- table structure (columns, constraints, indexes)
    FOR j IN SELECT jsonb_array_elements(coalesce(m -> 'table_defs', '[]'::jsonb)) LOOP
        rid := to_regclass(j ->> 'name');
        IF rid IS NULL THEN
            v := v || format('table %s: missing (structure check)', j ->> 'name');
            CONTINUE;
        END IF;
        k := (SELECT coalesce(jsonb_agg(jsonb_build_object(
                    'name', a.attname::text, 'type', format_type(a.atttypid, a.atttypmod), 'notnull', a.attnotnull,
                    'default', pg_get_expr(d.adbin, d.adrelid), 'identity', a.attidentity::text, 'generated', a.attgenerated::text)
                    ORDER BY a.attname::text COLLATE "C"), '[]'::jsonb)
                FROM pg_attribute a LEFT JOIN pg_attrdef d ON d.adrelid = a.attrelid AND d.adnum = a.attnum
               WHERE a.attrelid = rid AND a.attnum > 0 AND NOT a.attisdropped);
        IF k IS DISTINCT FROM (j -> 'columns') THEN
            v := v || format('table %s: column definitions drift expected %s got %s', j ->> 'name', j -> 'columns', k);
        END IF;
        k := (SELECT coalesce(jsonb_agg(jsonb_build_object('name', c.conname::text, 'type', c.contype::text, 'def', pg_get_constraintdef(c.oid))
                    ORDER BY c.conname::text COLLATE "C"), '[]'::jsonb)
                FROM pg_constraint c WHERE c.conrelid = rid AND c.contype IN ('p', 'u', 'c', 'f'));
        -- v5 (F-B): the ONLY tolerated difference is an exact, versioned, reviewed alternative deparsing (pg_restore re-parenthesises nested AND).
        -- A constraint is accepted only if: same name, type 'c', its actual definition is literally listed as equivalent for that (table, name),
        -- and the canonical definition of the allow-list entry is literally the one this manifest expects.  Anything else stays drift.
        k2 := '[]'::jsonb;
        FOR ce IN SELECT x FROM jsonb_array_elements(k) x LOOP
            ca := (SELECT a FROM jsonb_array_elements(coalesce(m -> 'restore_equivalent_constraints', '[]'::jsonb)) a
                    WHERE a ->> 'table' = j ->> 'name' AND a ->> 'name' = ce ->> 'name' AND ce ->> 'type' = 'c'
                      AND ce ->> 'def' <> a ->> 'def' AND (a -> 'equivalent_defs') ? (ce ->> 'def')
                      AND EXISTS (SELECT 1 FROM jsonb_array_elements(j -> 'constraints') x2 WHERE x2 ->> 'name' = ce ->> 'name' AND x2 ->> 'def' = a ->> 'def')
                    LIMIT 1);
            IF ca IS NOT NULL THEN
                v_accepted := v_accepted || format('%s.%s', j ->> 'name', ce ->> 'name');
                ce := jsonb_set(ce, '{def}', to_jsonb(ca ->> 'def'));
            END IF;
            k2 := k2 || jsonb_build_array(ce);
        END LOOP;
        IF k2 IS DISTINCT FROM (j -> 'constraints') THEN
            v := v || format('table %s: constraint definitions drift expected %s got %s', j ->> 'name', j -> 'constraints', k);
        END IF;
        k := (SELECT coalesce(jsonb_agg(jsonb_build_object('name', ic.relname::text, 'def', pg_get_indexdef(i.indexrelid))
                    ORDER BY ic.relname::text COLLATE "C"), '[]'::jsonb)
                FROM pg_index i JOIN pg_class ic ON ic.oid = i.indexrelid
               WHERE i.indrelid = rid AND NOT EXISTS (SELECT 1 FROM pg_constraint c WHERE c.conindid = i.indexrelid));
        IF k IS DISTINCT FROM (j -> 'indexes') THEN
            v := v || format('table %s: index definitions drift expected %s got %s', j ->> 'name', j -> 'indexes', k);
        END IF;
        IF EXISTS (SELECT 1 FROM pg_class c WHERE c.oid = rid AND (c.relrowsecurity OR c.relforcerowsecurity OR c.relkind <> 'r' OR c.relispartition)) THEN
            v := v || format('table %s: unexpected row-level security / kind / partitioning', j ->> 'name');
        END IF;
    END LOOP;

    ------------------------------------------------------------- triggers
    FOR t IN SELECT jsonb_array_elements(m -> 'triggers') LOOP
        IF to_regclass(t ->> 'table') IS NULL THEN
            v := v || format('triggers on %s: table missing', t ->> 'table');
            CONTINUE;
        END IF;
        FOR r IN
            SELECT tg.tgname::text AS name,
                   jsonb_build_object(
                       'function', pn.nspname || '.' || pp.proname,
                       'type', tg.tgtype::int,
                       'enabled', tg.tgenabled::text,
                       'columns', coalesce((SELECT jsonb_agg(a.attname ORDER BY k.ord)
                                              FROM unnest(tg.tgattr::int2[]) WITH ORDINALITY k(attnum, ord)
                                              JOIN pg_attribute a ON a.attrelid = tg.tgrelid AND a.attnum = k.attnum), '[]'::jsonb),
                       'args', tg.tgnargs::int,
                       'deferrable', tg.tgdeferrable, 'initdeferred', tg.tginitdeferred) AS def
              FROM pg_trigger tg
              JOIN pg_proc pp ON pp.oid = tg.tgfoid
              JOIN pg_namespace pn ON pn.oid = pp.pronamespace
             WHERE tg.tgrelid = to_regclass(t ->> 'table') AND NOT tg.tgisinternal
        LOOP
            k := (SELECT e FROM jsonb_array_elements(t -> 'expected') e WHERE e ->> 'name' = r.name);
            IF k IS NULL THEN
                v := v || format('trigger %s on %s: unexpected trigger', r.name, t ->> 'table');
            ELSIF (k - 'name') IS DISTINCT FROM (r.def - CASE WHEN k ? 'deferrable' THEN ARRAY[]::text[] ELSE ARRAY['deferrable', 'initdeferred'] END) THEN
                v := v || format('trigger %s on %s: definition drift expected %s got %s', r.name, t ->> 'table', (k - 'name'),
                                 (r.def - CASE WHEN k ? 'deferrable' THEN ARRAY[]::text[] ELSE ARRAY['deferrable', 'initdeferred'] END));
            END IF;
        END LOOP;
        FOR k IN SELECT jsonb_array_elements(t -> 'expected') LOOP
            IF NOT EXISTS (SELECT 1 FROM pg_trigger tg WHERE tg.tgrelid = to_regclass(t ->> 'table')
                              AND NOT tg.tgisinternal AND tg.tgname = k ->> 'name') THEN
                v := v || format('trigger %s on %s: missing', k ->> 'name', t ->> 'table');
            END IF;
        END LOOP;
    END LOOP;

    ------------------------------------- ownership and exact privilege census
    FOR j IN SELECT jsonb_array_elements(m -> 'role_state') LOOP
        SELECT oid INTO rid FROM pg_roles WHERE rolname = j ->> 'role';
        CONTINUE WHEN rid IS NULL;
        -- objects owned in this database (shared-dependency records)
        SELECT coalesce(array_agg(d ORDER BY d COLLATE "C"), ARRAY[]::text[]) INTO got_a FROM (
            SELECT pg_describe_object(classid, objid, objsubid) AS d
              FROM pg_shdepend
             WHERE dbid = v_db_oid AND refclassid = 'pg_authid'::regclass AND refobjid = rid AND deptype = 'o') s;
        SELECT coalesce(array_agg(x ORDER BY x COLLATE "C"), ARRAY[]::text[]) INTO exp_a FROM jsonb_array_elements_text(j -> 'owned') x;
        IF got_a IS DISTINCT FROM exp_a THEN
            v := v || format('role %s: owned objects expected %s got %s', j ->> 'role', exp_a, got_a);
        END IF;
        -- explicit (non-owner) privileges granted to the role, across all object kinds
        SELECT coalesce(array_agg(x ORDER BY x COLLATE "C"), ARRAY[]::text[]) INTO got_a FROM (
            SELECT format('%s %s.%s:%s', CASE c.relkind WHEN 'S' THEN 'sequence' ELSE 'table' END, n.nspname, c.relname, a.privilege_type) AS x
              FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace, aclexplode(c.relacl) a
             WHERE a.grantee = rid AND a.grantee <> c.relowner AND n.nspname NOT IN ('pg_catalog', 'information_schema', 'pg_toast')
            UNION ALL
            SELECT format('column %s.%s.%s:%s', n.nspname, c.relname, att.attname, a.privilege_type)
              FROM pg_attribute att JOIN pg_class c ON c.oid = att.attrelid JOIN pg_namespace n ON n.oid = c.relnamespace,
                   aclexplode(att.attacl) a
             WHERE a.grantee = rid AND n.nspname NOT IN ('pg_catalog', 'information_schema', 'pg_toast')
            UNION ALL
            SELECT format('schema %s:%s', ns.nspname, a.privilege_type)
              FROM pg_namespace ns, aclexplode(ns.nspacl) a
             WHERE a.grantee = rid AND a.grantee <> ns.nspowner AND ns.nspname NOT IN ('pg_catalog', 'information_schema', 'pg_toast')
            UNION ALL
            SELECT format('function %s.%s(%s):%s', ns.nspname, p.proname, CASE WHEN ns.nspname = 'pgsodium' THEN oidvectortypes(p.proargtypes) ELSE pg_get_function_identity_arguments(p.oid) END, a.privilege_type)
              FROM pg_proc p JOIN pg_namespace ns ON ns.oid = p.pronamespace, aclexplode(p.proacl) a
             WHERE a.grantee = rid AND a.grantee <> p.proowner AND ns.nspname NOT IN ('pg_catalog', 'information_schema')
            UNION ALL
            SELECT format('database %s:%s', d.datname, a.privilege_type)
              FROM pg_database d, aclexplode(d.datacl) a
             WHERE a.grantee = rid AND a.grantee <> d.datdba AND d.datname = current_database()
        ) s;
        IF j ? 'privileges' THEN
            SELECT coalesce(array_agg(x ORDER BY x COLLATE "C"), ARRAY[]::text[]) INTO exp_a FROM jsonb_array_elements_text(j -> 'privileges') x;
            IF got_a IS DISTINCT FROM exp_a THEN
                v := v || format('role %s: privileges expected %s got %s', j ->> 'role', exp_a, got_a);
            END IF;
        END IF;
        -- required effective privileges (e.g. the Runtime's single entry point)
        IF j ? 'required' THEN
            FOR v_sig IN SELECT jsonb_array_elements_text(j -> 'required') LOOP
                IF v_sig LIKE 'schema %:USAGE' THEN
                    IF to_regnamespace(regexp_replace(v_sig, '^schema (.*):USAGE$', '\1')) IS NULL
                       OR NOT has_schema_privilege(rid, regexp_replace(v_sig, '^schema (.*):USAGE$', '\1'), 'USAGE') THEN
                        v := v || format('role %s: required %s is missing', j ->> 'role', v_sig);
                    END IF;
                ELSIF v_sig LIKE 'function %:EXECUTE' THEN
                    IF NOT (v_sig = ANY (got_a)) THEN
                        v := v || format('role %s: required %s is missing', j ->> 'role', v_sig);
                    END IF;
                ELSE
                    v := v || format('role %s: unknown required kind %s in manifest', j ->> 'role', v_sig);
                END IF;
            END LOOP;
        END IF;
        -- negative effective-privilege checks (membership / PUBLIC aware)
        IF j ? 'denied' THEN
            FOR k IN SELECT jsonb_array_elements(j -> 'denied') LOOP
                got := NULL;
                CASE k ->> 'kind'
                    WHEN 'schema' THEN
                        IF to_regnamespace(k ->> 'object') IS NOT NULL AND has_schema_privilege(rid, k ->> 'object', k ->> 'privilege') THEN got := 'schema'; END IF;
                    WHEN 'table' THEN
                        IF to_regclass(k ->> 'object') IS NOT NULL AND has_table_privilege(rid, k ->> 'object', k ->> 'privilege') THEN got := 'table'; END IF;
                    WHEN 'function' THEN
                        IF to_regprocedure(k ->> 'object') IS NOT NULL AND has_function_privilege(rid, k ->> 'object', k ->> 'privilege') THEN got := 'function'; END IF;
                    ELSE
                        v := v || format('role %s: unknown denied-kind %s in manifest', j ->> 'role', k ->> 'kind');
                END CASE;
                IF got IS NOT NULL THEN
                    v := v || format('role %s: effective %s privilege %s on %s must be denied', j ->> 'role', got, k ->> 'privilege', k ->> 'object');
                END IF;
            END LOOP;
        END IF;
    END LOOP;

    -- PUBLIC: schema / table / function ACLs are compared exactly above; the
    -- effective `denied` checks (has_*_privilege) also account for PUBLIC grants.

    ------------------------------------------------ v6 (C8.1): complete effective Runtime closure (Catalog + Measurement)
    -- Closed inventory of the in-scope tables, identity sequences and routines; EFFECTIVE Runtime privileges (PUBLIC, role
    -- membership and column-level grants included); unexpected ACL grantees; default-ACL drift.  READ-ONLY: only has_*_privilege()
    -- and catalog reads; every deviation is REPORTED here and NEVER repaired.  Missing / unexpected / ambiguous objects fail closed.
    IF m ? 'runtime_effective' THEN
        DECLARE
            re jsonb := m -> 'runtime_effective';
            re_role text := m -> 'runtime_effective' ->> 'role';
            re_owner text := m -> 'runtime_effective' ->> 'owner';
            re_rid oid;
            re_ns oid;
            re_pfx text[];
            re_known text[];
            re_tabs text[];
            re_seqs text[];
            re_rtns text[];
            re_act text[];
            re_diff text[];
            re_privs text[];
            re_srcs text[];
            re_pl jsonb;
            re_list text[];
            re_kind text;
            re_exc jsonb;
            re_acl_a text[];
            re_acl_b text[];
            rc record;
            rp text;
            rx text;
            rb boolean;
            re_sec_r int := 0;
            re_sec text[] := ARRAY[]::text[];
            re_detail boolean := coalesce(nullif(current_setting('pm.verify_detail', true), ''), '0') = '1';
            re_strict boolean := coalesce(nullif(current_setting('pm.runtime_closure_strict', true), ''), '0') = '1';
            re_expl boolean;
            re_sec_t int := 0;
            re_sec_s int := 0;
            re_gap_cls text[] := ARRAY[]::text[];
        BEGIN
            re_rid := (SELECT oid FROM pg_roles WHERE rolname = re_role);
            re_ns := to_regnamespace(re ->> 'schema')::oid;
            IF re_rid IS NULL OR re_ns IS NULL THEN
                v := v || format('runtime_effective: role %s or schema %s is missing', re_role, re ->> 'schema');
            ELSE
                re_pfx := ARRAY(SELECT jsonb_array_elements_text(re -> 'prefixes'));
                re_known := ARRAY(SELECT x2 ->> 'name' FROM jsonb_array_elements(m -> 'roles') x2);
                SELECT coalesce(array_agg(x ORDER BY x COLLATE "C"), ARRAY[]::text[]) INTO re_tabs FROM jsonb_array_elements_text(re -> 'tables') x;
                SELECT coalesce(array_agg(x ORDER BY x COLLATE "C"), ARRAY[]::text[]) INTO re_seqs FROM jsonb_array_elements_text(re -> 'sequences') x;
                SELECT coalesce(array_agg(x2 ->> 'signature' ORDER BY (x2 ->> 'signature') COLLATE "C"), ARRAY[]::text[]) INTO re_rtns FROM jsonb_array_elements(re -> 'routines') x2;
                -- the manifest inventory must be self-consistent and unambiguous
                IF coalesce(array_length(re_tabs, 1), 0) <> (re -> 'counts' ->> 'tables')::int
                   OR coalesce(array_length(re_seqs, 1), 0) <> (re -> 'counts' ->> 'sequences')::int
                   OR coalesce(array_length(re_rtns, 1), 0) <> (re -> 'counts' ->> 'routines')::int
                   OR (SELECT count(DISTINCT x) FROM unnest(re_tabs) x) <> coalesce(array_length(re_tabs, 1), 0)
                   OR (SELECT count(DISTINCT x) FROM unnest(re_seqs) x) <> coalesce(array_length(re_seqs, 1), 0)
                   OR (SELECT count(DISTINCT x) FROM unnest(re_rtns) x) <> coalesce(array_length(re_rtns, 1), 0) THEN
                    v := v || 'runtime_effective: the manifest inventory is inconsistent or ambiguous (counts / duplicates)'::text;
                END IF;

                -- 1. complete scope enumeration: missing and unexpected tables / sequences / routines
                SELECT coalesce(array_agg(c.relname::text ORDER BY c.relname::text COLLATE "C"), ARRAY[]::text[]) INTO re_act
                  FROM pg_class c WHERE c.relnamespace = re_ns AND c.relkind IN ('r', 'p')
                   AND EXISTS (SELECT 1 FROM unnest(re_pfx) q WHERE left(c.relname, length(q)) = q);
                SELECT coalesce(array_agg(x ORDER BY x COLLATE "C"), ARRAY[]::text[]) INTO re_diff FROM unnest(re_act) x WHERE x <> ALL (re_tabs);
                IF array_length(re_diff, 1) IS NOT NULL THEN v := v || format('runtime_effective: unexpected in-scope tables %s', re_diff); END IF;
                SELECT coalesce(array_agg(x ORDER BY x COLLATE "C"), ARRAY[]::text[]) INTO re_diff FROM unnest(re_tabs) x WHERE x <> ALL (re_act);
                IF array_length(re_diff, 1) IS NOT NULL THEN v := v || format('runtime_effective: missing in-scope tables %s', re_diff); END IF;

                SELECT coalesce(array_agg(c.relname::text ORDER BY c.relname::text COLLATE "C"), ARRAY[]::text[]) INTO re_act
                  FROM pg_class c WHERE c.relnamespace = re_ns AND c.relkind = 'S'
                   AND EXISTS (SELECT 1 FROM unnest(re_pfx) q WHERE left(c.relname, length(q)) = q);
                SELECT coalesce(array_agg(x ORDER BY x COLLATE "C"), ARRAY[]::text[]) INTO re_diff FROM unnest(re_act) x WHERE x <> ALL (re_seqs);
                IF array_length(re_diff, 1) IS NOT NULL THEN v := v || format('runtime_effective: unexpected in-scope sequences %s', re_diff); END IF;
                SELECT coalesce(array_agg(x ORDER BY x COLLATE "C"), ARRAY[]::text[]) INTO re_diff FROM unnest(re_seqs) x WHERE x <> ALL (re_act);
                IF array_length(re_diff, 1) IS NOT NULL THEN v := v || format('runtime_effective: missing in-scope sequences %s', re_diff); END IF;

                SELECT coalesce(array_agg(c.relname::text || ':' || c.relkind::text ORDER BY c.relname::text COLLATE "C"), ARRAY[]::text[]) INTO re_diff
                  FROM pg_class c WHERE c.relnamespace = re_ns AND c.relkind IN ('v', 'm', 'f')
                   AND EXISTS (SELECT 1 FROM unnest(re_pfx) q WHERE left(c.relname, length(q)) = q);
                IF array_length(re_diff, 1) IS NOT NULL THEN v := v || format('runtime_effective: unexpected in-scope view / materialized view / foreign table relations %s', re_diff); END IF;

                SELECT coalesce(array_agg(p2.proname::text || '(' || pg_get_function_identity_arguments(p2.oid) || ')' ORDER BY (p2.proname::text || '(' || pg_get_function_identity_arguments(p2.oid) || ')') COLLATE "C"), ARRAY[]::text[]) INTO re_act
                  FROM pg_proc p2 WHERE p2.pronamespace = re_ns
                   AND EXISTS (SELECT 1 FROM unnest(re_pfx) q WHERE left(p2.proname, length(q)) = q)
                   AND NOT EXISTS (SELECT 1 FROM pg_depend d WHERE d.classid = 'pg_proc'::regclass AND d.objid = p2.oid AND d.deptype = 'e');
                SELECT coalesce(array_agg(x ORDER BY x COLLATE "C"), ARRAY[]::text[]) INTO re_diff FROM unnest(re_act) x WHERE x <> ALL (re_rtns);
                IF array_length(re_diff, 1) IS NOT NULL THEN v := v || format('runtime_effective: unexpected in-scope routines %s', re_diff); END IF;
                SELECT coalesce(array_agg(x ORDER BY x COLLATE "C"), ARRAY[]::text[]) INTO re_diff FROM unnest(re_rtns) x WHERE x <> ALL (re_act);
                IF array_length(re_diff, 1) IS NOT NULL THEN v := v || format('runtime_effective: missing in-scope routines %s', re_diff); END IF;

                -- 2. tables and identity sequences: owner and EFFECTIVE Runtime privileges (PUBLIC, role membership, column-level and direct grants).
                -- Grants to OTHER roles are the environment's business (the Installer contract tolerates them); they matter here only if the Runtime
                -- can use them, which the effective check below reports.
                FOR rc IN SELECT c.oid, c.relname::text AS relname, c.relkind::text AS relkind, pg_get_userbyid(c.relowner) AS owner, c.relowner, c.relacl
                            FROM pg_class c WHERE c.relnamespace = re_ns AND c.relkind IN ('r', 'p', 'S')
                             AND c.relname::text = ANY (re_tabs || re_seqs) ORDER BY c.relname::text COLLATE "C" LOOP
                    re_kind := CASE WHEN rc.relkind = 'S' THEN 'sequence' ELSE 'table' END;
                    re_pl := CASE WHEN rc.relkind = 'S' THEN re -> 'sequence_policy' -> 'privileges' ELSE re -> 'table_policy' -> 'privileges' END;
                    re_exc := CASE WHEN rc.relkind = 'S' THEN re -> 'sequence_policy' -> 'exceptions' ELSE re -> 'table_policy' -> 'exceptions' END;
                    IF rc.owner <> re_owner THEN
                        v := v || format('runtime_effective: %s %s.%s owner expected %s got %s', re_kind, re ->> 'schema', rc.relname, re_owner, rc.owner);
                    END IF;
                    re_privs := ARRAY[]::text[];
                    FOR rp IN SELECT jsonb_array_elements_text(re_pl) LOOP
                        rb := CASE WHEN rc.relkind = 'S' THEN has_sequence_privilege(re_rid, rc.oid, rp) ELSE has_table_privilege(re_rid, rc.oid, rp) END;
                        IF rb AND NOT EXISTS (SELECT 1 FROM jsonb_array_elements(re_exc) x2 WHERE x2 ->> 'object' = rc.relname AND x2 ->> 'privilege' = rp) THEN
                            re_privs := re_privs || rp;
                        ELSIF NOT rb AND EXISTS (SELECT 1 FROM jsonb_array_elements(re_exc) x2 WHERE x2 ->> 'object' = rc.relname AND x2 ->> 'privilege' = rp) THEN
                            v := v || format('runtime_effective: reviewed exception %s on %s %s is stale (privilege not effective)', rp, re_kind, rc.relname);
                        END IF;
                    END LOOP;
                    IF rc.relkind <> 'S' THEN
                        FOREACH rp IN ARRAY ARRAY['SELECT', 'INSERT', 'UPDATE', 'REFERENCES'] LOOP
                            IF has_any_column_privilege(re_rid, rc.oid, rp) AND NOT has_table_privilege(re_rid, rc.oid, rp)
                               AND NOT EXISTS (SELECT 1 FROM jsonb_array_elements(re_exc) x2 WHERE x2 ->> 'object' = rc.relname AND x2 ->> 'privilege' = 'column:' || rp) THEN
                                re_privs := re_privs || ('column:' || rp);
                            END IF;
                        END LOOP;
                    END IF;
                    IF array_length(re_privs, 1) IS NOT NULL THEN
                        re_srcs := ARRAY[]::text[];
                        IF EXISTS (SELECT 1 FROM aclexplode(rc.relacl) a WHERE a.grantee = 0)
                           OR EXISTS (SELECT 1 FROM pg_attribute att, aclexplode(att.attacl) a WHERE att.attrelid = rc.oid AND a.grantee = 0) THEN
                            re_srcs := re_srcs || 'PUBLIC'::text;
                        END IF;
                        IF EXISTS (SELECT 1 FROM aclexplode(rc.relacl) a WHERE a.grantee = re_rid)
                           OR EXISTS (SELECT 1 FROM pg_attribute att, aclexplode(att.attacl) a WHERE att.attrelid = rc.oid AND a.grantee = re_rid) THEN
                            re_srcs := re_srcs || 'direct grant to the Runtime role'::text;
                        END IF;
                        -- every effective privilege explained by a DIRECT grant to the Runtime role (and nothing via PUBLIC)?
                        re_expl := NOT ('PUBLIC' = ANY (re_srcs));
                        FOREACH rp IN ARRAY re_privs LOOP
                            IF left(rp, 7) = 'column:' THEN
                                IF NOT EXISTS (SELECT 1 FROM pg_attribute att, aclexplode(att.attacl) a WHERE att.attrelid = rc.oid AND a.grantee = re_rid AND a.privilege_type = substr(rp, 8)) THEN re_expl := false; END IF;
                            ELSIF NOT EXISTS (SELECT 1 FROM aclexplode(rc.relacl) a WHERE a.grantee = re_rid AND a.privilege_type = rp) THEN
                                re_expl := false;
                            END IF;
                        END LOOP;
                        IF NOT re_expl AND NOT ('PUBLIC' = ANY (re_srcs)) THEN re_srcs := re_srcs || 'role membership / inheritance'::text; END IF;
                        IF re_expl THEN
                            -- direct grants to the Runtime role only: an OPEN SECURITY FINDING (security result NO-GO), reported completely, never a pass
                            IF rc.relkind = 'S' THEN re_sec_s := re_sec_s + 1; ELSE re_sec_t := re_sec_t + 1; END IF;
                            re_sec := re_sec || format('%s %s.%s: Runtime has effective %s via %s; policy: %s', re_kind, re ->> 'schema', rc.relname, re_privs, re_srcs,
                                                       CASE WHEN rc.relkind = 'S' THEN re -> 'sequence_policy' ->> 'target' ELSE re -> 'table_policy' ->> 'target' END);
                        ELSE
                            v := v || format('runtime_effective: %s %s.%s: Runtime has effective %s via %s; must be denied', re_kind, re ->> 'schema', rc.relname, re_privs, re_srcs);
                        END IF;
                    END IF;
                END LOOP;

                -- 3. routines: owner, security attribute, effective Runtime EXECUTE against the reviewed allow-list, ACL state
                FOR rc IN SELECT p2.oid, p2.proname::text || '(' || pg_get_function_identity_arguments(p2.oid) || ')' AS sig, p2.prosecdef,
                                 pg_get_userbyid(p2.proowner) AS owner, p2.proowner, p2.proacl
                            FROM pg_proc p2 WHERE p2.pronamespace = re_ns
                             AND EXISTS (SELECT 1 FROM unnest(re_pfx) q WHERE left(p2.proname, length(q)) = q)
                             AND NOT EXISTS (SELECT 1 FROM pg_depend d WHERE d.classid = 'pg_proc'::regclass AND d.objid = p2.oid AND d.deptype = 'e')
                           ORDER BY (p2.proname::text || '(' || pg_get_function_identity_arguments(p2.oid) || ')') COLLATE "C" LOOP
                    re_exc := (SELECT x2 FROM jsonb_array_elements(re -> 'routines') x2 WHERE x2 ->> 'signature' = rc.sig);
                    CONTINUE WHEN re_exc IS NULL;   -- already reported as unexpected
                    IF rc.owner <> re_exc ->> 'owner' THEN
                        v := v || format('runtime_effective: routine %s owner expected %s got %s', rc.sig, re_exc ->> 'owner', rc.owner);
                    END IF;
                    IF rc.prosecdef IS DISTINCT FROM (re_exc ->> 'security_definer')::boolean THEN
                        v := v || format('runtime_effective: routine %s SECURITY DEFINER expected %s got %s', rc.sig, re_exc ->> 'security_definer', rc.prosecdef);
                    END IF;
                    rb := has_function_privilege(re_rid, rc.oid, 'EXECUTE');
                    re_srcs := ARRAY[]::text[];
                    IF rb THEN
                        IF rc.proacl IS NULL OR EXISTS (SELECT 1 FROM aclexplode(rc.proacl) a WHERE a.grantee = 0) THEN re_srcs := re_srcs || 'PUBLIC'::text; END IF;
                        IF EXISTS (SELECT 1 FROM aclexplode(rc.proacl) a WHERE a.grantee = re_rid) THEN re_srcs := re_srcs || 'direct grant to the Runtime role'::text; END IF;
                        IF array_length(re_srcs, 1) IS NULL THEN re_srcs := ARRAY['role membership / inheritance']; END IF;
                    END IF;
                    IF rb IS DISTINCT FROM (re_exc ->> 'runtime_execute')::boolean THEN
                        IF rb AND coalesce((re_exc ->> 'security_open')::boolean, false) THEN
                            -- reviewed OPEN SECURITY FINDING (security result NO-GO): reported completely, never a pass
                            re_sec_r := re_sec_r + 1;
                            re_gap_cls := re_gap_cls || (re_exc ->> 'class');
                            re_sec := re_sec || format('routine %s (%s): Runtime has effective EXECUTE via %s; policy: %s; closure: %s; blocked by: %s', rc.sig, re_exc ->> 'class',
                                                       array_to_string(re_srcs, ', '), re -> 'routine_policy' ->> 'target', re_exc ->> 'closure',
                                                       (SELECT string_agg(b, '; ') FROM jsonb_array_elements_text(re_exc -> 'blocked_by') b));
                        ELSE
                            v := v || format('runtime_effective: routine %s: Runtime effective EXECUTE expected %s got %s (%s; class %s)', rc.sig,
                                             re_exc ->> 'runtime_execute', rb, coalesce(array_to_string(re_srcs, ', '), 'none'), re_exc ->> 'class');
                        END IF;
                    ELSIF coalesce((re_exc ->> 'security_open')::boolean, false) THEN
                        v := v || format('runtime_effective: routine %s: security finding is stale (Runtime EXECUTE is already denied); re-prove the trigger/helper dependencies and update the manifest (class %s)', rc.sig, re_exc ->> 'class');
                    END IF;
                    IF re_exc ->> 'acl' = 'closed' THEN   -- reviewed closed state: EXECUTE for the owner only (a future approved ACL change)
                        SELECT coalesce(array_agg(format('%s/%s:%s:%s', a.grantee, a.grantor, a.privilege_type, a.is_grantable) ORDER BY format('%s/%s:%s:%s', a.grantee, a.grantor, a.privilege_type, a.is_grantable) COLLATE "C"), ARRAY[]::text[]) INTO re_acl_a
                          FROM aclexplode(coalesce(rc.proacl, acldefault('f', rc.proowner))) a;
                        re_acl_b := ARRAY[format('%s/%s:EXECUTE:f', rc.proowner, rc.proowner)];
                        IF re_acl_a IS DISTINCT FROM re_acl_b THEN
                            v := v || format('runtime_effective: routine %s ACL differs from the reviewed closed state (owner-only EXECUTE)', rc.sig);
                        END IF;
                    END IF;
                    IF re_exc ->> 'acl' = 'default' AND rc.proacl IS NOT NULL THEN
                        SELECT coalesce(array_agg(format('%s/%s:%s:%s', a.grantee, a.grantor, a.privilege_type, a.is_grantable) ORDER BY format('%s/%s:%s:%s', a.grantee, a.grantor, a.privilege_type, a.is_grantable) COLLATE "C"), ARRAY[]::text[]) INTO re_acl_a FROM aclexplode(rc.proacl) a;
                        SELECT coalesce(array_agg(format('%s/%s:%s:%s', a.grantee, a.grantor, a.privilege_type, a.is_grantable) ORDER BY format('%s/%s:%s:%s', a.grantee, a.grantor, a.privilege_type, a.is_grantable) COLLATE "C"), ARRAY[]::text[]) INTO re_acl_b FROM aclexplode(acldefault('f', rc.proowner)) a;
                        IF re_acl_a IS DISTINCT FROM re_acl_b THEN
                            v := v || format('runtime_effective: routine %s ACL differs from the reviewed default (explicit grant or revoke present)', rc.sig);
                        END IF;
                    END IF;
                END LOOP;

                -- security result: OPEN findings make the result `OPEN / BLOCKING - NO-GO` by default (no GUC needed); only zero findings is CLOSED
                IF re_sec_t + re_sec_s + re_sec_r > 0 THEN
                    RAISE NOTICE 'runtime_effective: SECURITY STATUS: OPEN / BLOCKING - NO-GO; findings=%; tables=%; sequences=%; routines=%; classes=%',
                        re_sec_t + re_sec_s + re_sec_r, re_sec_t, re_sec_s, re_sec_r,
                        coalesce((SELECT string_agg(g.cls || '=' || g.cnt, ', ' ORDER BY g.cls) FROM (SELECT gc AS cls, count(*) AS cnt FROM unnest(re_gap_cls) gc GROUP BY gc) g), 'none');
                    IF re_detail THEN
                        FOREACH rx IN ARRAY re_sec LOOP RAISE NOTICE 'runtime_effective: FINDING %', rx; END LOOP;
                    END IF;
                    IF re_strict THEN   -- optional in-SQL enforcement for callers of the raw verifier; NOT the only mechanism
                        v := v || format('runtime_effective: strict closure: SECURITY STATUS: OPEN / BLOCKING - NO-GO; findings=%s; tables=%s; sequences=%s; routines=%s', re_sec_t + re_sec_s + re_sec_r, re_sec_t, re_sec_s, re_sec_r);
                        FOREACH rx IN ARRAY re_sec LOOP v := v || ('runtime_effective: strict finding: ' || rx); END LOOP;
                    END IF;
                ELSE
                    RAISE NOTICE 'runtime_effective: SECURITY STATUS: CLOSED; findings=0; tables=0; sequences=0; routines=0';
                END IF;

                -- 4. default-privilege drift: pg_default_acl rows for any pinmarket role or for schema public must be reviewed exceptions
                FOR rc IN SELECT pg_get_userbyid(d.defaclrole) AS rolname, d.defaclnamespace, d.defaclobjtype::text AS objtype, d.defaclacl::text AS acltext
                            FROM pg_default_acl d
                           WHERE pg_get_userbyid(d.defaclrole) = ANY (re_known) OR d.defaclnamespace = re_ns
                           ORDER BY 1, 2, 3 LOOP
                    rx := format('%s|%s|%s|%s', rc.rolname, CASE WHEN rc.defaclnamespace = 0 THEN '*' ELSE rc.defaclnamespace::regnamespace::text END, rc.objtype, rc.acltext);
                    IF NOT EXISTS (SELECT 1 FROM jsonb_array_elements_text(re -> 'default_acl_policy' -> 'exceptions') x WHERE x = rx) THEN
                        v := v || format('runtime_effective: default privileges drift (role|schema|objtype|acl) %s', rx);
                    END IF;
                END LOOP;
            END IF;
        END;
    END IF;


    ------------------------------------------------------ v5 (F-A): exact extension ACL (pgsodium)
    IF m ? 'extension_acl' THEN
        ea := m -> 'extension_acl';
        IF to_regnamespace(ea ->> 'schema') IS NULL THEN
            v := v || format('extension_acl: schema %s is missing', ea ->> 'schema');
        ELSE
            -- schema: every non-owner grantee (PUBLIC included) must be exactly the manifest's list
            SELECT coalesce(array_agg(x ORDER BY x COLLATE "C"), ARRAY[]::text[]) INTO got_a FROM (
                SELECT format('%s:%s', CASE a.grantee WHEN 0 THEN 'PUBLIC' ELSE pg_get_userbyid(a.grantee) END, a.privilege_type) AS x
                  FROM pg_namespace ns, aclexplode(coalesce(ns.nspacl, acldefault('n', ns.nspowner))) a
                 WHERE ns.nspname = ea ->> 'schema' AND a.grantee <> ns.nspowner) s;
            SELECT coalesce(array_agg(format('%s:%s', e ->> 'role', e ->> 'privilege') ORDER BY format('%s:%s', e ->> 'role', e ->> 'privilege') COLLATE "C"), ARRAY[]::text[])
              INTO exp_a FROM jsonb_array_elements(ea -> 'schema_grants') e;
            IF got_a IS DISTINCT FROM exp_a THEN
                v := v || format('extension_acl: schema %s privileges expected %s got %s', ea ->> 'schema', exp_a, got_a);
            END IF;
            -- functions (ALL of them, so a function added by ALTER EXTENSION ... UPDATE is covered): only the owner, the extension's own roles,
            -- superusers, and the verifier on exactly the manifest's function(s); PUBLIC never
            FOR r IN
                SELECT CASE a.grantee WHEN 0 THEN 'PUBLIC' ELSE pg_get_userbyid(a.grantee) END AS grantee, count(*) AS n,
                       (array_agg(p.proname::text ORDER BY p.proname::text COLLATE "C"))[1:3] AS sample
                  FROM pg_proc p, aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a
                 WHERE p.pronamespace = to_regnamespace(ea ->> 'schema') AND a.grantee <> p.proowner
                   AND NOT (a.grantee <> 0 AND (
                        pg_get_userbyid(a.grantee) IN (SELECT jsonb_array_elements_text(ea -> 'extension_roles'))
                        OR EXISTS (SELECT 1 FROM pg_roles sr WHERE sr.oid = a.grantee AND sr.rolsuper)
                        OR (a.privilege_type = 'EXECUTE' AND EXISTS (
                              SELECT 1 FROM jsonb_array_elements(ea -> 'function_grants') fg
                               WHERE fg ->> 'role' = pg_get_userbyid(a.grantee) AND fg ->> 'privilege' = 'EXECUTE'
                                 AND to_regprocedure(fg ->> 'function') = p.oid))))
                 GROUP BY 1
            LOOP
                v := v || format('extension_acl: %s functions in schema %s grant an unexpected privilege to %s (e.g. %s)', r.n, ea ->> 'schema', r.grantee, r.sample);
            END LOOP;
            -- relations (tables / views / sequences): PUBLIC never; others only the extension's own roles / superusers
            FOR r IN
                SELECT CASE a.grantee WHEN 0 THEN 'PUBLIC' ELSE pg_get_userbyid(a.grantee) END AS grantee, count(*) AS n,
                       (array_agg(c.relname::text ORDER BY c.relname::text COLLATE "C"))[1:3] AS sample
                  FROM pg_class c, aclexplode(coalesce(c.relacl, acldefault((CASE c.relkind WHEN 'S' THEN 's' ELSE 'r' END)::"char", c.relowner))) a
                 WHERE c.relnamespace = to_regnamespace(ea ->> 'schema') AND c.relkind IN ('r', 'v', 'm', 'S', 'f', 'p') AND a.grantee <> c.relowner
                   AND NOT (a.grantee <> 0 AND (
                        pg_get_userbyid(a.grantee) IN (SELECT jsonb_array_elements_text(ea -> 'extension_roles'))
                        OR EXISTS (SELECT 1 FROM pg_roles sr WHERE sr.oid = a.grantee AND sr.rolsuper)))
                 GROUP BY 1
            LOOP
                v := v || format('extension_acl: %s relations in schema %s grant an unexpected privilege to %s (e.g. %s)', r.n, ea ->> 'schema', r.grantee, r.sample);
            END LOOP;
            -- default privileges that would hand future objects to PUBLIC
            IF EXISTS (SELECT 1 FROM pg_default_acl d, aclexplode(d.defaclacl) a
                        WHERE d.defaclnamespace = to_regnamespace(ea ->> 'schema') AND a.grantee = 0) THEN
                v := v || format('extension_acl: a default privilege in schema %s grants to PUBLIC', ea ->> 'schema');
            END IF;
        END IF;
    END IF;

    ------------------------------------------------------ cryptography (pgsodium)
    IF m ? 'crypto' THEN
        IF NOT EXISTS (SELECT 1 FROM pg_extension WHERE extname = m #>> '{crypto,extension}') THEN
            v := v || format('crypto: extension %s is not installed', m #>> '{crypto,extension}');
        ELSIF coalesce(current_setting(m #>> '{crypto,guc}', true), '<unset>') <> m #>> '{crypto,guc_value}' THEN
            v := v || format('crypto: %s must be %s (found %s)', m #>> '{crypto,guc}', m #>> '{crypto,guc_value}',
                             coalesce(current_setting(m #>> '{crypto,guc}', true), '<unset>'));
        ELSIF to_regprocedure(m #>> '{crypto,function}') IS NULL THEN
            v := v || format('crypto: function %s is missing', m #>> '{crypto,function}');
        ELSE
            IF NOT has_schema_privilege(m #>> '{names,verifier}', 'pgsodium', 'USAGE')
               OR NOT has_function_privilege(m #>> '{names,verifier}', m #>> '{crypto,function}', 'EXECUTE') THEN
                v := v || format('crypto: role %s cannot execute %s', m #>> '{names,verifier}', m #>> '{crypto,function}');
            END IF;
            -- v5 (O-7.2): identity = schema + name + argument TYPES in order (never argument names); plus the security properties
            fc := m #> '{crypto,function_contract}';
            IF fc IS NOT NULL THEN
                SELECT p.prokind AS kind, p.prorettype::regtype::text AS rt, p.proretset AS retset, p.prosecdef AS secdef, l.lanname AS lang,
                       coalesce(p.proconfig, ARRAY[]::text[]) AS config, pg_get_userbyid(p.proowner) AS owner_name, ro.rolsuper AS owner_super,
                       EXISTS (SELECT 1 FROM pg_depend d JOIN pg_extension e ON e.oid = d.refobjid
                                WHERE d.classid = 'pg_proc'::regclass AND d.objid = p.oid AND d.refclassid = 'pg_extension'::regclass
                                  AND d.deptype = 'e' AND e.extname = fc ->> 'extension') AS ext_member
                  INTO fr
                  FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace JOIN pg_language l ON l.oid = p.prolang JOIN pg_roles ro ON ro.oid = p.proowner
                 WHERE n.nspname = fc ->> 'schema' AND p.proname = fc ->> 'name'
                   AND oidvectortypes(p.proargtypes) = array_to_string(ARRAY(SELECT jsonb_array_elements_text(fc -> 'arg_types')), ', ');
                IF NOT FOUND THEN
                    v_c := v_c || format('crypto: function %s.%s(%s) not found with exactly these argument types', fc ->> 'schema', fc ->> 'name',
                                         array_to_string(ARRAY(SELECT jsonb_array_elements_text(fc -> 'arg_types')), ', '));
                ELSE
                    IF fr.kind <> fc ->> 'kind' THEN v_c := v_c || format('crypto: function kind expected %s got %s', fc ->> 'kind', fr.kind); END IF;
                    IF fr.lang <> fc ->> 'language' THEN v_c := v_c || format('crypto: function language expected %s got %s', fc ->> 'language', fr.lang); END IF;
                    IF fr.rt <> fc ->> 'return_type' THEN v_c := v_c || format('crypto: function return type expected %s got %s', fc ->> 'return_type', fr.rt); END IF;
                    IF fr.retset <> (fc ->> 'returns_set')::boolean THEN v_c := v_c || 'crypto: function returns-set property differs'::text; END IF;
                    IF fr.secdef <> (fc ->> 'security_definer')::boolean THEN v_c := v_c || format('crypto: function security_definer expected %s got %s', fc ->> 'security_definer', fr.secdef); END IF;
                    IF to_jsonb(fr.config) <> fc -> 'config' THEN v_c := v_c || format('crypto: function config (search_path / GUC overrides) expected %s got %s', fc -> 'config', to_jsonb(fr.config)); END IF;
                    IF (fc ->> 'owner_must_be_superuser')::boolean AND NOT fr.owner_super THEN v_c := v_c || format('crypto: function owner %s is not a superuser', fr.owner_name); END IF;
                    IF NOT fr.ext_member THEN v_c := v_c || format('crypto: function is not a member of extension %s', fc ->> 'extension'); END IF;
                END IF;
                IF array_length(v_c, 1) > 0 THEN
                    v := v || v_c;
                END IF;
            END IF;
            IF array_length(v_c, 1) IS NULL THEN   -- the function is only ever CALLED once its signature and properties are proven (a look-alike is never executed)
            IF NOT (pgsodium.crypto_sign_verify_detached(
                       '\x92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00'::bytea,
                       '\x72'::bytea, '\x3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c'::bytea)
                    AND NOT pgsodium.crypto_sign_verify_detached(
                       '\x92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c01'::bytea,
                       '\x72'::bytea, '\x3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c'::bytea)) THEN
                v := v || 'crypto: the Ed25519 known-answer self-test failed'::text;
            END IF;
            END IF;
        END IF;
    END IF;

    ------------------------------------------------------ installer_state
    IF to_regclass('catalog_security.installer_state') IS NULL THEN
        v := v || 'installer_state: missing'::text;
    ELSE
        SELECT installer_version, manifest_sha256 INTO v_state_version, v_state_sha
          FROM catalog_security.installer_state ORDER BY id DESC LIMIT 1;
        IF v_state_version IS NULL THEN
            v := v || 'installer_state: no rows (never installed)'::text;
        ELSIF v_state_version <> (m ->> 'installer_version')::int OR v_state_sha <> v_expected_sha THEN
            v := v || format('installer_state: latest row is version %s / %s, package is version %s / %s',
                             v_state_version, v_state_sha, m ->> 'installer_version', v_expected_sha);
        END IF;
    END IF;

    IF array_length(v_accepted, 1) > 0 AND array_length(v, 1) IS NULL THEN
        RAISE NOTICE 'VERIFY NOTE: % CHECK constraint(s) accepted in their approved restore-normalised form: %', array_length(v_accepted, 1), v_accepted;
    END IF;
    IF array_length(v, 1) > 0 THEN
        RAISE EXCEPTION USING
            MESSAGE = format('VERIFY FAILED (%s violation(s))', array_length(v, 1)),
            DETAIL = array_to_string(v, E'\n');
    END IF;
    RAISE NOTICE 'VERIFY OK';
END
$verify$;
