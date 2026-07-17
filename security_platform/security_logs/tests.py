import json
from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from .models import DailySecurityCounter, SecurityEvent


class SecurityEventApiTests(TestCase):
    def payload(self, **changes):
        data = {"source": "auth-service", "severity": "HIGH", "message": "Intento fallido",
                "event_timestamp": timezone.now().isoformat()}
        data.update(changes)
        return data

    def test_home_and_empty_lists_load(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/admin/login/").status_code, 200)
        self.assertJSONEqual(self.client.get("/api/events/").content, [])
        self.assertJSONEqual(self.client.get("/api/counters/").content, [])

    def test_complete_crud_keeps_counter_consistent(self):
        created = self.client.post("/api/events/create/", json.dumps(self.payload()), content_type="application/json")
        self.assertEqual(created.status_code, 201)
        event_id = created.json()["event_id"]
        self.assertEqual(DailySecurityCounter.objects.get(pk=("auth-service", timezone.localdate())).total_events, 1)
        self.assertEqual(self.client.get(f"/api/events/{event_id}/").status_code, 200)

        tomorrow = timezone.now() + timedelta(days=1)
        updated = self.client.put(f"/api/events/{event_id}/update/", json.dumps({
            "source": "firewall", "severity": "CRITICAL", "event_timestamp": tomorrow.isoformat()
        }), content_type="application/json")
        self.assertEqual(updated.status_code, 200)
        self.assertFalse(DailySecurityCounter.objects.filter(system_name="auth-service").exists())
        self.assertEqual(DailySecurityCounter.objects.get(pk=("firewall", tomorrow.date())).total_events, 1)

        self.assertEqual(self.client.delete(f"/api/events/{event_id}/delete/").status_code, 200)
        self.assertFalse(SecurityEvent.objects.exists())
        self.assertFalse(DailySecurityCounter.objects.exists())

    def test_validation_and_not_found(self):
        self.assertEqual(self.client.post("/api/events/create/", b"bad", content_type="application/json").status_code, 400)
        self.assertEqual(self.client.post("/api/events/create/", json.dumps(self.payload(severity="INVALID")), content_type="application/json").status_code, 400)
        self.assertEqual(self.client.get("/api/events/999/").status_code, 404)
