import re

with open('locale/fr/LC_MESSAGES/django.po', 'r', encoding='utf-8') as f:
    po_text = f.read()

entries = re.findall(r'msgid "(.*?)"\nmsgstr "(.*?)"', po_text, re.DOTALL)
untranslated = []
for orig, trans in entries:
    if orig.strip() == trans.strip() and len(orig.strip()) > 3:
        # ignore proper nouns
        if orig.strip() not in ['VerifyNG', 'WhatsApp', 'Paystack', 'Google']:
            untranslated.append((orig.strip(), trans.strip()))

print(f'Total untranslated entries (msgid == msgstr): {len(untranslated)}')
for u in untranslated[:25]:
    print(' -', repr(u[0][:80]))
