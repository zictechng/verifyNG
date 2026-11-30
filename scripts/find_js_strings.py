with open('templates/users/verify_account.html', 'r', encoding='utf-8') as fp:
    lines = fp.readlines()

for i, l in enumerate(lines):
    if '.textContent =' in l or '.innerHTML =' in l:
        print(f"Line {i+1}: {l.strip()[:100]}")
