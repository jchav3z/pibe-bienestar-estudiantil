import uuid
from datetime import timedelta

from django.contrib.auth.hashers import make_password
from django.db import migrations, models
import django.db.models.deletion
from django.utils import timezone


THREADS = [
    {
        "id": "b6000000-0000-4000-8000-000000000001",
        "alias": "EntreRamos",
        "title": "¿Cómo priorizan cuando se juntan varias entregas?",
        "content": "Esta semana coinciden dos trabajos y una prueba. ¿Qué método les sirve para ordenar lo urgente y reservar un rato para descansar?",
        "category": "Organización",
        "days_ago": 5,
        "replies": [
            {
                "id": "b6000000-0000-4000-8000-000000000011",
                "alias": "CuadernoAzul",
                "content": "Hago una lista corta y elijo una tarea concreta para empezar. Separar cada trabajo en pasos pequeños me ayuda a ver por dónde seguir.",
                "hours_after": 12,
            },
            {
                "id": "b6000000-0000-4000-8000-000000000012",
                "alias": "PausaBreve",
                "content": "A mí me sirve reservar algunos bloques y dejar pausas entre medio. El directorio también muestra alternativas de orientación si quieres conocerlas.",
                "hours_after": 26,
            },
        ],
    },
    {
        "id": "b6000000-0000-4000-8000-000000000002",
        "alias": "BrisaDeCampus",
        "title": "¿Qué espacios tranquilos recomiendan entre clases?",
        "content": "Tengo un bloque largo entre ramos y busco un lugar donde estudiar o hacer una pausa sin sentir que tengo que aprovechar cada minuto. ¿Qué lugares les gustan?",
        "category": "Vida de campus",
        "days_ago": 3,
        "replies": [
            {
                "id": "b6000000-0000-4000-8000-000000000021",
                "alias": "EntreRamos",
                "content": "La biblioteca me funciona para concentrarme. Cuando quiero despejarme, camino un poco por el patio antes de volver.",
                "hours_after": 10,
            },
            {
                "id": "b6000000-0000-4000-8000-000000000022",
                "alias": "TintaVerde",
                "content": "También prefiero alternar: un rato de lectura y luego estirar las piernas. Así el bloque se siente menos pesado.",
                "hours_after": 22,
            },
        ],
    },
    {
        "id": "b6000000-0000-4000-8000-000000000003",
        "alias": "CuadernoAzul",
        "title": "¿Cómo dieron el primer paso para pedir orientación?",
        "content": "Me gustaría conocer mejor las alternativas de apoyo que existen en el campus, pero no sé con qué pregunta partir. ¿Se puede consultar primero solo para pedir información?",
        "category": "Acompañamiento",
        "days_ago": 2,
        "replies": [
            {
                "id": "b6000000-0000-4000-8000-000000000031",
                "alias": "PausaBreve",
                "content": "Sí, puedes comenzar preguntando cómo funciona la atención y qué opciones hay. No tienes que decidir nada en esa primera consulta.",
                "hours_after": 8,
            },
            {
                "id": "b6000000-0000-4000-8000-000000000032",
                "alias": "BrisaDeCampus",
                "content": "Yo revisaría primero el directorio y anotaría lo que quieres consultar. Tener las alternativas a la vista ayuda a empezar con calma.",
                "hours_after": 20,
            },
        ],
    },
]


ALIASES = {
    "EntreRamos": "demo-foro-1@example.invalid",
    "BrisaDeCampus": "demo-foro-2@example.invalid",
    "CuadernoAzul": "demo-foro-3@example.invalid",
    "PausaBreve": "demo-foro-4@example.invalid",
    "TintaVerde": "demo-foro-5@example.invalid",
}


def seed_demo_threads(apps, schema_editor):
    database = schema_editor.connection.alias
    User = apps.get_model("core", "User")
    Profile = apps.get_model("core", "AnonymousProfile")
    ForumPost = apps.get_model("core", "ForumPost")
    profiles = {}

    for alias, email in ALIASES.items():
        user, created = User.objects.using(database).get_or_create(
            email=email,
            defaults={
                "first_name": "Perfil",
                "last_name": "de foro",
                "role": "student",
                "email_verified": False,
                "is_active": False,
                "is_demo": True,
            },
        )
        if not user.is_demo:
            raise RuntimeError("A reserved demo account address is already in use.")
        if created:
            user.password = make_password(None)
            user.save(using=database, update_fields=["password"])
        profile, _ = Profile.objects.using(database).get_or_create(
            user=user,
            defaults={"public_alias": alias},
        )
        profiles[alias] = profile

    now = timezone.now()
    for thread in THREADS:
        parent, _ = ForumPost.objects.using(database).get_or_create(
            id=uuid.UUID(thread["id"]),
            defaults={
                "profile": profiles[thread["alias"]],
                "title": thread["title"],
                "content": thread["content"],
                "category": thread["category"],
                "moderation_state": "visible",
                "created_at": now - timedelta(days=thread["days_ago"]),
            },
        )
        for reply in thread["replies"]:
            ForumPost.objects.using(database).get_or_create(
                id=uuid.UUID(reply["id"]),
                defaults={
                    "profile": profiles[reply["alias"]],
                    "parent": parent,
                    "title": "Respuesta",
                    "content": reply["content"],
                    "category": thread["category"],
                    "moderation_state": "visible",
                    "created_at": now - timedelta(days=thread["days_ago"]) + timedelta(hours=reply["hours_after"]),
                },
            )


def remove_demo_threads(apps, schema_editor):
    database = schema_editor.connection.alias
    ForumPost = apps.get_model("core", "ForumPost")
    Profile = apps.get_model("core", "AnonymousProfile")
    User = apps.get_model("core", "User")
    demo_users = User.objects.using(database).filter(email__in=list(ALIASES.values()), is_demo=True)
    demo_profiles = Profile.objects.using(database).filter(user__in=demo_users)
    ForumPost.objects.using(database).filter(profile__in=demo_profiles).delete()
    demo_profiles.delete()
    demo_users.delete()


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0004_enable_rls_on_public_join_tables"),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="is_demo",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="forumpost",
            name="parent",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="replies",
                to="core.forumpost",
            ),
        ),
        migrations.RunPython(seed_demo_threads, remove_demo_threads),
    ]
