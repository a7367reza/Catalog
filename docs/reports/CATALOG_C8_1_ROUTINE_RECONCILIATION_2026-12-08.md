# C8.1 — final-state reconciliation of the 93 Catalog/Measurement routines (2026-12-08)

**Status:** C8.1 remains **OPEN / BLOCKING — NO-GO**. This report changes no privilege. It reconciles every in-scope routine, one by one, on the **final** database
(Django migrations 0001–0050 + measurement, PostgreSQL 18.6, then the Installer v6 objects phase), and is asserted against the live result by
`tests/test_runtime_effective.py::RoutineFinalStateReconciliationTests`.

## Relationship of the counts

| Set | Count | Meaning |
|---|---:|---|
| In-scope routines (`catalog_*`, `measurement_*`, schema `public`) | **93** | exact identity = name + identity arguments (below) |
| Attached trigger functions | **88** | non-orphan trigger functions with at least one non-internal trigger |
| — closed by the Installer | 1 | `catalog_product_category_initial_assignment_fn()` — SECURITY DEFINER, owned by `pinmarket_initial_history_writer`, no Runtime EXECUTE |
| — still open | **87** | default PUBLIC EXECUTE, so the Runtime has effective EXECUTE |
| Nested helpers | **3** | ordinary functions called from attached SECURITY INVOKER trigger functions |
| Orphan legacy trigger functions | **2** | no attached trigger, no caller; **not removed** (no reverse-migration / restore evidence) |
| **Open security findings** | **92** | 87 + 3 + 2 — each makes the security result OPEN / BLOCKING — NO-GO |

88 + 3 + 2 = 93 and 87 + 3 + 2 = 92 open + 1 closed. Six of the 87 open trigger functions are also pinned to the default ACL by the existing function-ACL census (`manifest functions[].acl = []`): closing them must change that census in the same reviewed change. Three further `media_*` routines in `public` are outside this scope. The pre-Installer count of
effective Runtime EXECUTE is 93; after the Installer objects phase it is 92.

## Final state of every routine

`Final ACL` is `pg_proc.proacl` (`default` = NULL, i.e. PostgreSQL's default PUBLIC EXECUTE). `Runtime EXECUTE` is `has_function_privilege('pinmarket_runtime', oid, 'EXECUTE')`.

<!-- BEGIN ROUTINE TABLE -->
| # | Signature | Class | Owner | SECURITY DEFINER | Final ACL | Runtime EXECUTE | Status |
|---|---|---|---|---|---|---|---|
| 1 | `catalog_attribute_choice_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 2 | `catalog_attribute_choice_pointer_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 3 | `catalog_attribute_choice_revision_delete_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 4 | `catalog_attribute_choice_revision_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 5 | `catalog_attribute_definition_current_revision_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 6 | `catalog_attribute_definition_identity_immutable_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 7 | `catalog_attribute_definition_revision_immutable_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 8 | `catalog_attribute_definition_revision_owner_immutable_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 9 | `catalog_attribute_definition_revision_type_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 10 | `catalog_attribute_measurement_revision_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 11 | `catalog_attribute_value_choice_cardinality_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 12 | `catalog_attribute_value_choice_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 13 | `catalog_attribute_value_choice_integrity_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 14 | `catalog_attribute_value_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 15 | `catalog_attribute_value_integrity_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 16 | `catalog_audit_event_immutable_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 17 | `catalog_brand_alias_normalization_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 18 | `catalog_brand_current_revision_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 19 | `catalog_brand_revision_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 20 | `catalog_category_attribute_choice_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 21 | `catalog_category_attribute_choice_integrity_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 22 | `catalog_category_attribute_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 23 | `catalog_category_attribute_integrity_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 24 | `catalog_category_attribute_revision_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 25 | `catalog_category_current_revision_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 26 | `catalog_category_is_valid_published_leaf_fn(p_category_id bigint)` | nested_trigger_helper | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 27 | `catalog_category_parent_edge_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 28 | `catalog_category_revision_choice_publication_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 29 | `catalog_category_revision_immutable_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 30 | `catalog_category_revision_owner_immutable_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 31 | `catalog_category_revision_parent_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 32 | `catalog_check_current_revision_pointer()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 33 | `catalog_check_model_revision_parent()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 34 | `catalog_check_variant_model_parent()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 35 | `catalog_check_variant_revision_parent()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 36 | `catalog_effective_category_attribute(p_category_revision_id bigint, p_attribute_definition_id bigint)` | nested_trigger_helper | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 37 | `catalog_gtin_assignment_immutable_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 38 | `catalog_gtin_current_assignment_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 39 | `catalog_gtin_event_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 40 | `catalog_gtin_event_immutable_fn()` | orphan_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 41 | `catalog_gtin_identifier_immutable_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 42 | `catalog_gtin_request_approval_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 43 | `catalog_gtin_request_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 44 | `catalog_identity_current_revision_context_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 45 | `catalog_identity_lifecycle_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 46 | `catalog_media_usage_integrity_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 47 | `catalog_normalize_brand_alias_fn(value text)` | nested_trigger_helper | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 48 | `catalog_outbox_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 49 | `catalog_package_type_code_immutable_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 50 | `catalog_permission_registry_immutable_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 51 | `catalog_prevent_identity_parent_reassignment()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 52 | `catalog_prevent_published_revision_mutation()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 53 | `catalog_product_brand_revision_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 54 | `catalog_product_category_assignment_immutable_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 55 | `catalog_product_category_assignment_insert_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 56 | `catalog_product_category_immutable_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 57 | `catalog_product_category_initial_assignment_fn()` | attached_trigger_function | pinmarket_initial_history_writer | yes | `{pinmarket_initial_history_writer=X/pinmarket_initial_history_writer}` | no | closed |
| 58 | `catalog_product_category_transfer_decision_apply_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 59 | `catalog_product_category_transfer_decision_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 60 | `catalog_product_category_transfer_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 61 | `catalog_product_relationship_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 62 | `catalog_product_relationship_identity_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 63 | `catalog_product_relationship_publication_metadata_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 64 | `catalog_product_revision_category_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 65 | `catalog_publication_group_guard()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 66 | `catalog_publication_group_member_guard()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 67 | `catalog_relationship_review_decision_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 68 | `catalog_relationship_review_target_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 69 | `catalog_relationship_scope_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 70 | `catalog_review_decision_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 71 | `catalog_review_request_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 72 | `catalog_revision_identity_lifecycle_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 73 | `catalog_revision_publication_context_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 74 | `catalog_role_assignment_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 75 | `catalog_role_assignment_insert_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 76 | `catalog_role_permission_immutable_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 77 | `catalog_sale_unit_identity_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 78 | `catalog_scope_immutable_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 79 | `catalog_validate_category_revision_publication_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 80 | `catalog_validate_product_category_publication_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 81 | `catalog_validate_published_revision_dependencies()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 82 | `catalog_validate_required_attribute_values_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 83 | `catalog_variant_measurement_revision_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 84 | `catalog_variant_package_current_revision_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 85 | `catalog_variant_package_identity_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 86 | `catalog_variant_package_revision_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 87 | `measurement_dimension_code_immutable_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 88 | `measurement_sale_unit_identity_guard_fn()` | orphan_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 89 | `measurement_unit_current_revision_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 90 | `measurement_unit_identity_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 91 | `measurement_unit_revision_guard_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 92 | `measurement_unit_revision_publish_pointer_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
| 93 | `measurement_unit_revision_sequence_advance_fn()` | attached_trigger_function | pinmarket_owner | no | `default (PUBLIC EXECUTE)` | yes | OPEN finding |
<!-- END ROUTINE TABLE -->
