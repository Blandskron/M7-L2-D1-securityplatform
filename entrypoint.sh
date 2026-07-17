#!/bin/sh
set -eu

python manage.py migrate --noinput
python manage.py collectstatic --noinput
python manage.py shell -c "from django.contrib.auth import get_user_model; import os; U=get_user_model(); u, created=U.objects.get_or_create(username=os.environ.get('DJANGO_SUPERUSER_USERNAME','admin'), defaults={'email': os.environ.get('DJANGO_SUPERUSER_EMAIL','admin@example.com'), 'is_staff': True, 'is_superuser': True}); u.is_staff=True; u.is_superuser=True; u.set_password(os.environ.get('DJANGO_SUPERUSER_PASSWORD','admin1234')); u.save()"
python manage.py shell -c "from django.utils import timezone; from security_logs.models import SecurityEvent, DailySecurityCounter; e=SecurityEvent.objects.first(); e=e or SecurityEvent.objects.create(source='demo-firewall', severity='MEDIUM', message='Evento inicial de demostración', event_timestamp=timezone.now()); DailySecurityCounter.objects.update_or_create(system_name=e.source, event_date=e.event_timestamp.date(), defaults={'total_events': SecurityEvent.objects.filter(source=e.source, event_timestamp__date=e.event_timestamp.date()).count()})"

exec python manage.py runserver 0.0.0.0:8000
