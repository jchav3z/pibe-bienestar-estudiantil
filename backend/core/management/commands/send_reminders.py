from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from core.models import Reservation
from core.views import send_reservation_notice


class Command(BaseCommand):
    help = "Envía recordatorios para reservas que ocurren dentro de las próximas 24 horas."

    def handle(self, *args, **options):
        now = timezone.now()
        upcoming = Reservation.objects.select_related("user", "slot").filter(
            state=Reservation.State.CONFIRMED,
            slot__starts_at__gt=now,
            slot__starts_at__lte=now + timedelta(hours=24),
            reminder_sent_at__isnull=True,
        )
        sent = 0
        failed = 0
        for reservation in upcoming:
            try:
                send_reservation_notice(reservation.user, reservation.slot, reminder=True)
            except Exception:
                failed += 1
                continue
            reservation.reminder_sent_at = timezone.now()
            reservation.save(update_fields=["reminder_sent_at"])
            sent += 1
        self.stdout.write(f"Recordatorios enviados: {sent}; pendientes por error de correo: {failed}.")
