import uuid

from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone


class PIBEUserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("El correo electrónico es obligatorio.")
        email = self.normalize_email(email).lower()
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("role", self.model.Role.ADMIN_DAE)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Un superusuario debe tener is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Un superusuario debe tener is_superuser=True.")
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    class Role(models.TextChoices):
        STUDENT = "student", "Estudiante"
        ORIENTADOR = "orientador", "Orientador"
        ADMIN_DAE = "admin_dae", "Administrador DAE"

    username = None
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STUDENT)
    email_verified = models.BooleanField(default=False)
    is_demo = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    objects = PIBEUserManager()

    def __str__(self):
        return self.email


class AnonymousProfile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="anonymous_profile")
    public_alias = models.CharField(max_length=50, unique=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.public_alias


class MoodInstrument(models.Model):
    """A versioned instrument. No instrument is seeded or enabled by default."""
    version = models.CharField(max_length=30, unique=True)
    questions = models.JSONField(default=list)
    bands = models.JSONField(default=list)
    is_approved = models.BooleanField(default=False)
    is_published = models.BooleanField(default=False)
    approval_reference = models.CharField(max_length=255, blank=True)
    approved_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="approved_instruments")
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]

    def clean(self):
        if self.is_published and not self.is_approved:
            raise ValidationError({"is_published": "Solo puedes publicar un instrumento aprobado."})
        if self.is_approved:
            if not self.approval_reference.strip() or not self.approved_by_id or not self.approved_at:
                raise ValidationError("Registra referencia, responsable y fecha antes de aprobar el instrumento.")
            if self.approved_by.role != User.Role.ADMIN_DAE and not self.approved_by.is_superuser:
                raise ValidationError({"approved_by": "La aprobación debe registrarla una cuenta DAE autorizada."})

    def __str__(self):
        return f"Instrumento {self.version}"


class MoodResult(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    profile = models.ForeignKey(AnonymousProfile, on_delete=models.PROTECT, related_name="mood_results")
    instrument_version = models.CharField(max_length=30)
    score = models.SmallIntegerField()
    band = models.CharField(max_length=30)
    submitted_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-submitted_at"]


class AppointmentSlot(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    orientador = models.ForeignKey(User, on_delete=models.PROTECT, related_name="appointment_slots")
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    service_label = models.CharField(max_length=80, default="Orientación psicoacadémica")
    is_open = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["starts_at"]
        constraints = [models.CheckConstraint(condition=Q(ends_at__gt=models.F("starts_at")), name="slot_end_after_start")]


class Reservation(models.Model):
    class State(models.TextChoices):
        PENDING = "pending", "Pendiente"
        CONFIRMED = "confirmed", "Confirmada"
        CANCELLED = "cancelled", "Cancelada"
        ATTENDED = "attended", "Atendida"
        NO_SHOW = "no_show", "No asistió"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.PROTECT, related_name="reservations")
    slot = models.ForeignKey(AppointmentSlot, on_delete=models.PROTECT, related_name="reservations")
    state = models.CharField(max_length=20, choices=State.choices, default=State.CONFIRMED)
    reminder_sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["slot__starts_at"]
        constraints = [models.UniqueConstraint(fields=["slot"], condition=Q(state__in=["pending", "confirmed"]), name="one_active_reservation_per_slot")]


class ForumPost(models.Model):
    class ModerationState(models.TextChoices):
        PENDING = "pending", "Pendiente"
        VISIBLE = "visible", "Visible"
        REPORTED = "reported", "Reportada"
        HIDDEN = "hidden", "Oculta"
        REMOVED = "removed", "Retirada"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    profile = models.ForeignKey(AnonymousProfile, on_delete=models.PROTECT, related_name="forum_posts")
    parent = models.ForeignKey("self", on_delete=models.CASCADE, null=True, blank=True, related_name="replies")
    title = models.CharField(max_length=140)
    content = models.TextField(max_length=1600)
    category = models.CharField(max_length=40, default="Acompañamiento")
    moderation_state = models.CharField(max_length=20, choices=ModerationState.choices, default=ModerationState.PENDING)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]


class ForumReport(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    post = models.ForeignKey(ForumPost, on_delete=models.PROTECT, related_name="reports")
    profile = models.ForeignKey(AnonymousProfile, on_delete=models.PROTECT, related_name="forum_reports")
    reason = models.CharField(max_length=300)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["post", "profile"], name="one_report_per_profile_post")]


class ModerationEvent(models.Model):
    post = models.ForeignKey(ForumPost, on_delete=models.PROTECT, related_name="moderation_events")
    moderator = models.ForeignKey(User, on_delete=models.PROTECT, related_name="moderation_events")
    previous_state = models.CharField(max_length=20)
    new_state = models.CharField(max_length=20, choices=ForumPost.ModerationState.choices)
    reason = models.CharField(max_length=300)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]


class UsageEvent(models.Model):
    class Kind(models.TextChoices):
        SESSION = "session", "Sesión"
        MOOD_STARTED = "mood_started", "Autodiagnóstico iniciado"
        MOOD_COMPLETED = "mood_completed", "Autodiagnóstico finalizado"
        BOOKING_OPENED = "booking_opened", "Agendamiento abierto"
        BOOKING_CREATED = "booking_created", "Reserva creada"
        FORUM_OPENED = "forum_opened", "Foro consultado"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    kind = models.CharField(max_length=30, choices=Kind.choices)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)
    # No user/profile foreign key or free-text metadata: metrics remain aggregate-only.

    class Meta:
        ordering = ["-created_at"]
