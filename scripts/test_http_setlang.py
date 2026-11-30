import urllib.request
import urllib.parse
import http.cookiejar
import re

cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))

# 1. Fetch homepage
res = opener.open('http://localhost:8000/')
html = res.read().decode('utf-8')

# Extract csrf from vng-set-lang-form
m = re.search(r'id="vng-set-lang-form"[^>]*>.*?name="csrfmiddlewaretoken" value="([^"]+)"', html, re.DOTALL)
if not m:
    # try any csrf token
    m = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', html)

token = m.group(1) if m else None
print('CSRF Token found:', token[:10] if token else None)

# 2. Post to /i18n/setlang/
data = urllib.parse.urlencode({
    'csrfmiddlewaretoken': token,
    'language': 'fr',
    'next': '/'
}).encode('utf-8')

req = urllib.request.Request('http://localhost:8000/i18n/setlang/', data=data)
res2 = opener.open(req)
print('After POST URL:', res2.geturl())
print('Cookies in jar:', [c.name + '=' + c.value for c in cj])
html2 = res2.read().decode('utf-8')
print('French translated on page:', "Vérifiez d'abord" in html2)
if not ("Vérifiez d'abord" in html2):
    print("Page title or snippet:", html2[:500])
