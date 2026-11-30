import os
import re

alerts_found = []

for root, dirs, files in os.walk('templates'):
    for f in files:
        if f.endswith('.html'):
            filepath = os.path.join(root, f)
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as fp:
                lines = fp.readlines()
                in_alert = False
                alert_type = ''
                alert_start = 0
                for idx, line in enumerate(lines, 1):
                    if 'alert alert-' in line or 'vng-card' in line or 'card bg-' in line:
                        in_alert = True
                        alert_start = idx
                    
                    if in_alert:
                        # check for raw english phrases that should be translated
                        matches = re.findall(r'>([^<>{}\n]+)<', line)
                        for m in matches:
                            text = m.strip()
                            if text and len(text) > 4 and not text.startswith('&') and not text.isdigit():
                                # ignore script, style, comments
                                if not any(k in text.lower() for k in ['function', 'var ', 'const ', 'let ', 'return ', 'window.', 'console.']):
                                    # If it contains ASCII letters and isn't inside {% trans %} or {% blocktrans %}
                                    if re.search(r'[A-Za-z]', text):
                                        if '{%' not in line and '%}' not in line:
                                            alerts_found.append((filepath, idx, text))
                        
                        if '</div>' in line and idx - alert_start > 15:
                            in_alert = False

print(f"Total potential raw text occurrences in cards/alerts: {len(alerts_found)}")
# Output top 30 unique phrases
unique_phrases = sorted(list(set(t for _, _, t in alerts_found)))
print(f"Unique phrases count: {len(unique_phrases)}")
for p in unique_phrases[:40]:
    print(" -", p)
