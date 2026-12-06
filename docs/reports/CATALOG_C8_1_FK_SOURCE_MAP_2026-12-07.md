# C8.1 Exact Catalog/Measurement FK Source Map — 2026-12-07

## Scope and provenance

This file records the durable row-level extraction of Catalog/Measurement-source foreign keys from the current repository's successful disposable PostgreSQL inventory run.

- Repository: `a7367reza/Catalog`
- Run: [47701464534](https://github.com/a7367reza/Catalog/actions/runs/47701464534), success
- Tested snapshot: `662df3beab50f6ea661bd36f60e87757a1a20c1d`
- Artifact: `16009387090`, SHA-256 `4bac217e517f630cd137e172a36a62af03f243aeb0805ec110cf47af76a0c927`
- Source capture: `schema-inventory-runtime.txt`, section `FOREIGN_KEY_CONSTRAINTS_PUBLIC`
- Filter: `source_scope = catalog_measurement`
- Extracted rows: **171**
- Persisted map: [`CATALOG_C8_1_FK_SOURCE_MAP_2026-12-07.csv.gz`](CATALOG_C8_1_FK_SOURCE_MAP_2026-12-07.csv.gz)
- Uncompressed CSV SHA-256: `e618a462b1fc3c40c340d3d9340daf8854f9a4d15890dffc64c1131fe3a013d9`

## Fields

The CSV includes constraint name; source schema/table/columns; target schema/table/columns; `deferrable`; `initially_deferred`; `validated`; PostgreSQL UPDATE and DELETE action codes; match type; and the captured `pg_get_constraintdef` definition. Column arrays are represented as comma-separated values; composite-key order follows PostgreSQL's catalog output.

PostgreSQL action code `a` means NO ACTION. All 171 rows are validated, DEFERRABLE INITIALLY DEFERRED, with NO ACTION on UPDATE and DELETE. The CSV is sorted by source table and constraint name for stable review.

## Validation

- The artifact was downloaded from GitHub Actions and its SHA-256 matched the artifact digest recorded by GitHub.
- The Runtime capture was parsed as JSON objects from the named section.
- The source-scope filter yielded exactly 171 rows, matching the independently reported count in the exact-object inventory.
- The CSV was regenerated from those rows and its SHA-256 recorded above.

## Boundaries

This is a frozen schema inventory from a disposable CI database on PostgreSQL 18.6 / PostGIS 3.6.4, with Catalog migrations 0001–0050 and Measurement migrations 0001–0004 applied. It is not a fresh development, staging, or production schema query. It does not establish ORM transaction order, deferred trigger timing, lock waits, deadlock cycles, or safe Runtime privileges. The 11 referential SCCs remain structural observations, not deadlock proof.

## Current gate

C8.1 remains **OPEN / BLOCKING — NO-GO**; C8.2 remains blocked; DQ-10 remains unresolved. This source map closes only the durable exact-FK extraction item. Next work is the 45 partial-unique-index predicate-to-writer/test/run map, followed by justified transaction schedules and Runtime/verifier analysis. No security or architecture option is selected here.
