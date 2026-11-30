import re

def safe_wrap_html(content):
    # Ensure {% load i18n %} is present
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

    # Split content by <script>, <style>, {#...#}, and {%...%}
    parts = re.split(r'(<script[\s\S]*?</script>|<style[\s\S]*?</style>|{#[\s\S]*?#}|{%\s*blocktrans[\s\S]*?{%\s*endblocktrans\s*%}|{%\s*trans[\s\S]*?%})', content, flags=re.I)

    for i in range(len(parts)):
        p = parts[i]
        if p.startswith(('<script', '<SCRIPT', '<style', '<STYLE', '{#', '{% trans', '{%trans', '{% blocktrans', '{%blocktrans')):
            continue

        def replace_text_node(match):
            prefix = match.group(1)
            raw_text = match.group(2)
            suffix = match.group(3)
            
            # Collapse internal whitespace for standard translation string
            s = re.sub(r'\s+', ' ', raw_text).strip()
            
            if not s or s.startswith('{%') or s.startswith('{{') or not any(c.isalpha() for c in s):
                return match.group(0)
            
            if '{{' in s or '{%' in s:
                return match.group(0)

            # Avoid HTML entity only
            if s.startswith('&') and s.endswith(';'):
                return match.group(0)

            if len(s) >= 2 and any(ch.isalpha() for ch in s):
                clean_s = s.replace('"', '\\"')
                extracted.add(s)
                return f'{prefix}{{% trans "{clean_s}" %}}{suffix}'
            return match.group(0)

        # Match text between > and < (including multiline)
        p = re.sub(r'(>[\s]*)([^<>{}\n\r]+?)([\s]*<)', replace_text_node, p)
        # For multiline text between > and <
        p = re.sub(r'(>[\s]*\n\s*)([^<>{]+?)([\s]*\n\s*<)', replace_text_node, p)

        # Attributes
        def replace_attr(match):
            attr_name = match.group(1)
            val = match.group(2)
            s = re.sub(r'\s+', ' ', val).strip()
            if not s or s.startswith('{%') or s.startswith('{{') or not any(c.isalpha() for c in s):
                return match.group(0)
            clean_s = s.replace("'", "\\'")
            extracted.add(s)
            return f'{attr_name}="{{% trans \'{clean_s}\' %}}"'

        p = re.sub(r'\b(placeholder|title|aria-label)=["\']([^"\'{}]*?[a-zA-Z]{3,}[^"\'{}]*?)["\']', replace_attr, p)

        parts[i] = p

    return ''.join(parts), extracted

sample = """
<div class="mb-4">
    <h1 class="h4 fw-bold mb-1">Verify Account</h1>
    <p class="small text-muted mb-0">
        Select your preferred verification method to activate your profile and unlock platform services.
    </p>
    <a href="/somewhere/" title="Click to view details">View</a>
</div>
"""

res, ext = safe_wrap_html(sample)
print("Result:")
print(res)
print("Extracted:")
for x in ext:
    print(" -", x)
