from pathlib import Path

# ── 1. Fix base.html ──────────────────────────────────────────────────────────
base_p = Path('templates/public/base.html')
base_c = base_p.read_text(encoding='utf-8')

base_fixes = [
    ('<a class="nav-link vng-nav-link {% if request.resolver_match.url_name == \'home\' %}active{% endif %}" href="{% url \'home\' %}">Home</a>',
     '<a class="nav-link vng-nav-link {% if request.resolver_match.url_name == \'home\' %}active{% endif %}" href="{% url \'home\' %}">{% trans "Home" %}</a>'),
    ('Dashboard\n                                </a>\n                            {% elif user.role in \'employer,agency,business\' %}',
     '{% trans "Dashboard" %}\n                                </a>\n                            {% elif user.role in \'employer,agency,business\' %}'),
    ('Dashboard\n                                </a>\n                            {% else %}',
     '{% trans "Dashboard" %}\n                                </a>\n                            {% else %}'),
    ('Dashboard\n                            </a>\n                        {% elif user.role in \'employer,agency,business\' %}',
     '{% trans "Dashboard" %}\n                            </a>\n                        {% elif user.role in \'employer,agency,business\' %}'),
    ('Dashboard\n                            </a>\n                        {% else %}',
     '{% trans "Dashboard" %}\n                            </a>\n                        {% else %}'),
    ('Dashboard\n                            </a>\n                        {% endif %}\n                    {% else %}',
     '{% trans "Dashboard" %}\n                            </a>\n                        {% endif %}\n                    {% else %}'),
    ('<a href="{% url \'users:login\' %}" class="btn btn-outline-secondary btn-sm py-1 px-2.5 rounded-pill" style="font-size:0.78rem; font-weight:600;">Log In</a>',
     '<a href="{% url \'users:login\' %}" class="btn btn-outline-secondary btn-sm py-1 px-2.5 rounded-pill" style="font-size:0.78rem; font-weight:600;">{% trans "Log In" %}</a>'),
    ('<a href="{% url \'users:register_landing\' %}" class="btn btn-outline-primary btn-sm py-1 px-2.5 rounded-pill" style="font-size:0.78rem; font-weight:600;">Sign Up</a>',
     '<a href="{% url \'users:register_landing\' %}" class="btn btn-outline-primary btn-sm py-1 px-2.5 rounded-pill" style="font-size:0.78rem; font-weight:600;">{% trans "Sign Up" %}</a>'),
    ('Dispute ({{ pending_allegations_count }})',
     '{% trans "Dispute" %} ({{ pending_allegations_count }})'),
]

for orig, repl in base_fixes:
    if orig in base_c:
        base_c = base_c.replace(orig, repl)
    else:
        print(f"base.html not found: {orig[:35]}")

base_p.write_text(base_c, encoding='utf-8')
print("base.html cleanups applied!")

# ── 2. Fix business.html ──────────────────────────────────────────────────────
biz_p = Path('templates/public/business.html')
biz_c = biz_p.read_text(encoding='utf-8')

biz_fixes = [
    ('<th style="width: 30%; color: #64748B;">Operation</th>',
     '<th style="width: 30%; color: #64748B;">{% trans "Operation" %}</th>'),
    ('<th style="width: 35%; color: #DC2626;">Without {{ site_config.site_name|default:"VerifyNG" }}</th>',
     '<th style="width: 35%; color: #DC2626;">{% trans "Without" %} {{ site_config.site_name|default:"VerifyNG" }}</th>'),
    ('<th style="width: 35%; color: #0BB859;">With {{ site_config.site_name|default:"VerifyNG" }}</th>',
     '<th style="width: 35%; color: #0BB859;">{% trans "With" %} {{ site_config.site_name|default:"VerifyNG" }}</th>'),
    ('<td class="fw-semibold text-dark">Customer Payment</td>',
     '<td class="fw-semibold text-dark">{% trans "Customer Payment" %}</td>'),
    ('<td class="fw-semibold text-dark">Supplier Onboarding</td>',
     '<td class="fw-semibold text-dark">{% trans "Supplier Onboarding" %}</td>'),
    ('<td class="fw-semibold text-dark">Dispatch &amp; Delivery</td>',
     '<td class="fw-semibold text-dark">{% trans "Dispatch & Delivery" %}</td>'),
    ('<td class="fw-semibold text-dark">Buyer Conversion</td>',
     '<td class="fw-semibold text-dark">{% trans "Buyer Conversion" %}</td>'),
    ('<td class="fw-semibold text-dark">Cross-Border Trade</td>',
     '<td class="fw-semibold text-dark">{% trans "Cross-Border Trade" %}</td>'),
    ('From fake bank transfer alerts and ghost suppliers to absconding dispatch riders and vendor impersonation, commercial fraud costs Nigerian businesses billions of Naira annually. {{ site_config.site_name|default:"VerifyNG" }} provides enterprises with real-time pre-transaction verification intelligence to trade with complete peace of mind.',
     '{% trans "From fake bank transfer alerts and ghost suppliers to absconding dispatch riders and vendor impersonation, commercial fraud costs Nigerian businesses billions of Naira annually. VerifyNG provides enterprises with real-time pre-transaction verification intelligence to trade with complete peace of mind." %}'),
    ('As Nigerian enterprises scale across national borders, {{ site_config.site_name|default:"VerifyNG" }} is architecting the digital verification standard to connect verified African merchants, secure transit haulage, and enforce commercial contracts across the continent.',
     '{% trans "As Nigerian enterprises scale across national borders, VerifyNG is architecting the digital verification standard to connect verified African merchants, secure transit haulage, and enforce commercial contracts across the continent." %}'),
    ('{{ site_config.site_name|default:"VerifyNG" }} Pan-African Trade Vision',
     '{{ site_config.site_name|default:"VerifyNG" }} {% trans "Pan-African Trade Vision" %}'),
    ('Learn how {{ site_config.site_name|default:"VerifyNG" }} works for your company, staff, and partners.',
     '{% trans "Learn how VerifyNG works for your company, staff, and partners." %}'),
    ('{{ site_config.site_name|default:"VerifyNG" }} strictly forbids fake reports and blackmail. No complaint is ever published without audited evidence (bank transfer receipts, invoice records, and chat screenshots). Every business is contacted directly, given full right to reply, and reviewed by a real person to ensure 100% fairness.',
     '{% trans "VerifyNG strictly forbids fake reports and blackmail. No complaint is ever published without audited evidence (bank transfer receipts, invoice records, and chat screenshots). Every business is contacted directly, given full right to reply, and reviewed by a real person to ensure 100% fairness." %}'),
]

for orig, repl in biz_fixes:
    if orig in biz_c:
        biz_c = biz_c.replace(orig, repl)
    else:
        print(f"business.html not found: {orig[:35]}")

biz_p.write_text(biz_c, encoding='utf-8')
print("business.html cleanups applied!")

# ── 3. Fix safety_security.html ───────────────────────────────────────────────
saf_p = Path('templates/public/safety_security.html')
saf_c = saf_p.read_text(encoding='utf-8')

saf_fixes = [
    ('<span class="badge ms-auto" style="background: #EAF6FC; color: #011B33; font-size: 10px; font-weight: 700;">ACTIVE</span>',
     '<span class="badge ms-auto" style="background: #EAF6FC; color: #011B33; font-size: 10px; font-weight: 700;">{% trans "ACTIVE" %}</span>'),
    ('<span class="badge ms-auto" style="background: #E6F8EF; color: #077A3C; font-size: 10px; font-weight: 700;">VERIFIED</span>',
     '<span class="badge ms-auto" style="background: #E6F8EF; color: #077A3C; font-size: 10px; font-weight: 700;">{% trans "VERIFIED" %}</span>'),
    ('<a href="{% url \'reports:create\' %}" class="btn btn-cta-report">\n                Report a Scammer or Fake Seller\n            </a>',
     '<a href="{% url \'reports:create\' %}" class="btn btn-cta-report">\n                {% trans "Report a Scammer or Fake Seller" %}\n            </a>'),
    ('<a href="{% url \'help\' %}" class="btn btn-cta-help">\n                Need Help? Contact Support\n            </a>',
     '<a href="{% url \'help\' %}" class="btn btn-cta-help">\n                {% trans "Need Help? Contact Support" %}\n            </a>'),
    ('<a href="{% url \'check\' %}" class="btn btn-cta-verify">\n                Check an Account or Phone Now &rarr;\n            </a>',
     '<a href="{% url \'check\' %}" class="btn btn-cta-verify">\n                {% trans "Check an Account or Phone Now →" %}\n            </a>'),
]

for orig, repl in saf_fixes:
    if orig in saf_c:
        saf_c = saf_c.replace(orig, repl)
    else:
        print(f"safety_security.html not found: {orig[:35]}")

saf_p.write_text(saf_c, encoding='utf-8')
print("safety_security.html cleanups applied!")

# ── 4. Fix home.html ──────────────────────────────────────────────────────────
home_p = Path('templates/public/home.html')
home_c = home_p.read_text(encoding='utf-8')

home_fixes = [
    ('<button type="button"\n                                class="btn btn-sm px-0 py-1 fw-bold border-0 bg-transparent text-decoration-none"\n                                :class="activeTab === \'verify\' ? \'text-primary border-bottom border-primary border-2\' : \'text-muted\'"\n                                @click="activeTab = \'verify\'">\n                            <span class="d-inline-flex align-items-center gap-1.5">\n                                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="11" cy="11" r="8"/><path d="M21 21L16.65 16.65"/></svg>\n                                Verify Before You Transact\n                            </span>\n                        </button>',
     '<button type="button"\n                                class="btn btn-sm px-0 py-1 fw-bold border-0 bg-transparent text-decoration-none"\n                                :class="activeTab === \'verify\' ? \'text-primary border-bottom border-primary border-2\' : \'text-muted\'"\n                                @click="activeTab = \'verify\'">\n                            <span class="d-inline-flex align-items-center gap-1.5">\n                                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="11" cy="11" r="8"/><path d="M21 21L16.65 16.65"/></svg>\n                                {% trans "Verify Before You Transact" %}\n                            </span>\n                        </button>'),
    ('<button type="button"\n                                class="btn btn-sm px-0 py-1 fw-bold border-0 bg-transparent text-decoration-none"\n                                :class="activeTab === \'report\' ? \'text-primary border-bottom border-primary border-2\' : \'text-muted\'"\n                                @click="activeTab = \'report\'">\n                            <span class="d-inline-flex align-items-center gap-1.5">\n                                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>\n                                Report an Incident\n                            </span>\n                        </button>',
     '<button type="button"\n                                class="btn btn-sm px-0 py-1 fw-bold border-0 bg-transparent text-decoration-none"\n                                :class="activeTab === \'report\' ? \'text-primary border-bottom border-primary border-2\' : \'text-muted\'"\n                                @click="activeTab = \'report\'">\n                            <span class="d-inline-flex align-items-center gap-1.5">\n                                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>\n                                {% trans "Report an Incident" %}\n                            </span>\n                        </button>'),
    ('<th scope="col" class="fw-bold py-3 text-muted ps-0" style="font-size: 1.025rem; width: 32%;">Protection Factor</th>',
     '<th scope="col" class="fw-bold py-3 text-muted ps-0" style="font-size: 1.025rem; width: 32%;">{% trans "Protection Factor" %}</th>'),
    ('<th scope="col" class="fw-bold py-3 text-danger px-2" style="font-size: 1.025rem; width: 32%;">Without {{ site_config.site_name|default:"VerifyNG" }}</th>',
     '<th scope="col" class="fw-bold py-3 text-danger px-2" style="font-size: 1.025rem; width: 32%;">{% trans "Without" %} {{ site_config.site_name|default:"VerifyNG" }}</th>'),
    ('<th scope="col" class="fw-bold py-3 text-success pe-0" style="font-size: 1.025rem; width: 36%;">With {{ site_config.site_name|default:"VerifyNG" }}</th>',
     '<th scope="col" class="fw-bold py-3 text-success pe-0" style="font-size: 1.025rem; width: 36%;">{% trans "With" %} {{ site_config.site_name|default:"VerifyNG" }}</th>'),
    ('<td class="fw-bold text-dark py-3 ps-0" style="font-size: 1.025rem;">Before Paying Any Account</td>',
     '<td class="fw-bold text-dark py-3 ps-0" style="font-size: 1.025rem;">{% trans "Before Paying Any Account" %}</td>'),
    ('<td class="fw-bold text-dark py-3 ps-0" style="font-size: 1.025rem;">Hiring Staff &amp; Delivery Help</td>',
     '<td class="fw-bold text-dark py-3 ps-0" style="font-size: 1.025rem;">{% trans "Hiring Staff & Delivery Help" %}</td>'),
    ('<td class="fw-bold text-dark py-3 ps-0" style="font-size: 1.025rem;">If You Get Scammed</td>',
     '<td class="fw-bold text-dark py-3 ps-0" style="font-size: 1.025rem;">{% trans "If You Get Scammed" %}</td>'),
    ('<td class="text-danger py-3 px-2">Blind trust, hope, or relying on easily faked screenshot balance alerts.</td>',
     '<td class="text-danger py-3 px-2">{% trans "Blind trust, hope, or relying on easily faked screenshot balance alerts." %}</td>'),
    ('<td class="text-success py-3 pe-0 fw-semibold">10-second instant search check against verified complaints and matched account names.</td>',
     '<td class="text-success py-3 pe-0 fw-semibold">{% trans "10-second instant search check against verified complaints and matched account names." %}</td>'),
    ('<td class="text-danger py-3 px-2">No background records; discover theft or absconding after goods vanish.</td>',
     '<td class="text-danger py-3 px-2">{% trans "No background records; discover theft or absconding after goods vanish." %}</td>'),
    ('<td class="text-success py-3 pe-0 fw-semibold">Verified identity, employer clearance history, and authenticated guarantor records.</td>',
     '<td class="text-success py-3 pe-0 fw-semibold">{% trans "Verified identity, employer clearance history, and authenticated guarantor records." %}</td>'),
    ('<td class="text-danger py-3 px-2">Spend ₦35,000&ndash;₦50,000 on lawyer fees and wait days while money is cashed out.</td>',
     '<td class="text-danger py-3 px-2">{% trans "Spend ₦35,000–₦50,000 on lawyer fees and wait days while money is cashed out." %}</td>'),
    ('<td class="text-success py-3 pe-0 fw-semibold">Generate an official Section 84-certified Police Petition &amp; Bank Freezing Letter in 60 seconds.</td>',
     '<td class="text-success py-3 pe-0 fw-semibold">{% trans "Generate an official Section 84-certified Police Petition & Bank Freezing Letter in 60 seconds." %}</td>'),
]

for orig, repl in home_fixes:
    if orig in home_c:
        home_c = home_c.replace(orig, repl)
    else:
        print(f"home.html not found: {orig[:35]}")

home_p.write_text(home_c, encoding='utf-8')
print("home.html cleanups applied!")
