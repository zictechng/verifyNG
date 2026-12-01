import os, django, re
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

# Scan all templates for status card blocks:
# E.g. {% if ...status == '...' %}, {% elif ...status == '...' %}, or card with badge or status
status_pattern = re.compile(r'{%\s*(?:if|elif)\s+[^%]*?(?:status|state|verification)[^%]*?==[^%]*?%}(.*?)(?={%\s*(?:elif|else|endif)\s+|$)', re.DOTALL)

found_status_blocks = []

for root, dirs, files in os.walk('templates'):
    for f in files:
        if f.endswith('.html'):
            p = os.path.join(root, f)
            with open(p, 'r', encoding='utf-8', errors='ignore') as fp:
                content = fp.read()
            
            for m in status_pattern.finditer(content):
                block = m.group(1).strip()
                # Find visible text inside this block that has no trans tag
                for line in block.splitlines():
                    s = line.strip()
                    if not s or s.startswith('{%') or s.startswith('{#') or s.startswith('<!--') or s.startswith('<script'):
                        continue
                    no_html = re.sub(r'<[^>]+>', ' ', s)
                    no_django = re.sub(r'\{%.*?%\}', '', no_html)
                    no_django = re.sub(r'\{\{.*?\}\}', '', no_django)
                    clean = ' '.join(no_django.split()).strip()
                    words = [w for w in clean.split() if w.isalpha()]
                    if len(words) >= 3 and '{% trans' not in s and '{% blocktrans' not in s:
                        found_status_blocks.append((p, clean))

print(f"Total untranslated status card text lines found: {len(found_status_blocks)}")
with open('untranslated_status_cards.txt', 'w', encoding='utf-8') as out:
    for p, txt in found_status_blocks:
        out.write(f"{p}: {txt}\n")

print("Saved to untranslated_status_cards.txt")
