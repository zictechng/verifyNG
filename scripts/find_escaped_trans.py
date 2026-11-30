import os

for root, dirs, files in os.walk('templates'):
    for f in files:
        if f.endswith('.html'):
            p = os.path.join(root, f)
            with open(p, 'r', encoding='utf-8', errors='ignore') as fp:
                lines = fp.readlines()
            for i, l in enumerate(lines):
                if "{% trans \\'" in l or '{% trans \\"' in l:
                    print(f"{p}:{i+1}: {l.strip()[:100]}")
