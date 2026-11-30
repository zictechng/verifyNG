import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.test import Client
from django.utils.translation import activate
from users.models import User

activate('fr')
c = Client()
c.cookies.load({'django_language': 'fr'})

user = User.objects.filter(is_superuser=True).first() or User.objects.first()
if user:
    c.force_login(user)

# 1. Test verify-account page
res = c.get('/users/verify-account/', HTTP_ACCEPT_LANGUAGE='fr')
html = res.content.decode('utf-8')

print("Status /users/verify-account/:", res.status_code)
checks = [
    "En cours d'examen de conformité",
    "Vérification en cours d'examen de conformité",
]
for ch in checks:
    print(f"[{'PASS' if ch in html else 'FAIL'}] {ch}")

# 2. Test notifications page
res_notif = c.get('/notifications/', HTTP_ACCEPT_LANGUAGE='fr')
print("Status /notifications/:", res_notif.status_code)
html_notif = res_notif.content.decode('utf-8')
print(f"[{'PASS' if 'Notifications' in html_notif else 'FAIL'}] Notifications page loaded")

# 3. Test dashboard page
res_dash = c.get('/dashboard/', HTTP_ACCEPT_LANGUAGE='fr', follow=True)
print("Status /dashboard/:", res_dash.status_code)
