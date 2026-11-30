from pathlib import Path

p = Path('templates/public/safety_security.html')
content = p.read_text(encoding='utf-8')

replacements = [
    # Section 2
    ('Why {{ site_config.site_name|default:"VerifyNG" }} Was Created',
     '{% trans "Why VerifyNG Was Created" %}'),
    ('Millions of hard-working Nigerians buy, sell, and send money online every single day on Instagram, WhatsApp, and banking apps. But fake sellers and online scammers have cost people millions of Naira in hard-earned savings.',
     '{% trans "Millions of hard-working Nigerians buy, sell, and send money online every single day on Instagram, WhatsApp, and banking apps. But fake sellers and online scammers have cost people millions of Naira in hard-earned savings." %}'),
    ('Fraudulent Instagram, WhatsApp, and Facebook sellers who clone legitimate store names, demand 100% upfront payment, and instantly block buyers upon receiving funds.',
     '{% trans "Fraudulent Instagram, WhatsApp, and Facebook sellers who clone legitimate store names, demand 100% upfront payment, and instantly block buyers upon receiving funds." %}'),
    ('Vendors losing merchandise to sophisticated fake SMS bank alerts, forged CAC certificates, and impersonators posing as authorized business directors or dispatch logistics.',
     '{% trans "Vendors losing merchandise to sophisticated fake SMS bank alerts, forged CAC certificates, and impersonators posing as authorized business directors or dispatch logistics." %}'),
    ('Instead of crying over lost money, waiting weeks for bank recalls, or queuing at police stations after being scammed, {{ site_config.site_name|default:"VerifyNG" }} lets you check the truth in 10 seconds so you never send money into a trap.',
     '{% trans "Instead of crying over lost money, waiting weeks for bank recalls, or queuing at police stations after being scammed, VerifyNG lets you check the truth in 10 seconds so you never send money into a trap." %}'),

    # Section 3
    ('5 Golden Rules to Protect Yourself Online',
     '{% trans "5 Golden Rules to Protect Yourself Online" %}'),
    ('Follow these battle-tested security practices before making any online purchase, hiring a contractor, or transferring funds to an unverified individual or business.',
     '{% trans "Follow these battle-tested security practices before making any online purchase, hiring a contractor, or transferring funds to an unverified individual or business." %}'),
    ('<span class="safety-rule-badge bg-danger text-white">Critical</span>',
     '<span class="safety-rule-badge bg-danger text-white">{% trans "Critical" %}</span>'),
    ('Before sending money to any individual or business, copy their 10-digit bank account number and phone number and paste them into <a href="{% url \'check\' %}" class="fw-bold text-primary">{{ site_config.site_name|default:"VerifyNG" }} Quick Check</a>. You will immediately see if other victims have flagged the account for fraudulent activity.',
     '{% trans "Before sending money to any individual or business, copy their 10-digit bank account number and phone number and paste them into our Quick Check. You will immediately see if other victims have flagged the account for fraudulent activity." %}'),
    ('<span class="safety-rule-badge bg-warning text-dark">Watch Out</span>',
     '<span class="safety-rule-badge bg-warning text-dark">{% trans "Watch Out" %}</span>'),
    ('If an online store calls itself "Lagos Luxury Hub" but asks you to pay into a personal savings account under an unrelated individual\'s name with excuses like "that\'s our accountant\'s account," stop immediately. Demand a verified corporate bank account that matches their registered business name.',
     '{% trans "If an online store calls itself \"Lagos Luxury Hub\" but asks you to pay into a personal savings account under an unrelated individual\'s name with excuses like \"that\'s our accountant\'s account,\" stop immediately. Demand a verified corporate bank account that matches their registered business name." %}'),
    ('<span class="safety-rule-badge bg-info text-dark">Psychology</span>',
     '<span class="safety-rule-badge bg-info text-dark">{% trans "Psychology" %}</span>'),
    ('Scammers use psychological pressure: <em>"Pay in 15 minutes or it sells to someone else,"</em> or <em>"Clearance price valid for today only."</em> Legitimate, honest vendors respect your right to verify their credentials and do not rush financial decisions.',
     '{% trans "Scammers use psychological pressure: \"Pay in 15 minutes or it sells to someone else,\" or \"Clearance price valid for today only.\" Legitimate, honest vendors respect your right to verify their credentials and do not rush financial decisions." %}'),
    ('<span class="safety-rule-badge bg-primary text-white">Verification</span>',
     '<span class="safety-rule-badge bg-primary text-white">{% trans "Verification" %}</span>'),
    ('For high-value items (smartphones, electronics, vehicles, rental apartments), request a live video call showing the merchandise with today\'s date written on paper, or opt for payment on delivery via a reputable escrow or verified logistics agent.',
     '{% trans "For high-value items (smartphones, electronics, vehicles, rental apartments), request a live video call showing the merchandise with today\'s date written on paper, or opt for payment on delivery via a reputable escrow or verified logistics agent." %}'),
    ('Golden Rule #5: Never Share OTPs, BVN, or Card PINs',
     '{% trans "Golden Rule #5: Never Share OTPs, BVN, or Card PINs" %}'),
    ('No official from {{ site_config.site_name|default:"VerifyNG" }}, your commercial bank, or any government agency will ever call, text, or WhatsApp you requesting your 4-digit card PIN, banking password, or 6-digit One-Time Password (OTP). Anyone asking for these is an active fraudster attempting to compromise your funds.',
     '{% trans "No official from VerifyNG, your commercial bank, or any government agency will ever call, text, or WhatsApp you requesting your 4-digit card PIN, banking password, or 6-digit One-Time Password (OTP). Anyone asking for these is an active fraudster attempting to compromise your funds." %}'),

    # Section 4
    ('Protecting Your Business from Commercial Fraud',
     '{% trans "Protecting Your Business from Commercial Fraud" %}'),
    ('Businesses lose millions annually to fake payment receipts, dishonest suppliers, rogue dispatch riders, and internal theft. Here is how {{ site_config.site_name|default:"VerifyNG" }} safeguards your operations:',
     '{% trans "Businesses lose millions annually to fake payment receipts, dishonest suppliers, rogue dispatch riders, and internal theft. Here is how VerifyNG safeguards your operations:" %}'),
    ('Check their registered CAC company documents and confirm who the real business owners are before making any bulk purchase deposit.',
     '{% trans "Check their registered CAC company documents and confirm who the real business owners are before making any bulk purchase deposit." %}'),
    ('Stop driver theft, missing parcels, and dishonest staff by verifying national IDs and past workplace misconduct records before you hire.',
     '{% trans "Stop driver theft, missing parcels, and dishonest staff by verifying national IDs and past workplace misconduct records before you hire." %}'),
    ('Stand out from anonymous online vendors. Earn an official verified certificate and badge that demonstrates to buyers that your business is verified, legitimate, and safe.',
     '{% trans "Stand out from anonymous online vendors. Earn an official verified certificate and badge that demonstrates to buyers that your business is verified, legitimate, and safe." %}'),
    ('Explore Solutions for Business &rarr;',
     '{% trans "Explore Solutions for Business →" %}'),
    ('Unlike social media where bitter competitors can post fake rumors anonymously, {{ site_config.site_name|default:"VerifyNG" }} requires real bank payment receipts and chat proof before any report goes live:',
     '{% trans "Unlike social media where bitter competitors can post fake rumors anonymously, VerifyNG requires real bank payment receipts and chat proof before any report goes live:" %}'),
    ('<strong>Strict Review by Real People:</strong> No report is published automatically. Our team examines every bank receipt and chat screenshot by hand.',
     '<strong>{% trans "Strict Review by Real People" %}:</strong> {% trans "No report is published automatically. Our team examines every bank receipt and chat screenshot by hand." %}'),
    ('<strong>Mandatory Proof:</strong> Accusers must provide genuine transfer receipts, order confirmations, and unedited conversation logs.',
     '<strong>{% trans "Mandatory Proof" %}:</strong> {% trans "Accusers must provide genuine transfer receipts, order confirmations, and unedited conversation logs." %}'),
    ('<strong>7-Day Dispute Window:</strong> Businesses are given notification and full rights to present delivery evidence, dispute claims, or settle customer misunderstandings.',
     '<strong>{% trans "7-Day Dispute Window" %}:</strong> {% trans "Businesses are given notification and full rights to present delivery evidence, dispute claims, or settle customer misunderstandings." %}'),
    ('<strong>Zero Extortion Policy:</strong> Bad-faith accusers submitting forged evidence are permanently banned and reported to cybercrime authorities.',
     '<strong>{% trans "Zero Extortion Policy" %}:</strong> {% trans "Bad-faith accusers submitting forged evidence are permanently banned and reported to cybercrime authorities." %}'),
    ('Fairness Guarantee:',
     '{% trans "Fairness Guarantee:" %}'),
    ('We uphold commercial integrity. Legitimate businesses are protected from slander, while genuine fraudsters are held accountable.',
     '{% trans "We uphold commercial integrity. Legitimate businesses are protected from slander, while genuine fraudsters are held accountable." %}'),

    # Section 5
    ('Our multi-tier verification engine lets you instantly look up individuals, vendors, contractors, and registered companies across Nigeria.',
     '{% trans "Our multi-tier verification engine lets you instantly look up individuals, vendors, contractors, and registered companies across Nigeria." %}'),
    ('Enter any 10-digit NUBAN account number. Check for known scam tags, past dispute alerts, and account legitimacy.',
     '{% trans "Enter any 10-digit NUBAN account number. Check for known scam tags, past dispute alerts, and account legitimacy." %}'),
    ('Screen mobile numbers used for WhatsApp sales, customer inquiries, or freelance job negotiations.',
     '{% trans "Screen mobile numbers used for WhatsApp sales, customer inquiries, or freelance job negotiations." %}'),
    ('Verify RC, BN, or LLP registration status directly against official corporate filings in Nigeria.',
     '{% trans "Verify RC, BN, or LLP registration status directly against official corporate filings in Nigeria." %}'),
    ('Validate any `VNG-XXXXXX` digital credential to confirm authenticity and active platform validity.',
     '{% trans "Validate any VNG-XXXXXX digital credential to confirm authenticity and active platform validity." %}'),
    ('Launch Instant Verification Engine &rarr;',
     '{% trans "Launch Instant Verification Engine →" %}'),
    ('10 Digits', '{% trans "10 Digits" %}'),
    ('All Networks', '{% trans "All Networks" %}'),
    ('RC / BN / LLP', '{% trans "RC / BN / LLP" %}'),
    ('VNG-ID', '{% trans "VNG-ID" %}'),

    # Section 6
    ('When you report a scam on {{ site_config.site_name|default:"VerifyNG" }}, you stop that fraudster from stealing from other innocent Nigerians. Here is how every report is handled fairly:',
     '{% trans "When you report a scam on VerifyNG, you stop that fraudster from stealing from other innocent Nigerians. Here is how every report is handled fairly:" %}'),
    ('Provide the seller\'s bank details, phone number, chat screenshots, and bank debit receipts.',
     '{% trans "Provide the seller\'s bank details, phone number, chat screenshots, and bank debit receipts." %}'),
    ('Our team checks your payment receipt and confirms the details against real bank registries.',
     '{% trans "Our team checks your payment receipt and confirms the details against real bank registries." %}'),
    ('The reported person or business is contacted directly to tell their side of the story and fix any genuine misunderstanding before any alert is shown.',
     '{% trans "The reported person or business is contacted directly to tell their side of the story and fix any genuine misunderstanding before any alert is shown." %}'),
    ('Unresolved verified cases are published on search lookups to warn and protect other Nigerians.',
     '{% trans "Unresolved verified cases are published on search lookups to warn and protect other Nigerians." %}'),
    ('Skip paying ₦25,000&ndash;₦50,000+ to hire a lawyer. Automatically generate an official Section 84-certified petition package in 60 seconds to take directly to the Police station (DPO) and Bank Fraud Desk to freeze the scammer\'s account immediately.',
     '{% trans "Skip paying ₦25,000–₦50,000+ to hire a lawyer. Automatically generate an official Section 84-certified petition package in 60 seconds to take directly to the Police station (DPO) and Bank Fraud Desk to freeze the scammer\'s account immediately." %}'),
    ('Report a Scammer with Proof &rarr;',
     '{% trans "Report a Scammer with Proof →" %}'),
    ('Safe, Confidential &amp; Protected',
     '{% trans "Safe, Confidential & Protected" %}'),
    ('We understand the anxiety of reporting scammers. {{ site_config.site_name|default:"VerifyNG" }} is fully compliant with the <strong>Nigeria Data Protection Act (NDPA) 2023</strong>:',
     '{% trans "We understand the anxiety of reporting scammers. VerifyNG is fully compliant with the Nigeria Data Protection Act (NDPA) 2023:" %}'),
    ('<strong style="color: #055160;">Your Identity is Shielded:</strong> Your personal contact details and residential address are strictly protected and never published to the public risk index. Only verified incident facts and the suspect’s transaction identifiers are displayed to warn others.',
     '<strong style="color: #055160;">{% trans "Your Identity is Shielded" %}:</strong> {% trans "Your personal contact details and residential address are strictly protected and never published to the public risk index. Only verified incident facts and the suspect’s transaction identifiers are displayed to warn others." %}'),
    ('Read our exhaustive <a href="{% url \'terms\' %}" class="fw-bold text-primary">Terms of Service</a> and <a href="{% url \'privacy\' %}" class="fw-bold text-primary">Data Protection Policy</a> for legal governance details.',
     '{% trans "Read our exhaustive Terms of Service and Data Protection Policy for legal governance details." %}'),

    # Section 7
    ('Time is critical. Follow these four urgent steps within the first 1 to 24 hours to maximize your chances of freezing funds and recovering your money.',
     '{% trans "Time is critical. Follow these four urgent steps within the first 1 to 24 hours to maximize your chances of freezing funds and recovering your money." %}'),
    ('Step 1 &bull; Immediate', '{% trans "Step 1 • Immediate" %}'),
    ('Call your bank\'s emergency customer care line immediately. State that you made a fraudulent transfer, provide the session ID and the recipient\'s bank details, and request an urgent inter-bank recall (NIP recall).',
     '{% trans "Call your bank\'s emergency customer care line immediately. State that you made a fraudulent transfer, provide the session ID and the recipient\'s bank details, and request an urgent inter-bank recall (NIP recall)." %}'),
    ('Step 2 &bull; Within 1 Hour', '{% trans "Step 2 • Within 1 Hour" %}'),
    ('Reach out to the fraud department of the bank that received your money. Notify them that the beneficiary account has been used to perpetrate fraud so they can place a Post-No-Debit (PND) restriction.',
     '{% trans "Reach out to the fraud department of the bank that received your money. Notify them that the beneficiary account has been used to perpetrate fraud so they can place a Post-No-Debit (PND) restriction." %}'),
    ('Step 3 &bull; Official Report', '{% trans "Step 3 • Official Report" %}'),
    ('Visit the nearest Police station (Cybercrime division) or EFCC office to lodge a formal petition with your bank statements, chats, and {{ site_config.site_name|default:"VerifyNG" }} case reference to secure a court order for refund.',
     '{% trans "Visit the nearest Police station (Cybercrime division) or EFCC office to lodge a formal petition with your bank statements, chats, and VerifyNG case reference to secure a court order for refund." %}'),
    ('Step 4 &bull; File on {{ site_config.site_name|default:"VerifyNG" }}', '{% trans "Step 4 • File on VerifyNG" %}'),
    ('File an incident report on <a href="{% url \'reports:create\' %}" class="fw-bold text-danger">{{ site_config.site_name|default:"VerifyNG" }}</a>. This alerts our national moderation desk, flags the account across our platform, and shields others immediately.',
     '{% trans "File an incident report on VerifyNG. This alerts our national moderation desk, flags the account across our platform, and shields others immediately." %}'),

    # Section 8
    ('Together, We Can Eliminate Digital Fraud in Nigeria',
     '{% trans "Together, We Can Eliminate Digital Fraud in Nigeria" %}'),
    ('Every search protects your hard-earned money. Every report keeps your family, friends, and fellow citizens safe.',
     '{% trans "Every search protects your hard-earned money. Every report keeps your family, friends, and fellow citizens safe." %}'),
    ('Check an Account or Phone Now &rarr;',
     '{% trans "Check an Account or Phone Now →" %}'),
    ('Need Help? Contact Support',
     '{% trans "Need Help? Contact Support" %}'),
]

count = 0
for orig, repl in replacements:
    if orig in content:
        content = content.replace(orig, repl)
        count += 1
    else:
        print(f"NOT FOUND: {orig[:40]}")

p.write_text(content, encoding='utf-8')
print(f"Updated {count} replacements in safety_security.html!")
