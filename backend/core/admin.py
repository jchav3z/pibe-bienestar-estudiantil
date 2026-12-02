from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.contrib.auth.forms import UserChangeForm, UserCreationForm

from .models import (
    AnonymousProfile, AppointmentSlot, ForumPost, ForumReport, MoodInstrument,
    MoodResult, ModerationEvent, Reservation, UsageEvent, User,
)


class PibeUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("email", "role")


class PibeUserChangeForm(UserChangeForm):
    class Meta:
        model = User
        fields = "__all__"


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    add_form = PibeUserCreationForm
    form = PibeUserChangeForm
    ordering = ("email",)
    list_display = ("email", "role", "email_verified", "is_active", "is_staff")
    list_filter = ("role", "email_verified", "is_active", "is_staff")
    search_fields = ("email",)
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Permisos", {"fields": ("role", "email_verified", "is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Fechas", {"fields": ("last_login", "date_joined", "created_at")} ),
    )
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("email", "role", "password1", "password2")}),)
    readonly_fields = ("created_at", "date_joined", "last_login")


@admin.register(AnonymousProfile)
class AnonymousProfileAdmin(admin.ModelAdmin):
    list_display = ("public_alias", "id", "created_at")
    search_fields = ("public_alias",)
    readonly_fields = ("id", "created_at")


@admin.register(MoodInstrument)
class MoodInstrumentAdmin(admin.ModelAdmin):
    list_display = ("version", "is_approved", "is_published", "approved_by", "approved_at")
    list_filter = ("is_approved", "is_published")
    readonly_fields = ("created_at",)
    fieldsets = (
        (None, {"fields": ("version", "questions", "bands")}),
        ("Validación institucional requerida", {"fields": ("approval_reference", "approved_by", "approved_at", "is_approved", "is_published")}),
        ("Fecha", {"fields": ("created_at",)}),
    )


@admin.register(MoodResult)
class MoodResultAdmin(admin.ModelAdmin):
    list_display = ("id", "profile", "instrument_version", "band", "submitted_at")
    list_filter = ("instrument_version", "band")
    readonly_fields = ("id", "profile", "instrument_version", "score", "band", "submitted_at")
    search_fields = ("id", "profile__public_alias")


@admin.register(AppointmentSlot)
class AppointmentSlotAdmin(admin.ModelAdmin):
    list_display = ("starts_at", "ends_at", "orientador", "service_label", "is_open")
    list_filter = ("is_open", "starts_at")
    date_hierarchy = "starts_at"


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ("id", "slot", "user", "state", "created_at")
    list_filter = ("state", "created_at")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(ForumPost)
class ForumPostAdmin(admin.ModelAdmin):
    list_display = ("title", "profile", "category", "moderation_state", "created_at")
    list_filter = ("moderation_state", "category", "created_at")
    search_fields = ("title", "content", "profile__public_alias")
    readonly_fields = ("id", "profile", "created_at", "updated_at")


@admin.register(ForumReport)
class ForumReportAdmin(admin.ModelAdmin):
    list_display = ("id", "post", "profile", "created_at")
    readonly_fields = ("id", "post", "profile", "reason", "created_at")


@admin.register(ModerationEvent)
class ModerationEventAdmin(admin.ModelAdmin):
    list_display = ("post", "moderator", "previous_state", "new_state", "created_at")
    readonly_fields = ("post", "moderator", "previous_state", "new_state", "reason", "created_at")


@admin.register(UsageEvent)
class UsageEventAdmin(admin.ModelAdmin):
    list_display = ("kind", "created_at")
    list_filter = ("kind", "created_at")
    readonly_fields = ("id", "kind", "created_at")
