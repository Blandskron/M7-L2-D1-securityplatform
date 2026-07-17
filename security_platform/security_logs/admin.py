from django.contrib import admin
from .models import SecurityEvent


@admin.register(SecurityEvent)
class SecurityEventAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "source",
        "severity",
        "event_timestamp",
        "created_at",
    )
    list_filter = ("severity", "source")
    search_fields = ("message",)


# Django Admin no admite todavía CompositePrimaryKey. Los contadores se
# inspeccionan en /api/counters/ y en la pantalla principal.
