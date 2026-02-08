from django.urls import path
from . import views

urlpatterns = [
    path("events/create/", views.create_event),
    path("events/", views.list_events),
    path("events/<int:event_id>/", views.get_event),
    path("events/<int:event_id>/update/", views.update_event),
    path("events/<int:event_id>/delete/", views.delete_event),
]