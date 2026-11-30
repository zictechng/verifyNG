import re
from pathlib import Path

po_text = Path('locale/fr/LC_MESSAGES/django.po').read_text(encoding='utf-8')

all_missing = {}

templates_to_check = [
    'templates/public/base.html',
    'templates/public/home.html',
    'templates/public/check.html',
    'templates/public/business.html',
    'templates/public/safety_security.html',
    'templates/users/login.html',
    'templates/users/register.html',
    'templates/users/register_landing.html',
    'templates/dashboard/index.html',
    'templates/employer/dashboard.html',
    'templates/users/_sidebar.html',
    'templates/users/profile.html',
    'templates/users/account_hub.html',
]

for p in templates_to_check:
    path_obj = Path(p)
    if not path_obj.exists():
        continue
    content = path_obj.read_text(encoding='utf-8')
    matches = re.findall(r'{%\s*trans\s+[\'"](.*?)[\'"]\s*%}', content)
    block_matches = re.findall(r'{%\s*blocktrans(?:[^{%]*?)%}(.*?){%\s*endblocktrans\s*%}', content, re.DOTALL)
    for b in block_matches:
        cleaned = re.sub(r'\s+', ' ', b.strip())
        if cleaned:
            matches.append(cleaned)

    missing = [m for m in matches if f'msgid "{m}"' not in po_text]
    if missing:
        all_missing[p] = missing
        print(f'{p}: {len(missing)} missing')
        for m in missing:
            print(f'   - {m}')

if not all_missing:
    print('ZERO missing translations in templates!')
