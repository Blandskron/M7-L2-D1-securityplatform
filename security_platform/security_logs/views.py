import json

from django.db import transaction
from django.db.models import F
from django.http import HttpResponseNotAllowed, JsonResponse
from django.shortcuts import render
from django.utils.dateparse import parse_datetime
from django.views.decorators.csrf import csrf_exempt

from .models import DailySecurityCounter, SecurityEvent


def home(request):
    return render(request, "security_logs/events.html")


def _json_body(request):
    try:
        data = json.loads(request.body or b"{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None, JsonResponse({"error": "El cuerpo debe ser JSON válido."}, status=400)
    if not isinstance(data, dict):
        return None, JsonResponse({"error": "Se esperaba un objeto JSON."}, status=400)
    return data, None


def _validate(data, partial=False):
    required = {"source", "severity", "message", "event_timestamp"}
    missing = sorted(required - data.keys())
    if not partial and missing:
        return f"Faltan campos obligatorios: {', '.join(missing)}."
    choices = dict(SecurityEvent._meta.get_field("severity").choices)
    if "severity" in data and data["severity"] not in choices:
        return "La severidad no es válida."
    for field, label in (("source", "origen"), ("message", "mensaje")):
        if field in data and (not isinstance(data[field], str) or not data[field].strip()):
            return f"El {label} no puede estar vacío."
    if "event_timestamp" in data and (
        not isinstance(data["event_timestamp"], str) or parse_datetime(data["event_timestamp"]) is None
    ):
        return "event_timestamp debe ser una fecha ISO 8601 válida."
    return None


def _sync_counter(source, event_date):
    total = SecurityEvent.objects.filter(source=source, event_timestamp__date=event_date).count()
    if total:
        DailySecurityCounter.objects.update_or_create(
            system_name=source, event_date=event_date, defaults={"total_events": total}
        )
    else:
        DailySecurityCounter.objects.filter(system_name=source, event_date=event_date).delete()


@csrf_exempt
def create_event(request):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    data, response = _json_body(request)
    if response:
        return response
    if error := _validate(data):
        return JsonResponse({"error": error}, status=400)

    with transaction.atomic():
        event = SecurityEvent.objects.create(
            source=data["source"].strip(), severity=data["severity"],
            message=data["message"].strip(), event_timestamp=parse_datetime(data["event_timestamp"]),
        )
        counter, created = DailySecurityCounter.objects.get_or_create(
            system_name=event.source, event_date=event.event_timestamp.date(), defaults={"total_events": 1}
        )
        if not created:
            DailySecurityCounter.objects.filter(pk=counter.pk).update(total_events=F("total_events") + 1)
            counter.refresh_from_db()
    return JsonResponse({
        "event_id": event.id,
        "daily_counter": {"system_name": counter.system_name, "event_date": counter.event_date,
                          "total_events": counter.total_events},
    }, status=201)


def _event_json(event):
    return {"id": event.id, "source": event.source, "severity": event.severity,
            "message": event.message, "event_timestamp": event.event_timestamp}


def list_events(request):
    if request.method != "GET":
        return HttpResponseNotAllowed(["GET"])
    return JsonResponse([_event_json(event) for event in SecurityEvent.objects.all()], safe=False)


def get_event(request, event_id):
    if request.method != "GET":
        return HttpResponseNotAllowed(["GET"])
    try:
        return JsonResponse(_event_json(SecurityEvent.objects.get(id=event_id)))
    except SecurityEvent.DoesNotExist:
        return JsonResponse({"error": "Evento no encontrado."}, status=404)


@csrf_exempt
def update_event(request, event_id):
    if request.method != "PUT":
        return HttpResponseNotAllowed(["PUT"])
    try:
        event = SecurityEvent.objects.get(id=event_id)
    except SecurityEvent.DoesNotExist:
        return JsonResponse({"error": "Evento no encontrado."}, status=404)
    data, response = _json_body(request)
    if response:
        return response
    if error := _validate(data, partial=True):
        return JsonResponse({"error": error}, status=400)
    old_bucket = (event.source, event.event_timestamp.date())
    event.source = data.get("source", event.source).strip()
    event.severity = data.get("severity", event.severity)
    event.message = data.get("message", event.message).strip()
    if "event_timestamp" in data:
        event.event_timestamp = parse_datetime(data["event_timestamp"])
    with transaction.atomic():
        event.save()
        _sync_counter(*old_bucket)
        _sync_counter(event.source, event.event_timestamp.date())
    return JsonResponse({"status": "updated", "event": _event_json(event)})


@csrf_exempt
def delete_event(request, event_id):
    if request.method != "DELETE":
        return HttpResponseNotAllowed(["DELETE"])
    try:
        event = SecurityEvent.objects.get(id=event_id)
    except SecurityEvent.DoesNotExist:
        return JsonResponse({"error": "Evento no encontrado."}, status=404)
    bucket = (event.source, event.event_timestamp.date())
    with transaction.atomic():
        event.delete()
        _sync_counter(*bucket)
    return JsonResponse({"status": "deleted"})


def list_counters(request):
    if request.method != "GET":
        return HttpResponseNotAllowed(["GET"])
    return JsonResponse([
        {"system_name": c.system_name, "event_date": c.event_date, "total_events": c.total_events}
        for c in DailySecurityCounter.objects.all()
    ], safe=False)
