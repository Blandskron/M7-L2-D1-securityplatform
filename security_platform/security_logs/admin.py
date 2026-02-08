from django.contrib import admin
from .models import SecurityEvent
from .models_composite import DailySecurityCounter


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


@admin.register(DailySecurityCounter)
class DailySecurityCounterAdmin(admin.ModelAdmin):
    list_display = ("system_name", "event_date", "total_events")