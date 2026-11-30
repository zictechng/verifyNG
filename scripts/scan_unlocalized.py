import re, os

target_files = [
    'templates/users/verify_account.html',
    'templates/reports/dispute_form.html',
    'templates/reports/create_report.html',
    'templates/verification/request_form.html',
    'templates/verification/request_detail.html',
    'templates/verification/my_certificates_list.html',
    'templates/verification/certificate_apply.html',
    'templates/payments/merchant_landing.html',
    'templates/payments/plans.html',
    'templates/employer/certificate_verify.html',
    'templates/employer/profile.html',
]

def extract_strings(filepath):
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as fp:
        content = fp.read()

    # Remove script, style, svg, comments
    content_clean = re.sub(r'<script[\s\S]*?</script>', '', content, flags=re.I)
    content_clean = re.sub(r'<style[\s\S]*?</style>', '', content_clean, flags=re.I)
    content_clean = re.sub(r'<svg[\s\S]*?</svg>', '', content_clean, flags=re.I)
    content_clean = re.sub(r'{#[\s\S]*?#}', '', content_clean)
    # Remove existing trans and blocktrans
    content_clean = re.sub(r'{%\s*trans[\s\S]*?%}', '', content_clean)
    content_clean = re.sub(r'{%\s*blocktrans[\s\S]*?{% endblocktrans %}', '', content_clean)

    # Find text between tags >text<
    matches = re.findall(r'>([^<>{}\n\r\t][^<>{}\r\n]*?[^<>{}\n\r\t])<', content_clean)
    strings = []
    for m in matches:
        s = m.strip()
        # ignore pure numbers, punctuation, short symbols
        if len(s) >= 3 and any(c.isalpha() for c in s) and not s.startswith('&') and not s.endswith(';'):
            strings.append(s)

    # Also find placeholder="..." and title="..." and aria-label="..."
    attr_matches = re.findall(r'\s(?:placeholder|title|aria-label)=["\']([^"\'{}]*?[a-zA-Z]{3,}[^"\'{}]*?)["\']', content_clean)
    for a in attr_matches:
        s = a.strip()
        if len(s) >= 3:
            strings.append(s)

    return list(set(strings))

total = 0
for f in target_files:
    if os.path.exists(f):
        s_list = extract_strings(f)
        total += len(s_list)
        print(f"{f}: {len(s_list)} unique user-facing strings")
print(f"Total strings to localize: {total}")
