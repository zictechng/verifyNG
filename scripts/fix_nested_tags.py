import re

fixes = [
    ('templates/reports/my_disputes.html',
     r"{%\s*elif\s+num\s*>\s*{%\s*trans\s+[\"']page_obj\.number\|add:'-3'\s+and\s+num[\"']\s*%}\s*<\s*page_obj\.number\|add:'3'\s*%}",
     r"{% elif num > page_obj.number|add:'-3' and num < page_obj.number|add:'3' %}"),

    ('templates/employer/certificate_verify.html',
     r"{%\s*if\s+result\.user_balance\s+and\s+result\.user_balance\s*>\s*{%\s*trans\s+[\"']0\s+and\s+result\.user_balance[\"']\s*%}\s*<\s*result\.payg_price\s*%}",
     r"{% if result.user_balance and result.user_balance > 0 and result.user_balance < result.payg_price %}"),

    ('templates/employer/person_check.html',
     r"{%\s*if\s+result\.user_balance\s+and\s+result\.user_balance\s*>\s*{%\s*trans\s+[\"']0\s+and\s+result\.user_balance[\"']\s*%}\s*<\s*result\.payg_price\s*%}",
     r"{% if result.user_balance and result.user_balance > 0 and result.user_balance < result.payg_price %}"),

    ('templates/employer/staff_check_create.html',
     r"{%\s*if\s+user_balance\s+and\s+user_balance\s*>\s*{%\s*trans\s+[\"']0\s+and\s+user_balance[\"']\s*%}\s*<\s*selected_price\s*%}",
     r"{% if user_balance and user_balance > 0 and user_balance < selected_price %}"),
]

for filepath, pat, rep in fixes:
    with open(filepath, 'r', encoding='utf-8') as fp:
        c = fp.read()
    new_c = re.sub(pat, rep, c)
    if new_c != c:
        with open(filepath, 'w', encoding='utf-8') as fp:
            fp.write(new_c)
        print(f"Fixed {filepath}")
    else:
        print(f"Pattern not matched in {filepath}!")
