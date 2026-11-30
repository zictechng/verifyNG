import os, sys
sys.path.insert(0, os.path.abspath('.'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()

from reports.models import FraudReport
from django.test import Client
from django.contrib.auth import get_user_model

report = FraudReport.objects.first()
if report:
    print(f"Testing dispute URL for report: {report.reference_number}")
    User = get_user_model()
    ind_user = User.objects.filter(is_superuser=False).first()
    client = Client()
    client.cookies['django_language'] = 'fr'
    client.force_login(ind_user)
    resp = client.get(f'/reports/{report.reference_number}/dispute/')
    print(f"Status: {resp.status_code}")
    html = resp.content.decode('utf-8', errors='ignore')
    print("Contains French elements:", 'Litige' in html or 'Déclaration' in html or 'Défense' in html or 'lang="fr"' in html)
else:
    print("No fraud reports found in database.")
