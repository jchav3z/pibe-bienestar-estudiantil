from django.db import migrations


TABLES = [
    "auth_group_permissions",
    "core_user_groups",
    "core_user_user_permissions",
    "django_migrations",
]


def set_row_level_security(schema_editor, enabled):
    connection = schema_editor.connection
    if connection.vendor != "postgresql":
        return

    action = "ENABLE" if enabled else "DISABLE"
    with connection.cursor() as cursor:
        for name in TABLES:
            table = connection.ops.quote_name(name)
            cursor.execute(f"ALTER TABLE {table} {action} ROW LEVEL SECURITY")


def enable_rls(apps, schema_editor):
    set_row_level_security(schema_editor, True)


def disable_rls(apps, schema_editor):
    set_row_level_security(schema_editor, False)


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0003_email_user_manager"),
    ]

    operations = [
        migrations.RunPython(enable_rls, disable_rls),
    ]
