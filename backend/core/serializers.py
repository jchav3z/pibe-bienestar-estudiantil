from django.conf import settings
from django.contrib.auth import authenticate, password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework import serializers

from .models import AppointmentSlot, ForumPost, MoodInstrument, Reservation, User


def public_user(user):
    alias = getattr(getattr(user, "anonymous_profile", None), "public_alias", "Estudiante")
    full_name = " ".join(part for part in [user.first_name.strip(), user.last_name.strip()] if part)
    return {
        "id": str(user.pk), "role": user.role, "role_label": user.get_role_display(),
        "alias": alias, "first_name": user.first_name, "last_name": user.last_name,
        "full_name": full_name, "email": user.email,
    }


class RegisterSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=150, trim_whitespace=True)
    last_name = serializers.CharField(max_length=150, trim_whitespace=True)
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)

    def validate_first_name(self, value):
        if not value.strip():
            raise serializers.ValidationError("Escribe tu nombre.")
        return value.strip()

    def validate_last_name(self, value):
        if not value.strip():
            raise serializers.ValidationError("Escribe tus apellidos.")
        return value.strip()

    def validate_email(self, value):
        value = value.strip().lower()
        domain = value.rsplit("@", 1)[-1]
        if not settings.ALLOWED_EMAIL_DOMAINS:
            raise serializers.ValidationError("El dominio institucional permitido aún no está configurado.")
        if domain not in settings.ALLOWED_EMAIL_DOMAINS:
            raise serializers.ValidationError("Usa el correo institucional habilitado para PIBE.")
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("No se pudo crear la cuenta con esos datos.")
        return value

    def validate_password(self, value):
        try:
            password_validation.validate_password(value)
        except DjangoValidationError as error:
            raise serializers.ValidationError(list(error.messages))
        return value


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        request = self.context.get("request")
        email = attrs["email"].strip().lower()
        user = authenticate(request=request, username=email, password=attrs["password"])
        if not user or not user.is_active or not user.email_verified:
            raise serializers.ValidationError("No se pudo iniciar sesión. Revisa tus datos o verifica tu correo.")
        attrs["user"] = user
        return attrs


class AccountNameSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=150, trim_whitespace=True)
    last_name = serializers.CharField(max_length=150, trim_whitespace=True)

    def validate_first_name(self, value):
        if not value.strip():
            raise serializers.ValidationError("Escribe tu nombre.")
        return value.strip()

    def validate_last_name(self, value):
        if not value.strip():
            raise serializers.ValidationError("Escribe tus apellidos.")
        return value.strip()


class SlotSerializer(serializers.ModelSerializer):
    orientador_alias = serializers.SerializerMethodField()

    class Meta:
        model = AppointmentSlot
        fields = ["id", "starts_at", "ends_at", "service_label", "orientador_alias"]
        read_only_fields = fields

    def get_orientador_alias(self, obj):
        profile = getattr(obj.orientador, "anonymous_profile", None)
        return profile.public_alias if profile else "Equipo de orientación"


class ReservationSerializer(serializers.ModelSerializer):
    slot = SlotSerializer(read_only=True)
    slot_id = serializers.UUIDField(write_only=True, required=False)
    state_label = serializers.CharField(source="get_state_display", read_only=True)

    class Meta:
        model = Reservation
        fields = ["id", "slot", "slot_id", "state", "state_label", "created_at"]
        read_only_fields = ["id", "slot", "state", "state_label", "created_at"]


class ForumPostSerializer(serializers.ModelSerializer):
    alias = serializers.CharField(source="profile.public_alias", read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    replies_count = serializers.IntegerField(default=0, read_only=True)
    parent_title = serializers.CharField(source="parent.title", read_only=True, allow_null=True)

    class Meta:
        model = ForumPost
        fields = ["id", "alias", "title", "content", "category", "created_at", "replies_count", "parent_title"]
        read_only_fields = ["id", "alias", "created_at", "replies_count", "parent_title"]

    def validate_title(self, value):
        if len(value.strip()) < 8:
            raise serializers.ValidationError("Escribe un título de al menos 8 caracteres.")
        return value.strip()

    def validate_content(self, value):
        value = value.strip()
        if len(value) < 20:
            raise serializers.ValidationError("Escribe un mensaje de al menos 20 caracteres.")
        return value


class ForumReplyCreateSerializer(serializers.Serializer):
    content = serializers.CharField(max_length=1000, trim_whitespace=True)

    def validate_content(self, value):
        value = value.strip()
        if len(value) < 8:
            raise serializers.ValidationError("Escribe una respuesta de al menos 8 caracteres.")
        return value


class ForumReplySerializer(serializers.ModelSerializer):
    alias = serializers.CharField(source="profile.public_alias", read_only=True)

    class Meta:
        model = ForumPost
        fields = ["id", "alias", "content", "created_at"]
        read_only_fields = fields


class MoodInstrumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = MoodInstrument
        fields = ["version", "questions"]
        read_only_fields = fields


class MoodSubmissionSerializer(serializers.Serializer):
    instrument_version = serializers.CharField(max_length=30)
    answers = serializers.DictField(child=serializers.CharField(max_length=40), allow_empty=False)

    def validate(self, attrs):
        instrument = MoodInstrument.objects.filter(
            version=attrs["instrument_version"], is_approved=True, is_published=True
        ).first()
        if not instrument:
            raise serializers.ValidationError("El instrumento no está disponible.")
        questions = instrument.questions
        expected = {str(question.get("id")) for question in questions}
        if not expected or set(attrs["answers"]) != expected:
            raise serializers.ValidationError("Completa las preguntas del instrumento vigente.")
        total = 0
        for question in questions:
            answer = attrs["answers"].get(str(question["id"]))
            options = {str(option["id"]): option for option in question.get("options", [])}
            if answer not in options:
                raise serializers.ValidationError("Una respuesta no corresponde al instrumento vigente.")
            try:
                total += int(options[answer]["score"])
            except (TypeError, ValueError, KeyError):
                raise serializers.ValidationError("La configuración del instrumento no es válida.")
        band = next((item for item in instrument.bands if item["min"] <= total <= item["max"]), None)
        if not band:
            raise serializers.ValidationError("El instrumento no tiene rangos de interpretación válidos.")
        attrs["instrument"] = instrument
        attrs["score"] = total
        attrs["band"] = band["label"]
        attrs["recommendation"] = band.get("recommendation", "")
        return attrs


def validate_slot_for_creation(slot, user):
    if user.role not in {User.Role.ORIENTADOR, User.Role.ADMIN_DAE}:
        raise serializers.ValidationError("Solo orientación puede publicar horarios.")
    if slot.starts_at <= timezone.now() or slot.ends_at <= slot.starts_at:
        raise serializers.ValidationError("El horario debe ser futuro y tener una duración válida.")
