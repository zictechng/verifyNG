import os, sys, django
sys.path.insert(0, os.path.abspath('.'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()
from django.test import Client
from users.models import User

# Test both as anonymous and as logged-in user
for label, user in [('anonymous', None), ('logged_in', User.objects.filter(is_superuser=False).first())]:
    c = Client()
    if user:
        c.force_login(user)
    c.cookies['django_language'] = 'fr'
    resp = c.get('/verification/update-service/join/')
    html = resp.content.decode('utf-8', errors='ignore')
    with open(f'scripts/rendered_join_{label}.html', 'w', encoding='utf-8') as f:
        f.write(html)
    print(f'Rendered join {label}, status: {resp.status_code}, len: {len(html)}')
