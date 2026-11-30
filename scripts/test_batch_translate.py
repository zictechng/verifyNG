import urllib.request, urllib.parse, json, time

test_strings = [
    "Verify Account",
    "Complete Verification on Mobile",
    "Point it at the QR code and tap the link",
    "Waiting for mobile submission...",
    "Copy Link",
    "Staff Background Checks",
    "Disputes & Allegations on Record",
    "Submit Statement of Defense →",
    "Transaction History",
    "Turn Skeptical Online Buyers Into Confident Paying Customers."
]

def translate_texts(texts):
    results = {}
    for t in texts:
        q = urllib.parse.quote(t)
        url = f"https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=fr&dt=t&q={q}"
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode('utf-8'))
                # Reconstruct full translated text if multi-part
                fr_text = "".join([part[0] for part in data[0] if part[0]])
                results[t] = fr_text
        except Exception as e:
            print(f"Error on '{t}': {e}")
        time.sleep(0.05)
    return results

t0 = time.time()
res = translate_texts(test_strings)
t1 = time.time()
print(f"Translated {len(res)} strings in {t1 - t0:.2f}s:")
for k, v in res.items():
    print(f" '{k}' -> '{v}'")
