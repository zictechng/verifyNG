import os, re, json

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
    'templates/reports/my_reports.html',
    'templates/reports/my_disputes.html',
    'templates/verification/request_list.html',
    'templates/payments/transaction_history.html',
    'templates/payments/my_subscription.html',
    'templates/employer/staff_check_list.html',
    'templates/employer/person_check.html',
    'templates/dashboard/who_checked_me.html',
    'templates/users/register_employer.html',
    'templates/users/register_agency.html',
    'templates/users/register_company.html',
    'templates/users/password_change_form.html',
    'templates/users/password_change_done.html',
    'templates/users/delete_account.html',
    'templates/users/account_suspended.html',
    'templates/notifications/notification_list.html',
]

def extract_strings_from_file(filepath):
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as fp:
        content = fp.read()

    # Protect code, script, style, comments, SVG
    content_clean = re.sub(r'<script[\s\S]*?</script>', '', content, flags=re.I)
    content_clean = re.sub(r'<style[\s\S]*?</style>', '', content_clean, flags=re.I)
    content_clean = re.sub(r'<svg[\s\S]*?</svg>', '', content_clean, flags=re.I)
    content_clean = re.sub(r'<code[\s\S]*?</code>', '', content_clean, flags=re.I)
    content_clean = re.sub(r'{#[\s\S]*?#}', '', content_clean)

    # Find {% trans "..." %}
    trans_matches = re.findall(r'{%\s*trans\s+([\'"])(.*?)\1(?:\s+as\s+\w+)?\s*%}', content)
    
    # Find text between tags >text<
    tag_matches = re.findall(r'>([^<>{}\n\r\t][^<>{}\r\n]*?[^<>{}\n\r\t])<', content_clean)
    
    # Find attributes
    attr_matches = re.findall(r'\s(?:placeholder|title|aria-label)=["\']([^"\'{}]*?[a-zA-Z]{3,}[^"\'{}]*?)["\']', content_clean)

    results = set()
    for _, s in trans_matches:
        results.add(s.strip())
    for s in tag_matches:
        s = s.strip()
        if len(s) >= 2 and any(c.isalpha() for c in s) and not s.startswith('&') and not s.endswith(';'):
            results.add(s)
    for s in attr_matches:
        s = s.strip()
        if len(s) >= 2 and any(c.isalpha() for c in s):
            results.add(s)

    return sorted(list(results))

all_extracted = {}
for f in target_files:
    if os.path.exists(f):
        strings = extract_strings_from_file(f)
        all_extracted[f] = strings

with open('scripts/extracted_strings.json', 'w', encoding='utf-8') as fp:
    json.dump(all_extracted, fp, indent=2, ensure_ascii=False)

unique_total = set()
for f, s_list in all_extracted.items():
    unique_total.update(s_list)

print(f"Extracted {len(unique_total)} unique strings across {len(all_extracted)} files.")
