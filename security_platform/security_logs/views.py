from django.http import JsonResponse, HttpResponseNotAllowed
from django.views.decorators.csrf import csrf_exempt
from django.utils.dateparse import parse_datetime
from .models import SecurityEvent
from .models_composite import DailySecurityCounter
import json


@csrf_exempt
def create_event(request):
    """
    CREATE
    - Crea un evento de seguridad
    - Actualiza el contador diario (entidad agregada)
    """

    if request.method == "POST":
        data = json.loads(request.body)

        # -------------------------------
        # 1. Crear evento individual
        # -------------------------------
        event = SecurityEvent.objects.create(
            source=data["source"],
            severity=data["severity"],
            message=data["message"],
            event_timestamp=parse_datetime(data["event_timestamp"]),
        )

        # -------------------------------
        # 2. Calcular fecha del evento
        # -------------------------------
        event_date = event.event_timestamp.date()

        # -------------------------------
        # 3. Crear o actualizar contador diario
        # (llave compuesta: system_name + event_date)
        # -------------------------------
        counter, created = DailySecurityCounter.objects.get_or_create(
            system_name=event.source,
            event_date=event_date,
            defaults={"total_events": 1},
        )

        if not created:
            counter.total_events += 1
            counter.save()

        return JsonResponse(
            {
                "event_id": event.id,
                "daily_counter": {
                    "system_name": counter.system_name,
                    "event_date": counter.event_date,
                    "total_events": counter.total_events,
                },
            },
            status=201,
        )

    return HttpResponseNotAllowed(["POST"])


def list_events(request):
    """
    READ ALL
    """

    if request.method != "GET":
        return HttpResponseNotAllowed(["GET"])

    events = SecurityEvent.objects.all()

    return JsonResponse(
        [
            {
                "id": e.id,
                "source": e.source,
                "severity": e.severity,
                "message": e.message,
                "event_timestamp": e.event_timestamp,
            }
            for e in events
        ],
        safe=False
    )


def get_event(request, event_id):
    """
    READ ONE
    """

    if request.method != "GET":
        return HttpResponseNotAllowed(["GET"])

    try:
        event = SecurityEvent.objects.get(id=event_id)
    except SecurityEvent.DoesNotExist:
        return JsonResponse({"error": "Event not found"}, status=404)

    return JsonResponse({
        "id": event.id,
        "source": event.source,
        "severity": event.severity,
        "message": event.message,
        "event_timestamp": event.event_timestamp,
    })


@csrf_exempt
def update_event(request, event_id):
    """
    UPDATE
    - PUT : actualiza
    - GET : mensaje docente
    """

    if request.method == "GET":
        return JsonResponse({
            "message": "Use PUT to update this event",
            "example": {
                "severity": "HIGH",
                "message": "Updated message"
            }
        })

    if request.method == "PUT":
        try:
            event = SecurityEvent.objects.get(id=event_id)
        except SecurityEvent.DoesNotExist:
            return JsonResponse({"error": "Event not found"}, status=404)

        data = json.loads(request.body)
        event.severity = data.get("severity", event.severity)
        event.message = data.get("message", event.message)
        event.save()

        return JsonResponse({"status": "updated"})

    return HttpResponseNotAllowed(["GET", "PUT"])


@csrf_exempt
def delete_event(request, event_id):
    """
    DELETE
    - DELETE: elimina
    - GET   : mensaje docente
    """

    if request.method == "GET":
        return JsonResponse({
            "message": "Use DELETE to remove this event"
        })

    if request.method == "DELETE":
        try:
            event = SecurityEvent.objects.get(id=event_id)
        except SecurityEvent.DoesNotExist:
            return JsonResponse({"error": "Event not found"}, status=404)

        event.delete()
        return JsonResponse({"status": "deleted"})

    return HttpResponseNotAllowed(["GET", "DELETE"])