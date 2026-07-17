from django.db import models


class SecurityEvent(models.Model):
    """
    Modelo que representa una entidad independiente (SIN RELACIONES).

    Caso de uso:
    Registrar eventos de seguridad generados por un sistema,
    aplicación o infraestructura.
    """

    # -------------------------------
    # LLAVE PRIMARIA SIMPLE
    # -------------------------------
    id = models.BigAutoField(
        primary_key=True,
        help_text="Identificador único del evento (PK simple autoincremental)"
    )

    # -------------------------------
    # CAMPOS DE DATOS
    # -------------------------------
    source = models.CharField(
        max_length=100,
        null=False,
        blank=False,
        help_text="Origen del evento (ej: firewall, backend, auth-service)"
    )

    severity = models.CharField(
        max_length=20,
        choices=[
            ("LOW", "Low"),
            ("MEDIUM", "Medium"),
            ("HIGH", "High"),
            ("CRITICAL", "Critical"),
        ],
        help_text="Nivel de severidad del evento"
    )

    message = models.TextField(
        help_text="Descripción detallada del evento de seguridad"
    )

    event_timestamp = models.DateTimeField(
        help_text="Fecha y hora en que ocurrió el evento"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Fecha de registro del evento en la base de datos"
    )

    # -------------------------------
    # OPCIONES DEL MODELO
    # -------------------------------
    class Meta:
        db_table = "security_event"
        verbose_name = "Security Event"
        verbose_name_plural = "Security Events"
        ordering = ["-event_timestamp"]
        indexes = [
            models.Index(fields=["severity"]),
            models.Index(fields=["source"]),
        ]

    def __str__(self):
        return f"[{self.severity}] {self.source} - {self.event_timestamp}"


class DailySecurityCounter(models.Model):
    """Entidad independiente identificada por una llave primaria compuesta."""

    pk = models.CompositePrimaryKey("system_name", "event_date")
    system_name = models.CharField(max_length=100, help_text="Nombre del sistema que genera eventos")
    event_date = models.DateField(help_text="Fecha del conteo de eventos")
    total_events = models.PositiveIntegerField(default=0, help_text="Cantidad de eventos del día")

    class Meta:
        db_table = "daily_security_counter"
        verbose_name = "Daily Security Counter"
        verbose_name_plural = "Daily Security Counters"
        ordering = ["-event_date", "system_name"]

    def __str__(self):
        return f"{self.system_name} - {self.event_date}: {self.total_events}"
