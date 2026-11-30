import os, sys
sys.path.insert(0, os.path.abspath('.'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()

from django.template.loader import render_to_string
from django.utils.translation import activate
from reports.models import FraudReport
from reports.forms import DisputeSubmissionForm
from django.contrib.auth import get_user_model
from django.test import RequestFactory

activate('fr')
User = get_user_model()
ind_user = User.objects.first()
report = FraudReport.objects.first()

rf = RequestFactory()
req = rf.get(f'/reports/{report.reference_number}/dispute/')
req.COOKIES['django_language'] = 'fr'
req.user = ind_user
req.session = {}

ctx = {
    'report': report,
    'form': DisputeSubmissionForm(),
    'site_config': {'site_name': 'VerifyNG'},
    'request': req,
}

html = render_to_string('reports/dispute_form.html', ctx, request=req)
print(f"Rendered dispute_form.html successfully! Size: {len(html)}")
keywords = ['Litige', 'Défense', 'Déclaration', 'Preuve', 'Soumettre', 'Rapport']
for kw in keywords:
    if kw in html:
        print(f"  Found French keyword '{kw}' ✓")
