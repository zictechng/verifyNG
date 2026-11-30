import re
from pathlib import Path

po_text = Path('locale/fr/LC_MESSAGES/django.po').read_text(encoding='utf-8')

all_missing = {}

for p in [
    'templates/public/base.html',
    'templates/public/home.html',
    'templates/public/check.html',
    'templates/public/business.html',
    'templates/public/safety_security.html',
    'templates/users/login.html',
    'templates/users/register.html',
    'templates/users/register_landing.html',
    'templates/dashboard/index.html',
]:
    content = Path(p).read_text(encoding='utf-8')
    matches = re.findall(r'{%\s*trans\s+[\'"](.*?)[\'"]\s*%}', content)
    missing = [m for m in matches if f'msgid "{m}"' not in po_text]
    if missing:
        all_missing[p] = missing
        print(f'{p}: {len(missing)} missing')
        for m in missing:
            print(f'   - {m}')

if not all_missing:
    print('ZERO missing translations in templates!')
