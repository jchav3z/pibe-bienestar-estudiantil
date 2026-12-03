from datetime import timedelta

from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from .models import AnonymousProfile, AppointmentSlot, ForumPost, ModerationEvent, MoodResult, Reservation, User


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

    def test_public_forum_returns_only_visible_replies_under_their_thread(self):
        author_profile = AnonymousProfile.objects.create(user=self.student, public_alias="RitmoClaro")
        reply_profile = AnonymousProfile.objects.create(user=self.other_student, public_alias="PausaNorte")
        thread = ForumPost.objects.create(
            profile=author_profile,
            title="¿Cómo organizan las entregas?",
            content="Esta semana coinciden varias tareas y quiero ordenar por dónde empezar.",
            category="Organización",
            moderation_state=ForumPost.ModerationState.VISIBLE,
        )
        visible_reply = ForumPost.objects.create(
            profile=reply_profile,
            parent=thread,
            title="Respuesta",
            content="A mí me ayuda dividir cada trabajo en pasos pequeños.",
            category=thread.category,
            moderation_state=ForumPost.ModerationState.VISIBLE,
        )
        ForumPost.objects.create(
            profile=reply_profile,
            parent=thread,
            title="Respuesta",
            content="Esta respuesta todavía está en revisión por el equipo.",
            category=thread.category,
            moderation_state=ForumPost.ModerationState.PENDING,
        )

        feed = self.client.get("/api/forum/posts/")
        replies = self.client.get(f"/api/forum/posts/{thread.id}/replies/")

        self.assertEqual(feed.status_code, 200)
        self.assertEqual(replies.status_code, 200)
        row = next(item for item in feed.data if item["id"] == str(thread.id))
        self.assertEqual(row["replies_count"], 1)
        self.assertEqual([item["id"] for item in replies.data], [str(visible_reply.id)])
        self.assertEqual(replies.data[0]["alias"], "PausaNorte")

    def test_student_reply_is_saved_pending_moderation(self):
        profile = AnonymousProfile.objects.create(user=self.student, public_alias="RitmoClaro")
        thread = ForumPost.objects.create(
            profile=profile,
            title="¿Qué espacios tranquilos recomiendan?",
            content="Tengo un bloque entre clases y busco un lugar donde leer con calma.",
            category="Vida de campus",
            moderation_state=ForumPost.ModerationState.VISIBLE,
        )
        self.client.force_authenticate(user=self.other_student)

        response = self.client.post(
            f"/api/forum/posts/{thread.id}/replies/",
            {"content": "La biblioteca me sirve para concentrarme un rato."},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        reply = ForumPost.objects.get(id=response.data["id"])
        self.assertEqual(reply.parent_id, thread.id)
        self.assertEqual(reply.moderation_state, ForumPost.ModerationState.PENDING)


class DemoForumSeedTests(TestCase):
    def test_demo_threads_have_visible_replies_and_non_login_accounts(self):
        forum_users = User.objects.filter(email__startswith="demo-foro-", is_demo=True)
        threads = ForumPost.objects.filter(
            profile__user__in=forum_users,
            parent__isnull=True,
            moderation_state=ForumPost.ModerationState.VISIBLE,
        )
        replies = ForumPost.objects.filter(
            profile__user__in=forum_users,
            parent__isnull=False,
            moderation_state=ForumPost.ModerationState.VISIBLE,
        )

        self.assertEqual(forum_users.count(), 5)
        self.assertFalse(forum_users.filter(is_active=True).exists())
        self.assertTrue(all(not user.has_usable_password() for user in forum_users))
        self.assertEqual(threads.count(), 3)
        self.assertEqual(replies.count(), 6)
        self.assertTrue(all(thread.replies.filter(moderation_state=ForumPost.ModerationState.VISIBLE).count() == 2 for thread in threads))


class DemoRoleWorkflowTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_student_can_publish_and_dae_admin_can_moderate(self):
        student = User.objects.get(email="demo.estudiante@example.invalid")
        admin = User.objects.get(email="demo.dae@example.invalid")
        self.assertTrue(student.is_active and student.email_verified)
        self.assertTrue(admin.is_active and admin.email_verified)

        self.client.force_authenticate(user=student)
        created = self.client.post(
            "/api/forum/posts/",
            {
                "title": "¿Cómo ordenar varias entregas?",
                "content": "Tengo varias entregas esta semana y busco una forma práctica de organizarme.",
                "category": "Organización",
            },
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        post = ForumPost.objects.get(id=created.data["id"])
        self.assertEqual(post.moderation_state, ForumPost.ModerationState.PENDING)

        self.client.force_authenticate(user=admin)
        queue = self.client.get("/api/admin/moderation/")
        self.assertEqual(queue.status_code, 200)
        self.assertIn(str(post.id), {row["id"] for row in queue.data})
        decision = self.client.patch(
            f"/api/admin/moderation/{post.id}/",
            {"moderation_state": "visible", "reason": "Revisión completada según las normas."},
            format="json",
        )
        self.assertEqual(decision.status_code, 200)
        post.refresh_from_db()
        self.assertEqual(post.moderation_state, ForumPost.ModerationState.VISIBLE)
        self.assertTrue(ModerationEvent.objects.filter(post=post, moderator=admin).exists())

    def test_professional_can_see_agenda_slots_and_confirmed_reservation(self):
        orientador = User.objects.get(email="demo.orientador@example.invalid")
        self.assertTrue(orientador.is_active and orientador.email_verified)
        self.client.force_authenticate(user=orientador)

        reservations = self.client.get("/api/staff/reservations/")
        slots = self.client.get("/api/slots/staff/")
        self.assertEqual(reservations.status_code, 200)
        self.assertEqual(slots.status_code, 200)
        self.assertTrue(any(item["student_email"] == "demo.estudiante@example.invalid" for item in reservations.data))
        self.assertEqual(len(slots.data), 2)
        self.assertTrue(any(slot["service_label"] == "Orientación estudiantil" for slot in slots.data))
