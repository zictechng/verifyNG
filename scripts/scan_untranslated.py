from pathlib import Path
import re

for filepath in [
    'templates/public/home.html',
    'templates/public/check.html',
    'templates/public/business.html',
    'templates/public/safety_security.html',
    'templates/public/base.html',
]:
    content = Path(filepath).read_text(encoding='utf-8')
    # strip <style>...</style> and <script>...</script>
    no_style = re.sub(r'<style.*?>.*?</style>', '', content, flags=re.DOTALL)
    no_script = re.sub(r'<script.*?>.*?</script>', '', no_style, flags=re.DOTALL)
    
    lines = no_script.splitlines()
    untranslated = []
    for i, line in enumerate(lines, 1):
        s = line.strip()
        if not s or s.startswith('<!--') or s.startswith('{%') or s.startswith('<svg') or s.startswith('<path') or s.startswith('<polygon') or s.startswith('<circle') or s.startswith('<line') or s.startswith('<polyline') or s.startswith('<rect'):
            continue
        # strip all trans tags
        trans_stripped = re.sub(r'{%\s*trans\s+[\'"].*?[\'"]\s*%}', '', s)
        # strip html tags
        text = re.sub(r'<[^>]+>', ' ', trans_stripped).strip()
        text = re.sub(r'\s+', ' ', text).strip()
        # strip punctuation, numbers, currencies
        letters_only = re.sub(r'[^a-zA-Z]', '', text)
        if len(letters_only) > 3 and not text.startswith('&'):
            untranslated.append((i, text))
            
    print(f"=== {filepath}: {len(untranslated)} untranslated HTML lines ===")
    for idx, txt in untranslated:
        print(f"  Line {idx}: {txt[:80]}")
