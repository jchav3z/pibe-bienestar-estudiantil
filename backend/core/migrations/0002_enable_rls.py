from django.db import migrations


def set_row_level_security(apps, schema_editor, enabled):
    connection = schema_editor.connection
    if connection.vendor != "postgresql":
        return

    with connection.cursor() as cursor:
        for model in apps.get_models():
            if not model._meta.managed:
                continue
            table = connection.ops.quote_name(model._meta.db_table)
            action = "ENABLE" if enabled else "DISABLE"
            cursor.execute(f"ALTER TABLE {table} {action} ROW LEVEL SECURITY")


def enable_rls(apps, schema_editor):
    set_row_level_security(apps, schema_editor, True)


def disable_rls(apps, schema_editor):
    set_row_level_security(apps, schema_editor, False)


class Migration(migrations.Migration):
    dependencies = [
        ("admin", "0003_logentry_add_action_flag_choices"),
        ("auth", "0012_alter_user_first_name_max_length"),
        ("contenttypes", "0002_remove_content_type_name"),
        ("core", "0001_initial"),
        ("sessions", "0001_initial"),
    ]

    operations = [migrations.RunPython(enable_rls, disable_rls)]
