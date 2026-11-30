import os, sys
sys.path.insert(0, os.path.abspath('.'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()

from django.test import Client
from django.contrib.auth import get_user_model
from html.parser import HTMLParser

class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.texts = []
        self.in_script = False
        self.in_style = False

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'):
            self.in_script = True

    def handle_endtag(self, tag):
        if tag in ('script', 'style'):
            self.in_script = False

    def handle_data(self, data):
        if not self.in_script:
            s = data.strip()
            if len(s) > 3:
                self.texts.append(s)

User = get_user_model()
ind_user = User.objects.filter(is_superuser=False, role='individual').first() or User.objects.first()
emp_user = User.objects.filter(role__in=['employer', 'agency', 'business']).first() or User.objects.first()

urls_to_test = [
    # Individual user URLs
    ('/verification/', ind_user, "Verification Requests List"),
    ('/verification/new/', ind_user, "New Verification Request"),
    ('/reports/submit/', ind_user, "Submit Fraud Report"),
    ('/notifications/', ind_user, "Notifications"),
    ('/users/verify-account/', ind_user, "Verify Account / Mobile Handoff"),
    ('/users/password-change/', ind_user, "Password Change & Preferences"),
    ('/reports/my-reports/', ind_user, "My Reports"),
    ('/reports/my-disputes/', ind_user, "My Disputes"),
    ('/payments/my-subscription/', ind_user, "My Subscription"),
    ('/payments/', ind_user, "Transaction History"),
    ('/trust-seal/', ind_user, "Merchant Trust Seal Landing"),

    # Employer user URLs
    ('/users/register/company/', ind_user, "Register Organisation"),
    ('/employer/profile/', emp_user, "Employer Profile"),
    ('/employer/checks/', emp_user, "Staff Checks List"),
    ('/employer/certificate/verify/', emp_user, "Workforce Certificate Verify"),
    ('/employer/checks/person/', emp_user, "Person Quick Check"),
]

print("=" * 80)
print(f"{'URL':<32} | {'Role':<10} | {'Status':<6} | {'Total Texts':<12} | {'French Working'}")
print("=" * 80)

for url, user, label in urls_to_test:
    client = Client()
    client.cookies['django_language'] = 'fr'
    if user:
        client.force_login(user)

    resp = client.get(url, HTTP_USER_AGENT='Mozilla/5.0')
    parser = TextExtractor()
    parser.feed(resp.content.decode('utf-8', errors='ignore'))
    texts = set(parser.texts)

    # Check for French keywords
    html = resp.content.decode('utf-8', errors='ignore')
    has_fr_cookie = client.cookies.get('django_language').value == 'fr'
    has_fr_html = 'lang="fr"' in html or 'Tableau de Bord' in html or 'Déconnexion' in html or 'Vérifier' in html or 'Portail' in html or 'Paramètres' in html or 'Historique' in html or 'Souscription' in html or 'Statut' in html

    status_ok = resp.status_code in (200, 302)
    fr_ok = "YES ✓" if (status_ok and has_fr_html) else "CHECK"
    user_type = "Employer" if user == emp_user else "Individual"

    print(f"{url:<32} | {user_type:<10} | {resp.status_code:<6} | {len(texts):<12} | {fr_ok}")

print("=" * 80)
