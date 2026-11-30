import os, sys
sys.path.insert(0, os.path.abspath('.'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()

from django.test import Client
from django.contrib.auth import get_user_model

User = get_user_model()
user = User.objects.filter(is_superuser=False).first()

client = Client()
client.cookies['django_language'] = 'fr'
client.force_login(user)

resp = client.get('/users/verify-account/')
html = resp.content.decode('utf-8', errors='ignore')

phrases_to_check = [
    ("Complete Verification on Mobile", "Vérification complète sur mobile"),
    ("Point it at the QR code and tap the link", "Pointez-le sur le code QR"),
    ("Waiting for mobile submission...", "En attente de soumission mobile"),
    ("Copy Link", "Copier le lien"),
    ("Verify Account", "Vérifier le compte"),
    ("Select a Verification Method to Begin", "Sélectionnez une méthode de vérification"),
]

print("=== Audit verify_account.html in French ===")
for en, fr in phrases_to_check:
    has_fr = fr.lower() in html.lower()
    has_en = en.lower() in html.lower()
    print(f"[{'PASS ✓' if has_fr else 'FAIL'}] '{en}' -> French present: {has_fr}, Raw English present: {has_en}")
