from datetime import timedelta

from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from .models import AppointmentSlot, MoodResult, Reservation, User


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    DEFAULT_FROM_EMAIL="PIBE <demo@example.test>",
    ALLOWED_EMAIL_DOMAINS=["pibe.local"],
)
class AppointmentAndWellbeingApiTests(TestCase):
    def setUp(self):
        self.student = User.objects.create_user(
            email="student.one@pibe.local",
            password="Demo-pass-12345",
            first_name="Estudiante",
            last_name="Uno",
            role=User.Role.STUDENT,
            is_active=True,
            email_verified=True,
        )
        self.other_student = User.objects.create_user(
            email="student.two@pibe.local",
            password="Demo-pass-12345",
            first_name="Estudiante",
            last_name="Dos",
            role=User.Role.STUDENT,
            is_active=True,
            email_verified=True,
        )
        self.orientador = User.objects.create_user(
            email="staff@pibe.local",
            password="Demo-pass-12345",
            first_name="Equipo",
            last_name="Orientación",
            role=User.Role.ORIENTADOR,
            is_active=True,
            email_verified=True,
        )
        starts_at = timezone.now() + timedelta(days=3)
        self.slot = AppointmentSlot.objects.create(
            orientador=self.orientador,
            starts_at=starts_at,
            ends_at=starts_at + timedelta(minutes=40),
            service_label="Orientación de prueba",
        )
        self.client = APIClient()

    def test_registration_creates_an_unverified_student_account(self):
        response = self.client.post(
            "/api/auth/register/",
            {
                "first_name": "Nueva",
                "last_name": "Estudiante",
                "email": "new.student@pibe.local",
                "password": "DemoPass-ABC-2468",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        user = User.objects.get(email="new.student@pibe.local")
        self.assertFalse(user.is_active)
        self.assertFalse(user.email_verified)
        self.assertEqual(user.role, User.Role.STUDENT)

    def test_student_can_reserve_available_slot(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.post(
            "/api/reservations/",
            {"slot_id": str(self.slot.id)},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["slot"]["id"], str(self.slot.id))
        self.assertEqual(Reservation.objects.filter(slot=self.slot).count(), 1)
        self.assertEqual(MoodResult.objects.count(), 0)

    def test_second_student_cannot_book_the_same_active_slot(self):
        Reservation.objects.create(user=self.student, slot=self.slot)
        self.client.force_authenticate(user=self.other_student)

        response = self.client.post(
            "/api/reservations/",
            {"slot_id": str(self.slot.id)},
            format="json",
        )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(Reservation.objects.filter(slot=self.slot).count(), 1)

    def test_student_cannot_cancel_a_reservation_with_less_than_24_hours(self):
        soon_slot = AppointmentSlot.objects.create(
            orientador=self.orientador,
            starts_at=timezone.now() + timedelta(hours=6),
            ends_at=timezone.now() + timedelta(hours=7),
            service_label="Orientación de prueba",
        )
        reservation = Reservation.objects.create(user=self.student, slot=soon_slot)
        self.client.force_authenticate(user=self.student)

        response = self.client.post(
            f"/api/reservations/{reservation.id}/action/",
            {"action": "cancel"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        reservation.refresh_from_db()
        self.assertEqual(reservation.state, Reservation.State.CONFIRMED)

    @override_settings(MOOD_INSTRUMENT_ENABLED=False)
    def test_unapproved_wellbeing_instrument_stays_disabled(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.get("/api/mood/instrument/")
        submission = self.client.post("/api/mood/instrument/", {}, format="json")

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["enabled"])
        self.assertEqual(submission.status_code, 409)
        self.assertEqual(MoodResult.objects.count(), 0)
