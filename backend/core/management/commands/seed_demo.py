import secrets
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from core.models import AnonymousProfile, AppointmentSlot, ForumPost, UsageEvent, User


class Command(BaseCommand):
    help = "Crea datos sintéticos para mostrar PIBE en un entorno local DEBUG."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed_demo solo se permite cuando DJANGO_DEBUG=true.")

        password = settings.PIBE_DEMO_PASSWORD if hasattr(settings, "PIBE_DEMO_PASSWORD") and settings.PIBE_DEMO_PASSWORD else secrets.token_urlsafe(18)
        student, _ = User.objects.get_or_create(
            email="estudiante.demo@pibe.local",
            defaults={"role": User.Role.STUDENT, "first_name": "Estudiante", "last_name": "Demo", "is_active": True, "email_verified": True},
        )
        student.role = User.Role.STUDENT
        student.first_name = "Estudiante"
        student.last_name = "Demo"
        student.is_active = True
        student.email_verified = True
        student.set_password(password)
        student.save()

        staff, _ = User.objects.get_or_create(
            email="equipo.demo@pibe.local",
            defaults={"role": User.Role.ADMIN_DAE, "first_name": "Equipo", "last_name": "PIBE", "is_active": True, "email_verified": True, "is_staff": True, "is_superuser": True},
        )
        staff.role = User.Role.ADMIN_DAE
        staff.first_name = "Equipo"
        staff.last_name = "PIBE"
        staff.is_active = True
        staff.email_verified = True
        staff.is_staff = True
        staff.is_superuser = True
        staff.set_password(password)
        staff.save()

        for user, alias in [(student, "Brújula tranquila"), (staff, "Equipo PIBE")]:
            AnonymousProfile.objects.get_or_create(user=user, defaults={"public_alias": alias})

        now = timezone.localtime()
        for index in range(4):
            starts = (now + timedelta(days=index + 1)).replace(hour=10 + index, minute=0, second=0, microsecond=0)
            ends = starts + timedelta(minutes=40)
            AppointmentSlot.objects.get_or_create(
                orientador=staff,
                starts_at=starts,
                ends_at=ends,
                defaults={"service_label": "Orientación psicoacadémica", "is_open": True},
            )

        examples = [
            ("Organización", "¿Cómo se organizan cuando se juntan varias entregas?", "Estoy buscando ideas sencillas para ordenar las tareas de la semana y coordinar mejor los trabajos en grupo."),
            ("Vida de campus", "¿Conocen espacios tranquilos para estudiar?", "Sería útil tener información clara sobre espacios disponibles para estudiar y descansar entre clases."),
            ("Acompañamiento", "¿Dónde puedo conocer las opciones de apoyo?", "Me gustaría saber dónde encontrar información sobre apoyo estudiantil y cómo pedir orientación."),
        ]
        profile = student.anonymous_profile
        for category, title, content in examples:
            ForumPost.objects.get_or_create(
                profile=profile,
                title=title,
                defaults={"content": content, "category": category, "moderation_state": ForumPost.ModerationState.VISIBLE},
            )

        if not UsageEvent.objects.exists():
            for kind in [UsageEvent.Kind.SESSION, UsageEvent.Kind.FORUM_OPENED, UsageEvent.Kind.BOOKING_OPENED] * 4:
                UsageEvent.objects.create(kind=kind)

        self.stdout.write(self.style.SUCCESS("Datos sintéticos creados. No se generaron resultados de autodiagnóstico."))
        self.stdout.write("Acceso estudiante: estudiante.demo@pibe.local")
        self.stdout.write("Acceso administrador: equipo.demo@pibe.local")
        self.stdout.write(f"Contraseña temporal local (ambos usuarios): {password}")
