import uuid
from datetime import timedelta

from django.db import migrations
from django.utils import timezone


DEMO_USERS = [
    {
        "email": "demo.estudiante@example.invalid",
        "password": "pbkdf2_sha256$1000000$b7U8pIrw0gAVQx4qOrlohE$7ar3+6vcSPFvZld/04tyxmM/7+XIiDEpoM9b0Br+B1E=",
        "first_name": "Estudiante",
        "last_name": "Demo",
        "role": "student",
    },
    {
        "email": "demo.dae@example.invalid",
        "password": "pbkdf2_sha256$1000000$tphMNvpP2feU5kp8HaXnvy$fNEaVrbkkjsaEsMUDSBXURrehbHHpQTpDi3yc+F8jV4=",
        "first_name": "Administración",
        "last_name": "DAE",
        "role": "admin_dae",
    },
    {
        "email": "demo.orientador@example.invalid",
        "password": "pbkdf2_sha256$1000000$S9KQdyFsnHzwijPEdLOsyj$GrlVUzMF7dEUD9JpsG1pVIvn+UKEI4LUI7U1jW9/Be4=",
        "first_name": "Profesional",
        "last_name": "Orientación",
        "role": "orientador",
    },
]

STUDENT_PROFILE_ID = "b7000000-0000-4000-8000-000000000001"
PENDING_POST_ID = "b7000000-0000-4000-8000-000000000002"
BOOKED_SLOT_ID = "b7000000-0000-4000-8000-000000000003"
OPEN_SLOT_ID = "b7000000-0000-4000-8000-000000000004"
RESERVATION_ID = "b7000000-0000-4000-8000-000000000005"


def seed_demo_workflows(apps, schema_editor):
    database = schema_editor.connection.alias
    User = apps.get_model("core", "User")
    Profile = apps.get_model("core", "AnonymousProfile")
    ForumPost = apps.get_model("core", "ForumPost")
    AppointmentSlot = apps.get_model("core", "AppointmentSlot")
    Reservation = apps.get_model("core", "Reservation")

    users = {}
    now = timezone.now()
    for entry in DEMO_USERS:
        user, created = User.objects.using(database).get_or_create(
            email=entry["email"],
            defaults={
                "password": entry["password"],
                "first_name": entry["first_name"],
                "last_name": entry["last_name"],
                "role": entry["role"],
                "email_verified": True,
                "is_active": True,
                "is_demo": True,
                "is_staff": False,
                "is_superuser": False,
                "date_joined": now,
                "created_at": now,
            },
        )
        if not user.is_demo:
            raise RuntimeError("A reserved demo account address is already in use.")
        if not created:
            user.password = entry["password"]
            user.first_name = entry["first_name"]
            user.last_name = entry["last_name"]
            user.role = entry["role"]
            user.email_verified = True
            user.is_active = True
            user.is_staff = False
            user.is_superuser = False
            user.save(
                using=database,
                update_fields=[
                    "password", "first_name", "last_name", "role",
                    "email_verified", "is_active", "is_staff", "is_superuser",
                ],
            )
        users[entry["role"]] = user

    student = users["student"]
    orientador = users["orientador"]
    profile, _ = Profile.objects.using(database).get_or_create(
        user=student,
        defaults={
            "id": uuid.UUID(STUDENT_PROFILE_ID),
            "public_alias": "CaminoTranquilo",
        },
    )

    ForumPost.objects.using(database).get_or_create(
        id=uuid.UUID(PENDING_POST_ID),
        defaults={
            "profile": profile,
            "title": "¿Cómo puedo organizar mis evaluaciones esta semana?",
            "content": "Se me juntaron varias fechas de entrega y quiero ordenar mis tiempos sin dejar de descansar. ¿Qué estrategias les han servido?",
            "category": "Organización",
            "moderation_state": "pending",
            "created_at": now,
            "updated_at": now,
        },
    )

    local_start = timezone.localtime(now + timedelta(days=7)).replace(
        hour=10, minute=0, second=0, microsecond=0,
    )
    booked_slot, _ = AppointmentSlot.objects.using(database).get_or_create(
        id=uuid.UUID(BOOKED_SLOT_ID),
        defaults={
            "orientador": orientador,
            "starts_at": local_start,
            "ends_at": local_start + timedelta(minutes=40),
            "service_label": "Orientación estudiantil",
            "is_open": False,
            "created_at": now,
        },
    )
    AppointmentSlot.objects.using(database).get_or_create(
        id=uuid.UUID(OPEN_SLOT_ID),
        defaults={
            "orientador": orientador,
            "starts_at": local_start + timedelta(days=2),
            "ends_at": local_start + timedelta(days=2, minutes=40),
            "service_label": "Orientación estudiantil",
            "is_open": True,
            "created_at": now,
        },
    )
    Reservation.objects.using(database).get_or_create(
        id=uuid.UUID(RESERVATION_ID),
        defaults={
            "user": student,
            "slot": booked_slot,
            "state": "confirmed",
            "created_at": now,
            "updated_at": now,
        },
    )


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0006_seed_demo_forum_threads"),
    ]

    operations = [
        migrations.RunPython(seed_demo_workflows, migrations.RunPython.noop),
    ]
