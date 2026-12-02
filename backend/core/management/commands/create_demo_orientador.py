import secrets
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from core.models import AnonymousProfile, AppointmentSlot, Reservation, User


class Command(BaseCommand):
    help = "Provisiona una cuenta local de demostración para el rol orientador."

    email = "profesional.demo@pibe.local"

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Esta cuenta de demostración solo se permite cuando DJANGO_DEBUG=true.")

        user, created = User.objects.get_or_create(
            email=self.email,
            defaults={
                "role": User.Role.ORIENTADOR,
                "first_name": "Profesional",
                "last_name": "Demo",
                "is_active": True,
                "email_verified": True,
            },
        )
        if not created and user.role != User.Role.ORIENTADOR:
            raise CommandError(f"{self.email} ya existe con otro rol; no se modificó la cuenta.")

        user.first_name = "Profesional"
        user.last_name = "Demo"
        user.is_active = True
        user.email_verified = True
        password = None
        if created:
            password = secrets.token_urlsafe(18)
            user.set_password(password)
        user.save()

        AnonymousProfile.objects.get_or_create(user=user, defaults={"public_alias": "Orientación PIBE"})

        # Reassign only unused synthetic slots previously created for the demo DAE user.
        demo_dae = User.objects.filter(email="equipo.demo@pibe.local", role=User.Role.ADMIN_DAE).first()
        if demo_dae:
            AppointmentSlot.objects.filter(
                orientador=demo_dae,
                service_label="Orientación psicoacadémica",
                reservations__isnull=True,
            ).update(orientador=user)

        now = timezone.localtime()
        for index in range(4):
            starts = (now + timedelta(days=index + 1)).replace(hour=10 + index, minute=0, second=0, microsecond=0)
            ends = starts + timedelta(minutes=40)
            AppointmentSlot.objects.get_or_create(
                orientador=user,
                starts_at=starts,
                ends_at=ends,
                defaults={"service_label": "Orientación psicoacadémica", "is_open": True},
            )

        self.stdout.write(self.style.SUCCESS("Cuenta local de profesional de orientación disponible."))
        self.stdout.write(f"Correo: {self.email}")
        if password:
            self.stdout.write(f"Contraseña temporal de demostración: {password}")
        else:
            self.stdout.write("La cuenta ya existía; se conservó su contraseña actual.")
        self.stdout.write("Rol: Orientador. Acceso limitado a su agenda y reservas asignadas.")
