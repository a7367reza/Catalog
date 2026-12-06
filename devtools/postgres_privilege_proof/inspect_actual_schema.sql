\set ON_ERROR_STOP on
\pset pager off
\pset null '(null)'
BEGIN TRANSACTION READ ONLY;
\echo === SESSION_DATABASE_SCHEMA ===
SELECT jsonb_pretty(jsonb_build_object(
  'session_user', session_user,
  'current_user', current_user,
  'current_database', current_database(),
  'server_version', current_setting('server_version'),
  'transaction_read_only', current_setting('transaction_read_only'),
  'database_connect', has_database_privilege(current_user, current_database(), 'CONNECT'),
  'database_create', has_database_privilege(current_user, current_database(), 'CREATE'),
  'database_temp', has_database_privilege(current_user, current_database(), 'TEMP'),
  'public_schema_usage', has_schema_privilege(current_user, 'public', 'USAGE'),
  'public_schema_create', has_schema_privilege(current_user, 'public', 'CREATE'),
  'public_schema_owner', pg_get_userbyid(n.nspowner),
  'public_schema_acl', n.nspacl::text
)) FROM pg_namespace n WHERE n.nspname = 'public';
\echo === DATABASE_OWNER_AND_ACL ===
SELECT jsonb_build_object('database', d.datname, 'owner', pg_get_userbyid(d.datdba), 'acl', d.datacl::text, 'connect', has_database_privilege(current_user,d.oid,'CONNECT'), 'create', has_database_privilege(current_user,d.oid,'CREATE'), 'temporary', has_database_privilege(current_user,d.oid,'TEMP'))
FROM pg_database d WHERE d.datname=current_database();
\echo === ROLE_ATTRIBUTES ===
SELECT jsonb_build_object('role', r.rolname, 'login', r.rolcanlogin, 'superuser', r.rolsuper, 'create_role', r.rolcreaterole, 'create_db', r.rolcreatedb, 'replication', r.rolreplication, 'bypass_rls', r.rolbypassrls, 'inherit', r.rolinherit, 'connection_limit', r.rolconnlimit, 'config', r.rolconfig)
FROM pg_roles r ORDER BY r.rolname;
\echo === DEFAULT_PRIVILEGES ===
SELECT jsonb_build_object('owner_role', pg_get_userbyid(d.defaclrole), 'schema', n.nspname, 'object_type', d.defaclobjtype, 'acl', d.defaclacl::text)
FROM pg_default_acl d LEFT JOIN pg_namespace n ON n.oid=d.defaclnamespace
ORDER BY d.defaclrole,d.defaclnamespace,d.defaclobjtype;
\echo === ROLE_MEMBERSHIPS_VISIBLE_TO_CURRENT_SESSION ===
SELECT jsonb_build_object(
  'member', member.rolname, 'role', granted.rolname,
  'admin_option', m.admin_option, 'inherit_option', m.inherit_option, 'set_option', m.set_option
)
FROM pg_auth_members m
JOIN pg_roles member ON member.oid = m.member
JOIN pg_roles granted ON granted.oid = m.roleid
ORDER BY member.rolname, granted.rolname;
\echo === PUBLIC_TABLES_AND_EFFECTIVE_PRIVILEGES ===
SELECT jsonb_build_object(
  'schema', n.nspname, 'table', c.relname, 'kind', c.relkind,
  'owner', pg_get_userbyid(c.relowner), 'acl', c.relacl::text,
  'scope', CASE WHEN left(c.relname, 8) = 'catalog_' OR left(c.relname, 12) = 'measurement_' THEN 'catalog_measurement' ELSE 'other_public' END,
  'select', has_table_privilege(current_user, c.oid, 'SELECT'),
  'insert', has_table_privilege(current_user, c.oid, 'INSERT'),
  'update', has_table_privilege(current_user, c.oid, 'UPDATE'),
  'delete', has_table_privilege(current_user, c.oid, 'DELETE'),
  'truncate', has_table_privilege(current_user, c.oid, 'TRUNCATE'),
  'references', has_table_privilege(current_user, c.oid, 'REFERENCES'),
  'trigger', has_table_privilege(current_user, c.oid, 'TRIGGER')
)
FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname = 'public' AND c.relkind IN ('r','p','v','m','f')
ORDER BY c.relname;
\echo === PUBLIC_TABLE_COLUMNS_AND_EFFECTIVE_PRIVILEGES ===
SELECT jsonb_build_object(
  'table', c.relname, 'column', a.attname, 'type', format_type(a.atttypid,a.atttypmod),
  'not_null', a.attnotnull, 'identity', a.attidentity, 'generated', a.attgenerated,
  'column_acl', a.attacl::text,
  'select', has_column_privilege(current_user,c.oid,a.attnum,'SELECT'),
  'insert', has_column_privilege(current_user,c.oid,a.attnum,'INSERT'),
  'update', has_column_privilege(current_user,c.oid,a.attnum,'UPDATE'),
  'references', has_column_privilege(current_user,c.oid,a.attnum,'REFERENCES'),
  'default_expression', pg_get_expr(ad.adbin,ad.adrelid)
)
FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
JOIN pg_attribute a ON a.attrelid=c.oid
LEFT JOIN pg_attrdef ad ON ad.adrelid=c.oid AND ad.adnum=a.attnum
WHERE n.nspname='public' AND c.relkind IN ('r','p') AND a.attnum>0 AND NOT a.attisdropped
ORDER BY c.relname,a.attnum;

\echo === FOREIGN_KEY_CONSTRAINTS_PUBLIC ===
SELECT jsonb_build_object(
  'constraint', c.conname, 'source_schema', sn.nspname, 'source_table', src.relname,
  'source_columns', (SELECT jsonb_agg(a.attname ORDER BY k.ord) FROM unnest(c.conkey) WITH ORDINALITY k(attnum,ord) JOIN pg_attribute a ON a.attrelid=c.conrelid AND a.attnum=k.attnum),
  'target_schema', tn.nspname, 'target_table', dst.relname,
  'target_columns', (SELECT jsonb_agg(a.attname ORDER BY k.ord) FROM unnest(c.confkey) WITH ORDINALITY k(attnum,ord) JOIN pg_attribute a ON a.attrelid=c.confrelid AND a.attnum=k.attnum),
  'deferrable', c.condeferrable, 'initially_deferred', c.condeferred, 'validated', c.convalidated,
  'on_update', c.confupdtype, 'on_delete', c.confdeltype, 'match_type', c.confmatchtype,
  'definition', pg_get_constraintdef(c.oid, true),
  'source_scope', CASE WHEN left(src.relname,8)='catalog_' OR left(src.relname,12)='measurement_' THEN 'catalog_measurement' ELSE 'other_public' END,
  'target_scope', CASE WHEN left(dst.relname,8)='catalog_' OR left(dst.relname,12)='measurement_' THEN 'catalog_measurement' ELSE 'other_public' END
)
FROM pg_constraint c
JOIN pg_class src ON src.oid=c.conrelid JOIN pg_namespace sn ON sn.oid=src.relnamespace
JOIN pg_class dst ON dst.oid=c.confrelid JOIN pg_namespace tn ON tn.oid=dst.relnamespace
WHERE c.contype='f' AND sn.nspname='public' AND tn.nspname='public'
ORDER BY src.relname, c.conname;
\echo === UNIQUE_PRIMARY_CHECK_AND_CONSTRAINTS_PUBLIC ===
SELECT jsonb_build_object(
  'constraint', c.conname, 'type', c.contype, 'table', rel.relname,
  'definition', pg_get_constraintdef(c.oid, true), 'validated', c.convalidated,
  'deferrable', c.condeferrable, 'initially_deferred', c.condeferred
)
FROM pg_constraint c JOIN pg_class rel ON rel.oid=c.conrelid JOIN pg_namespace n ON n.oid=rel.relnamespace
WHERE n.nspname='public' AND c.contype IN ('p','u','c','x','t')
ORDER BY rel.relname,c.contype,c.conname;
\echo === INDEXES_PUBLIC ===
SELECT jsonb_build_object(
  'table', rel.relname, 'index', idx.relname, 'owner', pg_get_userbyid(idx.relowner),
  'unique', i.indisunique, 'primary', i.indisprimary, 'valid', i.indisvalid, 'ready', i.indisready,
  'partial', i.indpred IS NOT NULL, 'predicate', pg_get_expr(i.indpred, i.indrelid),
  'definition', pg_get_indexdef(i.indexrelid),
  'scope', CASE WHEN left(rel.relname,8)='catalog_' OR left(rel.relname,12)='measurement_' THEN 'catalog_measurement' ELSE 'other_public' END
)
FROM pg_index i JOIN pg_class rel ON rel.oid=i.indrelid JOIN pg_class idx ON idx.oid=i.indexrelid
JOIN pg_namespace n ON n.oid=rel.relnamespace
WHERE n.nspname='public'
ORDER BY rel.relname,idx.relname;
\echo === SEQUENCES_PUBLIC_AND_OWNERSHIP ===
SELECT jsonb_build_object(
  'sequence_schema', ns.nspname, 'sequence', seq.relname, 'sequence_owner', pg_get_userbyid(seq.relowner),
  'owning_table_schema', nt.nspname, 'owning_table', tbl.relname, 'owning_column', att.attname,
  'dependency_type', dep.deptype, 'sequence_acl', seq.relacl::text,
  'sequence_type', format_type(ps.seqtypid, NULL), 'start_value', ps.seqstart, 'increment', ps.seqincrement,
  'minimum', ps.seqmin, 'maximum', ps.seqmax, 'cache', ps.seqcache, 'cycle', ps.seqcycle,
  'default_expression', pg_get_expr(ad.adbin, ad.adrelid),
  'scope', CASE WHEN left(tbl.relname,8)='catalog_' OR left(tbl.relname,12)='measurement_' THEN 'catalog_measurement' ELSE 'other_public_or_unowned' END,
  'usage', has_sequence_privilege(current_user, seq.oid, 'USAGE'),
  'select', has_sequence_privilege(current_user, seq.oid, 'SELECT'),
  'update', has_sequence_privilege(current_user, seq.oid, 'UPDATE')
)
FROM pg_class seq JOIN pg_namespace ns ON ns.oid=seq.relnamespace
JOIN pg_sequence ps ON ps.seqrelid=seq.oid
LEFT JOIN pg_depend dep ON dep.classid='pg_class'::regclass AND dep.objid=seq.oid AND dep.refclassid='pg_class'::regclass AND dep.deptype IN ('a','i')
LEFT JOIN pg_class tbl ON tbl.oid=dep.refobjid
LEFT JOIN pg_namespace nt ON nt.oid=tbl.relnamespace
LEFT JOIN pg_attribute att ON att.attrelid=tbl.oid AND att.attnum=dep.refobjsubid
LEFT JOIN pg_attrdef ad ON ad.adrelid=tbl.oid AND ad.adnum=att.attnum
WHERE ns.nspname='public' AND seq.relkind='S'
ORDER BY seq.relname;
\echo === TRIGGER_ATTACHMENTS_PUBLIC ===
SELECT jsonb_build_object(
  'table', rel.relname, 'trigger', t.tgname, 'enabled', t.tgenabled,
  'internal', t.tgisinternal, 'definition', pg_get_triggerdef(t.oid, true),
  'function_schema', pn.nspname, 'function', p.proname,
  'security_definer', p.prosecdef, 'function_config', p.proconfig,
  'function_owner', pg_get_userbyid(p.proowner), 'function_acl', p.proacl::text,
  'scope', CASE WHEN left(rel.relname,8)='catalog_' OR left(rel.relname,12)='measurement_' THEN 'catalog_measurement' ELSE 'other_public' END
)
FROM pg_trigger t JOIN pg_class rel ON rel.oid=t.tgrelid JOIN pg_namespace rn ON rn.oid=rel.relnamespace
JOIN pg_proc p ON p.oid=t.tgfoid JOIN pg_namespace pn ON pn.oid=p.pronamespace
WHERE rn.nspname='public'
ORDER BY rel.relname,t.tgname;
\echo === PUBLIC_ROUTINES_AND_EFFECTIVE_EXECUTE ===
SELECT jsonb_build_object(
  'schema', n.nspname, 'routine', p.proname, 'identity_arguments', pg_get_function_identity_arguments(p.oid),
  'kind', p.prokind, 'language', l.lanname, 'security_definer', p.prosecdef,
  'owner', pg_get_userbyid(p.proowner), 'acl', p.proacl::text,
  'effective_execute', has_function_privilege(current_user, p.oid, 'EXECUTE'),
  'scope', CASE WHEN left(p.proname,8)='catalog_' OR left(p.proname,12)='measurement_' THEN 'catalog_measurement' ELSE 'other_public' END
)
FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace JOIN pg_language l ON l.oid=p.prolang
WHERE n.nspname='public'
ORDER BY p.proname,pg_get_function_identity_arguments(p.oid);
COMMIT;
\echo === END_READ_ONLY_SCHEMA_INVENTORY ===
