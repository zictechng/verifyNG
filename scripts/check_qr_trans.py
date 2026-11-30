import gettext

with open('locale/fr/LC_MESSAGES/django.mo', 'rb') as fp:
    trans = gettext.GNUTranslations(fp)

qr_phrases = [
    "Generating QR code...",
    "Waiting for mobile submission...",
    "Could not generate QR code. Please try again.",
    "Error loading QR. Check connection.",
    "Submission received from phone! Updating...",
    "✓ Copied!",
    "Could not load QR code.",
    "Error loading QR code.",
]

for p in qr_phrases:
    t = trans.gettext(p)
    print(f"'{p}' -> '{t}' ({'TRANSLATED' if t != p else 'MISSING'})")
