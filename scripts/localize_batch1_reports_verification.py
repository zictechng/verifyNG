import re, os

def ensure_load_i18n(content):
    if '{% load' in content and 'i18n' in content:
        return content
    # Add i18n after {% extends ... %}
    m = re.search(r'({%\s*extends\s+[\'"][^\'"]+[\'"]\s*%})', content)
    if m:
        ext = m.group(1)
        return content.replace(ext, ext + "\n{% load i18n %}", 1)
    return "{% load i18n %}\n" + content

# Map of (file_path -> list of (raw_pattern, replacement_pattern))
replacements = {}

# 1. templates/reports/my_reports.html
replacements['templates/reports/my_reports.html'] = [
    (r'{% block title %}My Submitted Reports \|', r'{% block title %}{% trans "My Submitted Reports" %} |'),
    (r'>&larr; Back to Dashboard<', r'>{% trans "← Back to Dashboard" %}<'),
    (r'>&larr; Back to Member Portal<', r'>{% trans "← Back to Member Portal" %}<'),
    (r'>My Submitted Fraud Reports<', r'>{% trans "My Submitted Fraud Reports" %}<'),
    (r'>Track the review status of reports you have filed, or add further supporting documentary evidence\.<', r'>{% trans "Track the review status of reports you have filed, or add further supporting documentary evidence." %}<'),
    (r'>\+ File New Report<', r'>{% trans "+ File New Report" %}<'),
    (r'>Total Submitted<', r'>{% trans "Total Submitted" %}<'),
    (r'>Under Review<', r'>{% trans "Under Review" %}<'),
    (r'>Published<', r'>{% trans "Published" %}<'),
    (r'>Resolved / Closed<', r'>{% trans "Resolved / Closed" %}<'),
    (r'<th class="ps-4">Reference</th>', r'<th class="ps-4">{% trans "Reference" %}</th>'),
    (r'<th>Suspect / Subject</th>', r'<th>{% trans "Suspect / Subject" %}</th>'),
    (r'<th>Report Title</th>', r'<th>{% trans "Report Title" %}</th>'),
    (r'<th>Status</th>', r'<th>{% trans "Status" %}</th>'),
    (r'<th>Evidence</th>', r'<th>{% trans "Evidence" %}</th>'),
    (r'<th>Submitted</th>', r'<th>{% trans "Submitted" %}</th>'),
    (r'<th class="pe-4 text-end">Action</th>', r'<th class="pe-4 text-end">{% trans "Action" %}</th>'),
    (r'Incident: ', r'{% trans "Incident:" %} '),
    (r'Date of Incident: ', r'{% trans "Date of Incident:" %} '),
    (r'{{ report\.evidence_files\.count }} evidence file{{ report\.evidence_files\.count\|pluralize }}', r'{% if report.evidence_files.count == 1 %}{% trans "1 evidence file" %}{% else %}{% blocktrans with count=report.evidence_files.count %}{{ count }} evidence files{% endblocktrans %}{% endif %}'),
    (r'>View Details &amp; Add Evidence &rarr;<', r'>{% trans "View Details & Add Evidence →" %}<'),
    (r'>No Fraud Reports Submitted Yet<', r'>{% trans "No Fraud Reports Submitted Yet" %}<'),
    (r'>You have not filed any suspicious activity or fraud reports under your account\. If you encountered an unfulfilled transaction or scam, document it to protect the public\.<', r'>{% trans "You have not filed any suspicious activity or fraud reports under your account. If you encountered an unfulfilled transaction or scam, document it to protect the public." %}<'),
    (r'>\+ Report Fraudulent Activity<', r'>{% trans "+ Report Fraudulent Activity" %}<'),
]

# 2. templates/reports/my_disputes.html
replacements['templates/reports/my_disputes.html'] = [
    (r'{% block title %}Disputes & Allegations on Record \|', r'{% block title %}{% trans "Disputes & Allegations on Record" %} |'),
    (r'>&larr; Back to Dashboard<', r'>{% trans "← Back to Dashboard" %}<'),
    (r'>&larr; Back to Admin Portal<', r'>{% trans "← Back to Admin Portal" %}<'),
    (r'>&larr; Back to Account Hub<', r'>{% trans "← Back to Account Hub" %}<'),
    (r'>Disputes &amp; Allegations on Record<', r'>{% trans "Disputes & Allegations on Record" %}<'),
    (r'{{ pending_allegations_count }} Action Required', r'{{ pending_allegations_count }} {% trans "Action Required" %}'),
    (r'Review fraud or workplace misconduct reports filed where you or your registered entity is named, track fair-hearing response deadlines, and submit your formal statement of defense\.', r'{% trans "Review fraud or workplace misconduct reports filed where you or your registered entity is named, track fair-hearing response deadlines, and submit your formal statement of defense." %}'),
    (r'>Total Allegations on Record<', r'>{% trans "Total Allegations on Record" %}<'),
    (r'>Action Required \(7-Day Window\)<', r'>{% trans "Action Required (7-Day Window)" %}<'),
    (r'>Disputes Under Review<', r'>{% trans "Disputes Under Review" %}<'),
    (r'>Resolved / Restricted<', r'>{% trans "Resolved / Restricted" %}<'),
    (r'>All\s*</a>', r'>{% trans "All" %}</a>'),
    (r'Action Required {% if action_required_count > 0 %}\({{ action_required_count }}\){% endif %}', r'{% trans "Action Required" %} {% if action_required_count > 0 %}({{ action_required_count }}){% endif %}'),
    (r'>Dispute Lodged\s*</a>', r'>{% trans "Dispute Lodged" %}</a>'),
    (r'>Resolved / Concluded\s*</a>', r'>{% trans "Resolved / Concluded" %}</a>'),
    (r'placeholder="Search by ref, subject, or report title\.\.\."', r'placeholder="{% trans \'Search by ref, subject, or report title...\' %}"'),
    (r'>Search</button>', r'>{% trans "Search" %}</button>'),
    (r'>Clear</a>', r'>{% trans "Clear" %}</a>'),
    (r'<th class="ps-3">Reference</th>', r'<th class="ps-3">{% trans "Reference" %}</th>'),
    (r'<th>Subject Named</th>', r'<th>{% trans "Subject Named" %}</th>'),
    (r'<th>Allegation &amp; Case Title</th>', r'<th>{% trans "Allegation & Case Title" %}</th>'),
    (r'<th>Status</th>', r'<th>{% trans "Status" %}</th>'),
    (r'<th>Response Deadline</th>', r'<th>{% trans "Response Deadline" %}</th>'),
    (r'<th class="pe-3 text-end">Action</th>', r'<th class="pe-3 text-end">{% trans "Action" %}</th>'),
    (r'>Submit Statement of Defense &rarr;<', r'>{% trans "Submit Statement of Defense →" %}<'),
    (r'>View Report \(Window Closed\)<', r'>{% trans "View Report (Window Closed)" %}<'),
    (r'>View Report &amp; Dispute Status<', r'>{% trans "View Report & Dispute Status" %}<'),
    (r'>No Active Allegations or Disputes on Record<', r'>{% trans "No Active Allegations or Disputes on Record" %}<'),
    (r'No reports matched your search criteria\. Try resetting your filter\.', r'{% trans "No reports matched your search criteria. Try resetting your filter." %}'),
    (r'Your profile and credentials are clear\. No pending fraud or workplace misconduct filings have named you or your registered entities\.', r'{% trans "Your profile and credentials are clear. No pending fraud or workplace misconduct filings have named you or your registered entities." %}'),
    (r'>Clear Filter<', r'>{% trans "Clear Filter" %}<'),
    (r'>Back to Dashboard<', r'>{% trans "Back to Dashboard" %}<'),
    (r'>Back to Admin Portal<', r'>{% trans "Back to Admin Portal" %}<'),
    (r'>Back to Account Hub<', r'>{% trans "Back to Account Hub" %}<'),
]

# 3. templates/verification/request_list.html
replacements['templates/verification/request_list.html'] = [
    (r'{% block title %}My Verifications \|', r'{% block title %}{% trans "My Verifications" %} |'),
    (r'>&larr; Back to Dashboard<', r'>{% trans "← Back to Dashboard" %}<'),
    (r'>&larr; Back to Member Portal<', r'>{% trans "← Back to Member Portal" %}<'),
    (r'>My Verification Requests<', r'>{% trans "My Verification Requests" %}<'),
    (r'>Background and identity verifications submitted under your account\.<', r'>{% trans "Background and identity verifications submitted under your account." %}<'),
    (r'>\+ New Request<', r'>{% trans "+ New Request" %}<'),
    (r'>Total Requests<', r'>{% trans "Total Requests" %}<'),
    (r'>Completed<', r'>{% trans "Completed" %}<'),
    (r'>In Progress<', r'>{% trans "In Progress" %}<'),
    (r'>Pending<', r'>{% trans "Pending" %}<'),
    (r'<th>Reference</th>', r'<th>{% trans "Reference" %}</th>'),
    (r'<th>Target Subject</th>', r'<th>{% trans "Target Subject" %}</th>'),
    (r'<th>Type</th>', r'<th>{% trans "Type" %}</th>'),
    (r'<th>Status</th>', r'<th>{% trans "Status" %}</th>'),
    (r'<th>Date</th>', r'<th>{% trans "Date" %}</th>'),
    (r'<th class="text-end">Action</th>', r'<th class="text-end">{% trans "Action" %}</th>'),
    (r'>View Dossier &rarr;<', r'>{% trans "View Dossier →" %}<'),
    (r'>View Status &rarr;<', r'>{% trans "View Status →" %}<'),
    (r'>No Verification Requests Yet<', r'>{% trans "No Verification Requests Yet" %}<'),
    (r'>You have not submitted any verification requests under your account\. Start a new check to verify CAC records, phone numbers, or identity documents\.<', r'>{% trans "You have not submitted any verification requests under your account. Start a new check to verify CAC records, phone numbers, or identity documents." %}<'),
    (r'>Start Verification<', r'>{% trans "Start Verification" %}<'),
]

# 4. templates/payments/transaction_history.html
replacements['templates/payments/transaction_history.html'] = [
    (r'{% block title %}Transaction History —', r'{% block title %}{% trans "Transaction History" %} —'),
    (r'>Transaction History</h2>', r'>{% trans "Transaction History" %}</h2>'),
    (r'>Date</th>', r'>{% trans "Date" %}</th>'),
    (r'>Service / Plan</th>', r'>{% trans "Service / Plan" %}</th>'),
    (r'>Amount</th>', r'>{% trans "Amount" %}</th>'),
    (r'>Reference</th>', r'>{% trans "Reference" %}</th>'),
    (r'>Status</th>', r'>{% trans "Status" %}</th>'),
    (r'>Receipt</th>', r'>{% trans "Receipt" %}</th>'),
    (r'>Receipt &rarr;<', r'>{% trans "Receipt →" %}<'),
    (r'>No transactions yet<', r'>{% trans "No transactions yet" %}<'),
    (r'>When you subscribe to a plan or purchase checks, your transaction history will appear here\.<', r'>{% trans "When you subscribe to a plan or purchase checks, your transaction history will appear here." %}<'),
    (r'>View Pricing Plans<', r'>{% trans "View Pricing Plans" %}<'),
]

# 5. templates/payments/my_subscription.html
replacements['templates/payments/my_subscription.html'] = [
    (r'{% block title %}My Subscription —', r'{% block title %}{% trans "My Subscription" %} —'),
    (r'>My Subscription</h2>', r'>{% trans "My Subscription" %}</h2>'),
    (r'>Available Pre-Paid Balance<', r'>{% trans "Available Pre-Paid Balance" %}<'),
    (r'>Ready to apply toward candidate checks and verification requests anytime\.<', r'>{% trans "Ready to apply toward candidate checks and verification requests anytime." %}<'),
    (r'>View Transaction History &rarr;<', r'>{% trans "View Transaction History →" %}<'),
    (r'>Current Plan<', r'>{% trans "Current Plan" %}<'),
    (r'>Active Plan<', r'>{% trans "Active Plan" %}<'),
    (r'>Cancel Subscription<', r'>{% trans "Cancel Subscription" %}<'),
    (r'>Upgrade / Change Plan<', r'>{% trans "Upgrade / Change Plan" %}<'),
    (r'>Renew Plan<', r'>{% trans "Renew Plan" %}<'),
]

# 6. templates/employer/staff_check_list.html
replacements['templates/employer/staff_check_list.html'] = [
    (r'{% block title %}Staff Background Checks \|', r'{% block title %}{% trans "Staff Background Checks" %} |'),
    (r'>Employer Portal</span>', r'>{% trans "Employer Portal" %}</span>'),
    (r'>Staff Background Checks</h1>', r'>{% trans "Staff Background Checks" %}</h1>'),
    (r'>Submit and track verification checks for your staff members\.<', r'>{% trans "Submit and track verification checks for your staff members." %}<'),
    (r'>\+ New Staff Check<', r'>{% trans "+ New Staff Check" %}<'),
    (r'>⬇ Export CSV<', r'>{% trans "⬇ Export CSV" %}<'),
    (r'>Filter by Status:</label>', r'>{% trans "Filter by Status:" %}</label>'),
    (r'>Candidate / Employee<', r'>{% trans "Candidate / Employee" %}<'),
    (r'>Check Type<', r'>{% trans "Check Type" %}<'),
    (r'>Status<', r'>{% trans "Status" %}<'),
    (r'>Date Submitted<', r'>{% trans "Date Submitted" %}<'),
    (r'>Result<', r'>{% trans "Result" %}<'),
    (r'>Action<', r'>{% trans "Action" %}<'),
    (r'>View Report &rarr;<', r'>{% trans "View Report →" %}<'),
    (r'>No Staff Checks Found<', r'>{% trans "No Staff Checks Found" %}<'),
    (r'>You have not initiated any background checks for employees or candidates yet\.<', r'>{% trans "You have not initiated any background checks for employees or candidates yet." %}<'),
    (r'>Run First Staff Check<', r'>{% trans "Run First Staff Check" %}<'),
]

# 7. templates/employer/person_check.html
replacements['templates/employer/person_check.html'] = [
    (r'{% block title %}Person Quick-Check \|', r'{% block title %}{% trans "Person Quick-Check" %} |'),
    (r'>← Employer Portal<', r'>{% trans "← Employer Portal" %}<'),
    (r'>Person Quick-Check</h1>', r'>{% trans "Person Quick-Check" %}</h1>'),
    (r'Search for a person by their Nigerian phone number or NIN to see their {{ site_config\.site_name\|default:"VerifyNG" }} trust summary\.', r'{% blocktrans with site_name=site_config.site_name|default:"VerifyNG" %}Search for a person by their Nigerian phone number or NIN to see their {{ site_name }} trust summary.{% endblocktrans %}'),
    (r'>Phone Number or NIN</label>', r'>{% trans "Phone Number or NIN" %}</label>'),
    (r'placeholder="e\.g\. 08012345678 or 11-digit NIN"', r'placeholder="{% trans \'e.g. 08012345678 or 11-digit NIN\' %}"'),
    (r'>Run Quick-Check →</button>', r'>{% trans "Run Quick-Check →" %}</button>'),
]

# 8. templates/dashboard/who_checked_me.html
replacements['templates/dashboard/who_checked_me.html'] = [
    (r'{% block title %}Who Checked Me \|', r'{% block title %}{% trans "Who Checked Me" %} |'),
    (r'>Who Checked Me</h1>', r'>{% trans "Who Checked Me" %}</h1>'),
    (r'>See which organisations and employers have performed verification or background checks against your identity\.<', r'>{% trans "See which organisations and employers have performed verification or background checks against your identity." %}<'),
    (r'>Enter your NIN to check<', r'>{% trans "Enter your NIN to check" %}<'),
    (r'>Your NIN is hashed securely and never stored in plain text\.<', r'>{% trans "Your NIN is hashed securely and never stored in plain text." %}<'),
    (r'>Check Now →</button>', r'>{% trans "Check Now →" %}</button>'),
    (r'>Organisation / Employer<', r'>{% trans "Organisation / Employer" %}<'),
    (r'>Industry<', r'>{% trans "Industry" %}<'),
    (r'>Purpose<', r'>{% trans "Purpose" %}<'),
    (r'>No checks found for this identity\.<', r'>{% trans "No checks found for this identity." %}<'),
]

# Apply all replacements
for path, rules in replacements.items():
    if not os.path.exists(path):
        print(f"File not found: {path}")
        continue
    with open(path, 'r', encoding='utf-8') as fp:
        content = fp.read()
    content = ensure_load_i18n(content)
    changed = 0
    for pat, rep in rules:
        new_content = re.sub(pat, rep, content)
        if new_content != content:
            changed += 1
            content = new_content
    with open(path, 'w', encoding='utf-8') as fp:
        fp.write(content)
    print(f"Localized {path}: applied {changed}/{len(rules)} replacements.")
