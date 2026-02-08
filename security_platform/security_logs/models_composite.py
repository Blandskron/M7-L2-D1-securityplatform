from django.db import models


class DailySecurityCounter(models.Model):
    """
    Modelo que representa una entidad con LLAVE PRIMARIA COMPUESTA.

    Django no soporta PK compuestas de forma nativa,
    por lo que se simulan usando:
    - primary_key=False
    - unique_together
    """

    system_name = models.CharField(
        max_length=100,
        help_text="Nombre del sistema que genera eventos"
    )

    event_date = models.DateField(
        help_text="Fecha del conteo de eventos"
    )

    total_events = models.PositiveIntegerField(
        default=0,
        help_text="Cantidad total de eventos registrados ese día"
    )

    class Meta:
        db_table = "daily_security_counter"
        unique_together = ("system_name", "event_date")
        verbose_name = "Daily Security Counter"
        verbose_name_plural = "Daily Security Counters"

    def __str__(self):
        return f"{self.system_name} - {self.event_date}"