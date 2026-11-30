import re, os, sys, time, json, urllib.request, urllib.parse, gettext

target_files = [
    'templates/users/verify_account.html',
    'templates/reports/my_reports.html',
    'templates/reports/my_disputes.html',
    'templates/reports/dispute_form.html',
    'templates/reports/create_report.html',
    'templates/verification/request_list.html',
    'templates/verification/request_form.html',
    'templates/verification/request_detail.html',
    'templates/verification/my_certificates_list.html',
    'templates/verification/certificate_apply.html',
    'templates/payments/transaction_history.html',
    'templates/payments/my_subscription.html',
    'templates/payments/merchant_landing.html',
    'templates/payments/plans.html',
    'templates/employer/staff_check_list.html',
    'templates/employer/certificate_verify.html',
    'templates/employer/person_check.html',
    'templates/employer/staff_check_create.html',
    'templates/employer/profile.html',
    'templates/dashboard/who_checked_me.html',
]

def safe_wrap_html(content):
    if '{% load' in content and 'i18n' in content:
        pass
    else:
        m = re.search(r'({%\s*extends\s+[\'"][^\'"]+[\'"]\s*%})', content)
        if m:
            ext = m.group(1)
            content = content.replace(ext, ext + "\n{% load i18n %}", 1)
        else:
            content = "{% load i18n %}\n" + content

    extracted = set()
    parts = re.split(r'(<script[\s\S]*?</script>|<style[\s\S]*?</style>|{#[\s\S]*?#}|{%\s*blocktrans[\s\S]*?{%\s*endblocktrans\s*%}|{%\s*trans[\s\S]*?%})', content, flags=re.I)

    for i in range(len(parts)):
        p = parts[i]
        if p.startswith(('<script', '<SCRIPT', '<style', '<STYLE', '{#', '{% trans', '{%trans', '{% blocktrans', '{%blocktrans')):
            continue

        def replace_text_node(match):
            prefix = match.group(1)
            raw_text = match.group(2)
            suffix = match.group(3)
            
            s = re.sub(r'\s+', ' ', raw_text).strip()
            if not s or s.startswith('{%') or s.startswith('{{') or not any(c.isalpha() for c in s):
                return match.group(0)
            if '{{' in s or '{%' in s:
                return match.group(0)
            if s.startswith('&') and s.endswith(';'):
                return match.group(0)

            # Ignore pure javascript or CSS fragments if any
            if any(k in s for k in ['function(', '=>', 'var ', 'const ', 'let ', ';', '{', '}']):
                return match.group(0)

            if len(s) >= 2 and any(ch.isalpha() for ch in s):
                clean_s = s.replace('"', '\\"')
                extracted.add(s)
                return f'{prefix}{{% trans "{clean_s}" %}}{suffix}'
            return match.group(0)

        # Single-line text
        p = re.sub(r'(>[\s]*)([^<>{}\n\r]+?)([\s]*<)', replace_text_node, p)
        # Multiline text
        p = re.sub(r'(>[\s]*\n\s*)([^<>{]+?)([\s]*\n\s*<)', replace_text_node, p)

        # Attributes
        def replace_attr(match):
            attr_name = match.group(1)
            val = match.group(2)
            s = re.sub(r'\s+', ' ', val).strip()
            if not s or s.startswith('{%') or s.startswith('{{') or not any(c.isalpha() for c in s):
                return match.group(0)
            if '{{' in s or '{%' in s:
                return match.group(0)
            clean_s = s.replace("'", "\\'")
            extracted.add(s)
            return f'{attr_name}="{{% trans \'{clean_s}\' %}}"'

        p = re.sub(r'\b(placeholder|title|aria-label)=["\']([^"\'{}]*?[a-zA-Z]{3,}[^"\'{}]*?)["\']', replace_attr, p)

        parts[i] = p

    return ''.join(parts), extracted

# 1. Localize templates
all_new_strings = set()
for path in target_files:
    if not os.path.exists(path):
        print(f"Skipping {path} (not found)")
        continue
    with open(path, 'r', encoding='utf-8', errors='ignore') as fp:
        original = fp.read()
    new_html, extracted = safe_wrap_html(original)
    with open(path, 'w', encoding='utf-8') as fp:
        fp.write(new_html)
    all_new_strings.update(extracted)
    print(f"Processed {path}: extracted {len(extracted)} strings.")

print(f"\nTotal unique strings across all processed templates: {len(all_new_strings)}")

# 2. Check existing translations
existing_catalog = {}
if os.path.exists('locale/fr/LC_MESSAGES/django.mo'):
    with open('locale/fr/LC_MESSAGES/django.mo', 'rb') as fp:
        g = gettext.GNUTranslations(fp)
        existing_catalog = g._catalog

strings_to_translate = [s for s in sorted(all_new_strings) if s not in existing_catalog or existing_catalog[s] == s]
print(f"Strings needing French translation: {len(strings_to_translate)}")

# 3. Batch translate
translations_map = {}
batch_size = 20
total_batches = (len(strings_to_translate) + batch_size - 1) // batch_size

for b_idx in range(total_batches):
    batch = strings_to_translate[b_idx*batch_size : (b_idx+1)*batch_size]
    print(f"Translating batch {b_idx+1}/{total_batches} ({len(batch)} items)...")
    for s in batch:
        try:
            q = urllib.parse.quote(s)
            url = f"https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=fr&dt=t&q={q}"
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode('utf-8'))
                fr = "".join([part[0] for part in data[0] if part[0]])
                translations_map[s] = fr
        except Exception as e:
            print(f"  Failed '{s[:30]}': {e}")
            translations_map[s] = s
        time.sleep(0.04)

print(f"Successfully obtained {len(translations_map)} translations.")

# Save raw translations backup
with open('scripts/new_translations.json', 'w', encoding='utf-8') as fp:
    json.dump(translations_map, fp, indent=2, ensure_ascii=False)

# 4. Inject into scripts/build_locale.py
with open('scripts/build_locale.py', 'r', encoding='utf-8') as fp:
    build_py = fp.read()

marker = "    # ── Authenticated User, Dashboard, Employer & Profile Translations ──"
if marker in build_py:
    lines = []
    for en, fr in translations_map.items():
        if en and fr:
            esc_en = en.replace('\\', '\\\\').replace("'", "\\'")
            esc_fr = fr.replace('\\', '\\\\').replace("'", "\\'")
            lines.append(f"    '{esc_en}': '{esc_fr}',")
    inject_block = marker + "\n" + "\n".join(lines)
    build_py = build_py.replace(marker, inject_block, 1)
    with open('scripts/build_locale.py', 'w', encoding='utf-8') as fp:
        fp.write(build_py)
    print("Injected all new translations into scripts/build_locale.py")
else:
    print("Marker not found in build_locale.py!")

# 5. Compile django.po & django.mo
import subprocess
print("Compiling PO and MO files...")
out = subprocess.check_output([sys.executable, 'scripts/build_locale.py'], text=True)
print(out)
