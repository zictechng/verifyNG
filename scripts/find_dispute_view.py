with open('reports/views.py', 'r', encoding='utf-8') as fp:
    lines = fp.readlines()

for i, l in enumerate(lines):
    if 'class Dispute' in l or 'dispute_form.html' in l:
        for j in range(max(0, i-2), min(len(lines), i+15)):
            print(f"{j+1}: {lines[j].rstrip()}")
        print('='*50)
