import os, re, gettext

with open('locale/fr/LC_MESSAGES/django.mo', 'rb') as fp:
    trans = gettext.GNUTranslations(fp)

trans_re = re.compile(r'{%\s*trans\s+([\'"])(.*?)\1(?:\s+as\s+\w+)?\s*%}')

missing = set()
total = 0

for root, dirs, files in os.walk('templates'):
    for f in files:
        if f.endswith('.html'):
            p = os.path.join(root, f)
            with open(p, 'r', encoding='utf-8', errors='ignore') as fp:
                c = fp.read()
            for q, s in trans_re.findall(c):
                s = s.strip()
                total += 1
                t = trans.gettext(s)
                if t == s:
                    # check %% variant
                    t2 = trans.gettext(s.replace('%', '%%'))
                    if t2 == s:
                        missing.add(s)

print(f"Total trans tags across codebase: {total}")
print(f"Missing in django.mo: {len(missing)}")
for s in sorted(list(missing))[:30]:
    print(" -", s[:70])
if len(missing) > 30:
    print(f"... and {len(missing) - 30} more")
