from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0003_email_user_manager"),
    ]

    operations = [
        migrations.RunSQL(
            sql=[
                'ALTER TABLE "auth_group_permissions" ENABLE ROW LEVEL SECURITY',
                'ALTER TABLE "core_user_groups" ENABLE ROW LEVEL SECURITY',
                'ALTER TABLE "core_user_user_permissions" ENABLE ROW LEVEL SECURITY',
                'ALTER TABLE "django_migrations" ENABLE ROW LEVEL SECURITY',
            ],
            reverse_sql=[
                'ALTER TABLE "django_migrations" DISABLE ROW LEVEL SECURITY',
                'ALTER TABLE "core_user_user_permissions" DISABLE ROW LEVEL SECURITY',
                'ALTER TABLE "core_user_groups" DISABLE ROW LEVEL SECURITY',
                'ALTER TABLE "auth_group_permissions" DISABLE ROW LEVEL SECURITY',
            ],
        ),
    ]
