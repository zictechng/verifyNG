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

    # Split content by <script>...</script>, <style>...</style>, {#...#}, and {%...%}
    # so we NEVER touch code or existing Django tags!
    parts = re.split(r'(<script[\s\S]*?</script>|<style[\s\S]*?</style>|{#[\s\S]*?#}|{%\s*blocktrans[\s\S]*?{%\s*endblocktrans\s*%}|{%\s*trans[\s\S]*?%})', content, flags=re.I)

    for i in range(len(parts)):
        p = parts[i]
        # Skip scripts, styles, comments, trans tags
        if p.startswith(('<script', '<SCRIPT', '<style', '<STYLE', '{#', '{% trans', '{%trans', '{% blocktrans', '{%blocktrans')):
            continue

        # Replace plain text between tags >text<
        def replace_text_node(match):
            prefix = match.group(1) # '>' or '>\n  '
            raw_text = match.group(2)
            suffix = match.group(3) # '<' or '\n<'
            
            s = raw_text.strip()
            # If empty, or just symbols, or already django tag, skip
            if not s or s.startswith('{%') or s.startswith('{{') or not any(c.isalpha() for c in s):
                return match.group(0)
            
            # If has django variables inside like 'Incident: {{ date }}', don't break it
            if '{{' in s:
                return match.group(0)

            # If it's a valid sentence / phrase / label / button text
            if len(s) >= 2 and any(ch.isalpha() for ch in s):
                # escape quotes for trans
                clean_s = s.replace('"', '\\"')
                extracted.add(s)
                return f'{prefix}{{% trans "{clean_s}" %}}{suffix}'
            return match.group(0)

        # Match text between > and <
        p = re.sub(r'(>[\s]*)([^<>{}\r\n]+?)([\s]*<)', replace_text_node, p)

        # Also replace placeholder="Text"
        def replace_attr_placeholder(match):
            attr_name = match.group(1)
            val = match.group(2)
            s = val.strip()
            if not s or s.startswith('{%') or s.startswith('{{') or not any(c.isalpha() for c in s):
                return match.group(0)
            clean_s = s.replace("'", "\\'")
            extracted.add(s)
            return f'{attr_name}="{{% trans \'{clean_s}\' %}}"'

        p = re.sub(r'\b(placeholder|title|aria-label)=["\']([^"\'{}]*?[a-zA-Z]{3,}[^"\'{}]*?)["\']', replace_attr_placeholder, p)

        parts[i] = p

    new_content = ''.join(parts)
    return new_content, extracted

sample = """
<div>
    <h1>Hello World</h1>
    <p>Please enter your name.</p>
    <input type="text" placeholder="Your full name">
    <script>
        var x = "Do not touch this text";
    </script>
</div>
"""

res, ext = safe_wrap_html(sample)
print("Result:")
print(res)
print("Extracted:", ext)
