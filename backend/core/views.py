import csv
import secrets
import uuid
from datetime import timedelta
from io import StringIO

from django.conf import settings
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.db.models import CharField, Count, Q
from django.db.models.functions import Cast, TruncMonth
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from django.utils.decorators import method_decorator
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from .models import (
    AnonymousProfile, AppointmentSlot, ForumPost, ForumReport, MoodInstrument,
    MoodResult, ModerationEvent, Reservation, UsageEvent, User,
)
from .permissions import IsDaeAdmin, IsOrientationStaff, IsStudent
from .serializers import (
    AccountNameSerializer, ForumPostSerializer, ForumReplyCreateSerializer, ForumReplySerializer,
    LoginSerializer, MoodInstrumentSerializer, MoodSubmissionSerializer, RegisterSerializer, ReservationSerializer,
    SlotSerializer, public_user, validate_slot_for_creation,
)

UserModel = get_user_model()


def ensure_profile(user):
    profile = getattr(user, "anonymous_profile", None)
    if profile:
        return profile
    for _ in range(5):
        alias = f"Compañero-{secrets.token_hex(2).upper()}"
        try:
            return AnonymousProfile.objects.create(user=user, public_alias=alias)
        except IntegrityError:
            continue
    return AnonymousProfile.objects.create(user=user, public_alias=f"Estudiante-{uuid.uuid4().hex[:8]}")


def send_verification(user, request):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    verify_url = f"{request.scheme}://{request.get_host()}/api/auth/verify/{uid}/{token}/"
    send_mail(
        "Verifica tu correo para PIBE",
        f"Para activar tu cuenta, abre este enlace: {verify_url}\n\nSi no solicitaste crear una cuenta, ignora este mensaje.",
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
        fail_silently=False,
    )


def send_reservation_notice(user, slot, reminder=False):
    title = "Recordatorio de tu orientación PIBE" if reminder else "Confirmación de orientación PIBE"
    when = timezone.localtime(slot.starts_at).strftime("%d/%m/%Y a las %H:%M")
    intro = "Te recordamos" if reminder else "Tu hora de orientación quedó confirmada"
    send_mail(
        title,
        f"{intro} para {when}. Si necesitas cambiarla, ingresa a tu espacio PIBE.\n\nEste correo no incluye información sobre resultados de bienestar.",
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
        fail_silently=False,
    )


@api_view(["GET"])
@permission_classes([AllowAny])
@ensure_csrf_cookie
def csrf_cookie(request):
    from django.middleware.csrf import get_token
    return Response({"csrfToken": get_token(request)})


@api_view(["GET"])
@permission_classes([AllowAny])
@throttle_classes([])
def health(request):
    return Response({"status": "ok", "service": "pibe-api", "interactive": True})


@method_decorator(csrf_protect, name="dispatch")
class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AnonRateThrottle]
    throttle_scope = "register"

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = UserModel.objects.create_user(
            email=serializer.validated_data["email"],
            password=serializer.validated_data["password"],
            first_name=serializer.validated_data["first_name"],
            last_name=serializer.validated_data["last_name"],
            role=User.Role.STUDENT,
            email_verified=False,
            is_active=False,
        )
        ensure_profile(user)
        try:
            send_verification(user, request)
        except Exception:
            # Do not expose mail provider details or email address in the API response.
            return Response({"detail": "La cuenta quedó pendiente de verificación. Solicita un nuevo correo de activación."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response({"detail": "Te enviamos un enlace para verificar tu correo institucional."}, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([AnonRateThrottle])
@csrf_protect
def resend_verification(request):
    email = str(request.data.get("email", "")).strip().lower()
    if email:
        user = UserModel.objects.filter(email__iexact=email, is_active=False).first()
        if user:
            try:
                send_verification(user, request)
            except Exception:
                pass
    return Response({"detail": "Si la cuenta puede activarse, enviaremos un enlace al correo registrado."})


@api_view(["GET"])
@permission_classes([AllowAny])
def verify_email(request, uidb64, token):
    try:
        user_id = force_str(urlsafe_base64_decode(uidb64))
        user = UserModel.objects.get(pk=user_id, is_active=False)
    except (TypeError, ValueError, OverflowError, UserModel.DoesNotExist):
        return redirect(f"{settings.FRONTEND_URL}/?verification=invalid#login")
    if not default_token_generator.check_token(user, token):
        return redirect(f"{settings.FRONTEND_URL}/?verification=invalid#login")
    user.email_verified = True
    user.is_active = True
    user.save(update_fields=["email_verified", "is_active"])
    ensure_profile(user)
    return redirect(f"{settings.FRONTEND_URL}/?verification=success#login")


@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AnonRateThrottle]

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        login(request, user)
        ensure_profile(user)
        UsageEvent.objects.create(kind=UsageEvent.Kind.SESSION)
        return Response({"user": public_user(user)})


@method_decorator(csrf_protect, name="dispatch")
class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class CurrentUserView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"user": public_user(request.user)})

    def patch(self, request):
        serializer = AccountNameSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        request.user.first_name = serializer.validated_data["first_name"]
        request.user.last_name = serializer.validated_data["last_name"]
        request.user.save(update_fields=["first_name", "last_name"])
        return Response({"user": public_user(request.user)})


class MoodInstrumentView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def get(self, request):
        if not settings.MOOD_INSTRUMENT_ENABLED:
            return Response({"enabled": False, "reason": "pending_approval"})
        instrument = MoodInstrument.objects.filter(is_approved=True, is_published=True).first()
        if not instrument:
            return Response({"enabled": False, "reason": "not_configured"})
        return Response({"enabled": True, "instrument": MoodInstrumentSerializer(instrument).data})

    def post(self, request):
        if not settings.MOOD_INSTRUMENT_ENABLED:
            return Response({"detail": "El instrumento aún no está habilitado para uso."}, status=status.HTTP_409_CONFLICT)
        serializer = MoodSubmissionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        profile = ensure_profile(request.user)
        result = MoodResult.objects.create(
            profile=profile,
            instrument_version=serializer.validated_data["instrument"].version,
            score=serializer.validated_data["score"],
            band=serializer.validated_data["band"],
        )
        UsageEvent.objects.create(kind=UsageEvent.Kind.MOOD_COMPLETED)
        return Response({
            "id": str(result.id),
            "score": result.score,
            "band": result.band,
            "recommendation": serializer.validated_data["recommendation"],
            "clinical_diagnosis": False,
        }, status=status.HTTP_201_CREATED)


class MoodHistoryView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def get(self, request):
        profile = ensure_profile(request.user)
        results = MoodResult.objects.filter(profile=profile).values("id", "score", "band", "instrument_version", "submitted_at")[:30]
        return Response(list(results))


class SlotListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        reserved = Reservation.objects.filter(state__in=[Reservation.State.PENDING, Reservation.State.CONFIRMED]).values_list("slot_id", flat=True)
        slots = AppointmentSlot.objects.filter(is_open=True, starts_at__gt=timezone.now()).exclude(id__in=reserved)
        return Response(SlotSerializer(slots, many=True).data)

    def post(self, request):
        if request.user.role not in {User.Role.ORIENTADOR, User.Role.ADMIN_DAE}:
            raise PermissionDenied("No tienes permiso para publicar horarios.")
        serializer = SlotSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        starts_at = request.data.get("starts_at")
        ends_at = request.data.get("ends_at")
        from django.utils.dateparse import parse_datetime
        from rest_framework import serializers as drf_serializers
        start_value, end_value = parse_datetime(starts_at or ""), parse_datetime(ends_at or "")
        if not start_value or not end_value:
            raise drf_serializers.ValidationError("Indica el inicio y el término del horario.")
        if timezone.is_naive(start_value):
            start_value = timezone.make_aware(start_value, timezone.get_current_timezone())
        if timezone.is_naive(end_value):
            end_value = timezone.make_aware(end_value, timezone.get_current_timezone())
        service_label = str(request.data.get("service_label", "Orientación psicoacadémica")).strip()
        if not service_label or len(service_label) > 80:
            raise drf_serializers.ValidationError({"service_label": "Escribe un nombre de hasta 80 caracteres."})
        slot = AppointmentSlot(
            orientador=request.user,
            starts_at=start_value,
            ends_at=end_value,
            service_label=service_label,
        )
        validate_slot_for_creation(slot, request.user)
        slot.save()
        return Response(SlotSerializer(slot).data, status=status.HTTP_201_CREATED)


class ReservationListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def get(self, request):
        return Response(ReservationSerializer(request.user.reservations.select_related("slot", "slot__orientador"), many=True).data)

    def post(self, request):
        if not request.user.first_name.strip() or not request.user.last_name.strip():
            return Response({"detail": "Completa tu nombre y apellidos en tu cuenta antes de reservar."}, status=status.HTTP_400_BAD_REQUEST)
        serializer = ReservationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        slot_id = serializer.validated_data.get("slot_id")
        if not slot_id:
            return Response({"slot_id": ["Selecciona un horario."]}, status=status.HTTP_400_BAD_REQUEST)
        try:
            with transaction.atomic():
                slot = AppointmentSlot.objects.select_for_update().get(id=slot_id, is_open=True, starts_at__gt=timezone.now())
                active_exists = Reservation.objects.filter(slot=slot, state__in=[Reservation.State.PENDING, Reservation.State.CONFIRMED]).exists()
                if active_exists:
                    return Response({"detail": "Ese horario acaba de ocuparse. Actualiza la agenda para ver otras opciones."}, status=status.HTTP_409_CONFLICT)
                reservation = Reservation.objects.create(user=request.user, slot=slot)
                UsageEvent.objects.create(kind=UsageEvent.Kind.BOOKING_CREATED)
        except (AppointmentSlot.DoesNotExist, IntegrityError):
            return Response({"detail": "Ese horario ya no está disponible."}, status=status.HTTP_409_CONFLICT)
        try:
            send_reservation_notice(request.user, reservation.slot)
            notice_sent = True
        except Exception:
            notice_sent = False
        data = ReservationSerializer(reservation).data
        data["notification_sent"] = notice_sent
        return Response(data, status=status.HTTP_201_CREATED)


class ReservationActionView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def post(self, request, reservation_id):
        action = request.data.get("action")
        with transaction.atomic():
            reservation = get_object_or_404(Reservation.objects.select_for_update().select_related("slot"), id=reservation_id, user=request.user)
            if reservation.state not in {Reservation.State.PENDING, Reservation.State.CONFIRMED}:
                return Response({"detail": "La reserva ya no está activa."}, status=status.HTTP_409_CONFLICT)
            if reservation.slot.starts_at - timezone.now() < timedelta(hours=24):
                return Response({"detail": "Los cambios deben solicitarse con al menos 24 horas de anticipación."}, status=status.HTTP_400_BAD_REQUEST)
            if action == "cancel":
                reservation.state = Reservation.State.CANCELLED
                reservation.save(update_fields=["state", "updated_at"])
                return Response(ReservationSerializer(reservation).data)
            if action == "reschedule":
                new_slot_id = request.data.get("slot_id")
                if not new_slot_id:
                    return Response({"slot_id": ["Selecciona un nuevo horario."]}, status=status.HTTP_400_BAD_REQUEST)
                try:
                    new_slot = AppointmentSlot.objects.select_for_update().get(id=new_slot_id, is_open=True, starts_at__gt=timezone.now())
                except (AppointmentSlot.DoesNotExist, ValueError):
                    return Response({"detail": "El nuevo horario no está disponible."}, status=status.HTTP_409_CONFLICT)
                if Reservation.objects.filter(slot=new_slot, state__in=[Reservation.State.PENDING, Reservation.State.CONFIRMED]).exists():
                    return Response({"detail": "Ese horario acaba de ocuparse. Elige otro."}, status=status.HTTP_409_CONFLICT)
                reservation.state = Reservation.State.CANCELLED
                reservation.save(update_fields=["state", "updated_at"])
                replacement = Reservation.objects.create(user=request.user, slot=new_slot)
                transaction.on_commit(lambda: send_reservation_notice(request.user, new_slot), robust=True)
                return Response(ReservationSerializer(replacement).data, status=status.HTTP_201_CREATED)
        return Response({"detail": "Acción no reconocida."}, status=status.HTTP_400_BAD_REQUEST)


class StaffReservationView(APIView):
    permission_classes = [IsAuthenticated, IsOrientationStaff]

    def get(self, request):
        reservations = Reservation.objects.select_related("user", "slot", "slot__orientador")
        if request.user.role == User.Role.ORIENTADOR:
            reservations = reservations.filter(slot__orientador=request.user)
        rows = [{
            "id": str(item.id),
            "starts_at": item.slot.starts_at,
            "ends_at": item.slot.ends_at,
            "service_label": item.slot.service_label,
            "state": item.state,
            "student_name": " ".join(part for part in [item.user.first_name.strip(), item.user.last_name.strip()] if part),
            "student_email": item.user.email,
        } for item in reservations.order_by("slot__starts_at")]
        return Response(rows)

    def patch(self, request, reservation_id=None):
        if not reservation_id:
            return Response({"detail": "Indica la reserva que quieres actualizar."}, status=status.HTTP_400_BAD_REQUEST)
        next_state = request.data.get("state")
        if next_state not in {Reservation.State.ATTENDED, Reservation.State.NO_SHOW}:
            return Response({"state": ["Selecciona una asistencia válida."]}, status=status.HTTP_400_BAD_REQUEST)
        reservation = get_object_or_404(Reservation.objects.select_related("slot"), id=reservation_id)
        if request.user.role == User.Role.ORIENTADOR and reservation.slot.orientador_id != request.user.id:
            raise PermissionDenied("No tienes permiso para modificar esta reserva.")
        if reservation.state != Reservation.State.CONFIRMED:
            return Response({"detail": "Solo puedes marcar reservas confirmadas."}, status=status.HTTP_409_CONFLICT)
        reservation.state = next_state
        reservation.save(update_fields=["state", "updated_at"])
        return Response({"id": str(reservation.id), "state": reservation.state})


class ForumPostListCreateView(APIView):
    def get_permissions(self):
        return [AllowAny()] if self.request.method == "GET" else [IsAuthenticated(), IsStudent()]

    def get(self, request):
        posts = ForumPost.objects.filter(
            moderation_state=ForumPost.ModerationState.VISIBLE,
            parent__isnull=True,
        ).select_related("profile").annotate(
            replies_count=Count(
                "replies",
                filter=Q(replies__moderation_state=ForumPost.ModerationState.VISIBLE),
            )
        )
        category = request.query_params.get("category")
        if category and category != "Todas":
            posts = posts.filter(category=category)
        serializer = ForumPostSerializer(posts[:60], many=True)
        if request.user.is_authenticated:
            UsageEvent.objects.create(kind=UsageEvent.Kind.FORUM_OPENED)
        return Response(serializer.data)

    def post(self, request):
        serializer = ForumPostSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        profile = ensure_profile(request.user)
        post = serializer.save(profile=profile, moderation_state=ForumPost.ModerationState.PENDING)
        return Response({"id": str(post.id), "detail": "La publicación quedó pendiente de moderación."}, status=status.HTTP_201_CREATED)


class ForumReplyListCreateView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]
        return [IsAuthenticated(), IsStudent()]

    def get_parent(self, post_id):
        return get_object_or_404(
            ForumPost.objects.filter(
                parent__isnull=True,
                moderation_state=ForumPost.ModerationState.VISIBLE,
            ),
            id=post_id,
        )

    def get(self, request, post_id):
        post = self.get_parent(post_id)
        replies = post.replies.filter(
            moderation_state=ForumPost.ModerationState.VISIBLE,
        ).select_related("profile").order_by("created_at")[:50]
        return Response(ForumReplySerializer(replies, many=True).data)

    def post(self, request, post_id):
        post = self.get_parent(post_id)
        serializer = ForumReplyCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reply = ForumPost.objects.create(
            profile=ensure_profile(request.user),
            parent=post,
            title="Respuesta",
            content=serializer.validated_data["content"],
            category=post.category,
            moderation_state=ForumPost.ModerationState.PENDING,
        )
        return Response(
            {"id": str(reply.id), "detail": "La respuesta quedó pendiente de moderación."},
            status=status.HTTP_201_CREATED,
        )


class ForumReportView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, post_id):
        post = get_object_or_404(ForumPost, id=post_id, moderation_state=ForumPost.ModerationState.VISIBLE)
        reason = str(request.data.get("reason", "")).strip()
        if len(reason) < 8 or len(reason) > 300:
            return Response({"reason": ["Describe el motivo en 8 a 300 caracteres."]}, status=status.HTTP_400_BAD_REQUEST)
        report, created = ForumReport.objects.get_or_create(
            post=post,
            profile=ensure_profile(request.user),
            defaults={"reason": reason},
        )
        if created:
            post.moderation_state = ForumPost.ModerationState.REPORTED
            post.save(update_fields=["moderation_state", "updated_at"])
        return Response({"detail": "Gracias. El reporte quedó enviado para revisión."}, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class AdminMetricsView(APIView):
    permission_classes = [IsAuthenticated, IsDaeAdmin]

    def get(self, request):
        now = timezone.now()
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        return Response({
            "period_start": month_start,
            "period_end": now,
            "active_accounts": UserModel.objects.filter(is_active=True).count(),
            "reservations_created": Reservation.objects.filter(created_at__gte=month_start).count(),
            "reservations_confirmed": Reservation.objects.filter(state=Reservation.State.CONFIRMED, created_at__gte=month_start).count(),
            "forum_posts_pending": ForumPost.objects.filter(
                parent__isnull=True,
                moderation_state__in=[ForumPost.ModerationState.PENDING, ForumPost.ModerationState.REPORTED],
            ).count(),
            "forum_posts_visible": ForumPost.objects.filter(
                parent__isnull=True,
                moderation_state=ForumPost.ModerationState.VISIBLE,
            ).count(),
            "forum_replies_pending": ForumPost.objects.filter(
                parent__isnull=False,
                moderation_state__in=[ForumPost.ModerationState.PENDING, ForumPost.ModerationState.REPORTED],
            ).count(),
            "forum_replies_visible": ForumPost.objects.filter(
                parent__isnull=False,
                moderation_state=ForumPost.ModerationState.VISIBLE,
            ).count(),
            "aggregate_events": list(UsageEvent.objects.filter(created_at__gte=month_start).values("kind").annotate(total=Count("id")).order_by("kind")),
            "mood_result_count": MoodResult.objects.filter(submitted_at__gte=month_start).count(),
            "note": "Indicadores agregados del mes. No se muestran respuestas ni resultados individuales.",
        })


class AdminMetricsExportView(APIView):
    permission_classes = [IsAuthenticated, IsDaeAdmin]

    def get(self, request):
        metrics = AdminMetricsView().get(request).data
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(["Indicador", "Valor"])
        for key in ["active_accounts", "reservations_created", "reservations_confirmed", "forum_posts_pending", "forum_posts_visible", "forum_replies_pending", "forum_replies_visible", "mood_result_count"]:
            writer.writerow([key, metrics[key]])
        for event in metrics["aggregate_events"]:
            writer.writerow([f"event_{event['kind']}", event["total"]])
        response = HttpResponse(output.getvalue(), content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="pibe-metricas-agregadas.csv"'
        return response


class AdminOverviewView(APIView):
    permission_classes = [IsAuthenticated, IsDaeAdmin]

    def get(self, request):
        now = timezone.now()
        accounts = UserModel.objects.filter(is_demo=False)
        return Response({
            "accounts": {
                "total": accounts.count(),
                "active": accounts.filter(is_active=True).count(),
                "inactive": accounts.filter(is_active=False).count(),
                "verified": accounts.filter(email_verified=True).count(),
                "pending_verification": accounts.filter(email_verified=False).count(),
                "created_last_30_days": accounts.filter(created_at__gte=now - timedelta(days=30)).count(),
                "by_role": list(accounts.values("role").annotate(total=Count("id")).order_by("role")),
                "registrations_by_month": list(
                    accounts.filter(created_at__gte=now - timedelta(days=183))
                    .annotate(month=TruncMonth("created_at"))
                    .values("month")
                    .annotate(total=Count("id"))
                    .order_by("month")
                ),
            },
            "forum": {
                "total": ForumPost.objects.filter(parent__isnull=True).count(),
                "replies_total": ForumPost.objects.filter(parent__isnull=False).count(),
                "by_state": [
                    {"state": state, "label": label, "total": ForumPost.objects.filter(parent__isnull=True, moderation_state=state).count()}
                    for state, label in ForumPost.ModerationState.choices
                ],
                "replies_by_state": [
                    {"state": state, "label": label, "total": ForumPost.objects.filter(parent__isnull=False, moderation_state=state).count()}
                    for state, label in ForumPost.ModerationState.choices
                ],
            },
            "reservations": {
                "total": Reservation.objects.count(),
                "by_state": [
                    {"state": state, "label": label, "total": Reservation.objects.filter(state=state).count()}
                    for state, label in Reservation.State.choices
                ],
            },
            "slots": {
                "total": AppointmentSlot.objects.count(),
                "open": AppointmentSlot.objects.filter(is_open=True).count(),
                "closed": AppointmentSlot.objects.filter(is_open=False).count(),
                "upcoming": AppointmentSlot.objects.filter(is_open=True, starts_at__gte=now).count(),
            },
        })


class AdminAccountsView(APIView):
    permission_classes = [IsAuthenticated, IsDaeAdmin]
    page_size = 50

    def get(self, request):
        accounts = UserModel.objects.filter(is_demo=False)
        state = request.query_params.get("state", "all")
        if state == "active":
            accounts = accounts.filter(is_active=True)
        elif state == "inactive":
            accounts = accounts.filter(is_active=False)
        elif state == "unverified":
            accounts = accounts.filter(email_verified=False)
        elif state != "all":
            return Response({"state": ["Selecciona un estado de cuenta válido."]}, status=status.HTTP_400_BAD_REQUEST)

        query = request.query_params.get("q", "").strip()[:100]
        if query:
            accounts = accounts.filter(Q(first_name__icontains=query) | Q(last_name__icontains=query) | Q(email__icontains=query))

        total = accounts.count()
        try:
            offset = max(0, int(request.query_params.get("offset", 0)))
        except (TypeError, ValueError):
            offset = 0
        rows = accounts.order_by("-created_at")[offset:offset + self.page_size]
        return Response({
            "count": total,
            "next_offset": offset + self.page_size if offset + self.page_size < total else None,
            "results": [{
                "id": str(account.pk),
                "name": " ".join(part for part in [account.first_name.strip(), account.last_name.strip()] if part) or "Nombre no registrado",
                "email": account.email,
                "role": account.role,
                "role_label": account.get_role_display(),
                "is_active": account.is_active,
                "email_verified": account.email_verified,
                "created_at": account.created_at,
            } for account in rows],
        })


class AdminForumPostsView(APIView):
    permission_classes = [IsAuthenticated, IsDaeAdmin]
    page_size = 50

    def get(self, request):
        states = {state for state, _ in ForumPost.ModerationState.choices}
        state = request.query_params.get("state", "all")
        if state != "all" and state not in states:
            return Response({"state": ["Selecciona un estado de publicación válido."]}, status=status.HTTP_400_BAD_REQUEST)

        posts = ForumPost.objects.select_related("profile", "parent").annotate(report_count=Count("reports"))
        if state != "all":
            posts = posts.filter(moderation_state=state)
        query = request.query_params.get("q", "").strip()[:100]
        if query:
            posts = posts.filter(Q(title__icontains=query) | Q(content__icontains=query) | Q(category__icontains=query))

        total = posts.count()
        try:
            offset = max(0, int(request.query_params.get("offset", 0)))
        except (TypeError, ValueError):
            offset = 0
        rows = posts.order_by("-created_at")[offset:offset + self.page_size]
        return Response({
            "count": total,
            "next_offset": offset + self.page_size if offset + self.page_size < total else None,
            "results": [{
                "id": str(post.id),
                "title": post.title,
                "content": post.content,
                "category": post.category,
                "moderation_state": post.moderation_state,
                "created_at": post.created_at,
                "report_count": post.report_count,
                "alias": post.profile.public_alias,
                "parent_title": post.parent.title if post.parent_id else None,
            } for post in rows],
        })


class AdminReservationsView(APIView):
    permission_classes = [IsAuthenticated, IsDaeAdmin]
    page_size = 50

    def get(self, request):
        states = {state for state, _ in Reservation.State.choices}
        state = request.query_params.get("state", "all")
        if state != "all" and state not in states:
            return Response({"state": ["Selecciona un estado de reserva válido."]}, status=status.HTTP_400_BAD_REQUEST)

        reservations = Reservation.objects.select_related("user", "slot").annotate(_id_text=Cast("id", output_field=CharField()))
        if state != "all":
            reservations = reservations.filter(state=state)
        query = request.query_params.get("q", "").strip()[:100]
        if query:
            reservations = reservations.filter(
                Q(slot__service_label__icontains=query)
                | Q(_id_text__icontains=query)
                | Q(user__first_name__icontains=query)
                | Q(user__last_name__icontains=query)
                | Q(user__email__icontains=query)
            )

        total = reservations.count()
        try:
            offset = max(0, int(request.query_params.get("offset", 0)))
        except (TypeError, ValueError):
            offset = 0
        rows = reservations.order_by("-created_at")[offset:offset + self.page_size]
        return Response({
            "count": total,
            "next_offset": offset + self.page_size if offset + self.page_size < total else None,
            "results": [{
                "id": str(item.id),
                "reference": str(item.id).split("-")[0].upper(),
                "service_label": item.slot.service_label,
                "student_name": " ".join(part for part in [item.user.first_name.strip(), item.user.last_name.strip()] if part) or "Nombre no registrado",
                "student_email": item.user.email,
                "starts_at": item.slot.starts_at,
                "ends_at": item.slot.ends_at,
                "state": item.state,
                "state_label": item.get_state_display(),
                "created_at": item.created_at,
            } for item in rows],
        })


class ModerationQueueView(APIView):
    permission_classes = [IsAuthenticated, IsDaeAdmin]

    def get(self, request):
        posts = ForumPost.objects.filter(moderation_state__in=[ForumPost.ModerationState.PENDING, ForumPost.ModerationState.REPORTED]).select_related("profile")
        return Response(ForumPostSerializer(posts, many=True).data)

    def patch(self, request, post_id):
        post = get_object_or_404(ForumPost, id=post_id)
        new_state = request.data.get("moderation_state")
        reason = str(request.data.get("reason", "")).strip()
        allowed = {choice for choice, _ in ForumPost.ModerationState.choices}
        if new_state not in allowed - {ForumPost.ModerationState.PENDING}:
            return Response({"moderation_state": ["Selecciona una decisión válida."]}, status=status.HTTP_400_BAD_REQUEST)
        if len(reason) < 8 or len(reason) > 300:
            return Response({"reason": ["El motivo debe tener entre 8 y 300 caracteres."]}, status=status.HTTP_400_BAD_REQUEST)
        old_state = post.moderation_state
        post.moderation_state = new_state
        post.save(update_fields=["moderation_state", "updated_at"])
        ModerationEvent.objects.create(post=post, moderator=request.user, previous_state=old_state, new_state=new_state, reason=reason)
        return Response({"id": str(post.id), "moderation_state": post.moderation_state})


class StaffSlotView(APIView):
    permission_classes = [IsAuthenticated, IsOrientationStaff]

    def get(self, request):
        slots = AppointmentSlot.objects.all()
        if request.user.role == User.Role.ORIENTADOR:
            slots = slots.filter(orientador=request.user)
        return Response(SlotSerializer(slots, many=True).data)

    def patch(self, request, slot_id=None):
        if not slot_id:
            return Response({"detail": "Indica el horario que quieres actualizar."}, status=status.HTTP_400_BAD_REQUEST)
        slot = get_object_or_404(AppointmentSlot, id=slot_id)
        if request.user.role == User.Role.ORIENTADOR and slot.orientador_id != request.user.id:
            raise PermissionDenied("No tienes permiso para modificar este horario.")
        if "is_open" not in request.data or not isinstance(request.data["is_open"], bool):
            return Response({"is_open": ["Indica si el horario debe quedar disponible."]}, status=status.HTTP_400_BAD_REQUEST)
        if request.data["is_open"] and Reservation.objects.filter(slot=slot, state__in=[Reservation.State.PENDING, Reservation.State.CONFIRMED]).exists():
            return Response({"detail": "No puedes reabrir un horario con una reserva activa."}, status=status.HTTP_409_CONFLICT)
        slot.is_open = request.data["is_open"]
        slot.save(update_fields=["is_open"])
        return Response(SlotSerializer(slot).data)
