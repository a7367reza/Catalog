from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("commerce", "0003_remove_saleunit"),
    ]

    operations = [
        migrations.RenameIndex(
            model_name="storeproduct",
            old_name="commerce_store_product_active_idx",
            new_name="comm_store_prod_active_idx",
        ),
        migrations.RenameIndex(
            model_name="storeproduct",
            old_name="commerce_store_product_variant_idx",
            new_name="comm_store_prod_variant_idx",
        ),
        migrations.RenameIndex(
            model_name="storeoffer",
            old_name="commerce_offer_product_avail_idx",
            new_name="comm_offer_prod_avail_idx",
        ),
        migrations.RenameIndex(
            model_name="inventorymovement",
            old_name="commerce_inventory_movement_inventory_time_idx",
            new_name="comm_inv_move_inv_time_idx",
        ),
        migrations.RenameIndex(
            model_name="inventorymovement",
            old_name="commerce_inventory_movement_source_idx",
            new_name="comm_inv_move_source_idx",
        ),
    ]
