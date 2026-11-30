import os, re, sys, time, json, urllib.request, urllib.parse, gettext

with open('locale/fr/LC_MESSAGES/django.mo', 'rb') as fp:
    trans = gettext.GNUTranslations(fp)

trans_re = re.compile(r'{%\s*trans\s+([\'"])(.*?)\1(?:\s+as\s+\w+)?\s*%}')

missing = set()
for root, dirs, files in os.walk('templates'):
    for f in files:
        if f.endswith('.html'):
            p = os.path.join(root, f)
            with open(p, 'r', encoding='utf-8', errors='ignore') as fp:
                c = fp.read()
            for q, s in trans_re.findall(c):
                s = s.strip()
                t = trans.gettext(s)
                if t == s:
                    t2 = trans.gettext(s.replace('%', '%%'))
                    if t2 == s:
                        # Skip pure usernames/handles/symbols
                        if not s.startswith('@') and any(ch.isalpha() for ch in s):
                            missing.add(s)

print(f"Translating {len(missing)} remaining missing phrases...")

translations = {}
for s in sorted(list(missing)):
    try:
        q = urllib.parse.quote(s)
        url = f"https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=fr&dt=t&q={q}"
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            fr = "".join([part[0] for part in data[0] if part[0]])
            translations[s] = fr
    except Exception as e:
        print(f"Error on '{s}': {e}")
        translations[s] = s
    time.sleep(0.04)

print(f"Obtained {len(translations)} translations.")

# Inject into scripts/build_locale.py
with open('scripts/build_locale.py', 'r', encoding='utf-8') as fp:
    build_py = fp.read()

marker = "    # ── Authenticated User, Dashboard, Employer & Profile Translations ──"
if marker in build_py:
    lines = []
    for en, fr in translations.items():
        esc_en = en.replace('\\', '\\\\').replace("'", "\\'")
        esc_fr = fr.replace('\\', '\\\\').replace("'", "\\'")
        lines.append(f"    '{esc_en}': '{esc_fr}',")
    build_py = build_py.replace(marker, marker + "\n" + "\n".join(lines), 1)
    with open('scripts/build_locale.py', 'w', encoding='utf-8') as fp:
        fp.write(build_py)
    print("Injected into scripts/build_locale.py")

# Compile
import subprocess
out = subprocess.check_output([sys.executable, 'scripts/build_locale.py'], text=True)
print(out)
