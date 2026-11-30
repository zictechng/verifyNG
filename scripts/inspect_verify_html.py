with open('templates/users/verify_account.html', 'r', encoding='utf-8') as f:
    lines = f.readlines()

print('Total lines:', len(lines))
# Check if there is huge embedded JS or SVG or base64 or CSS
counts = {'html': 0, 'script': 0, 'style': 0, 'comment': 0}
current = 'html'
for l in lines:
    if '<script' in l: current = 'script'
    elif '<style' in l: current = 'style'
    counts[current] += 1
    if '</script>' in l or '</style>' in l: current = 'html'

print('Counts breakdown:', counts)
