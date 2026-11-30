import json, gettext

with open('locale/fr/LC_MESSAGES/django.mo', 'rb') as fp:
    trans = gettext.GNUTranslations(fp)

with open('scripts/extracted_strings.json', 'r', encoding='utf-8') as fp:
    all_extracted = json.load(fp)

already_translated = 0
needed_translation = set()

for f, s_list in all_extracted.items():
    for s in s_list:
        t = trans.gettext(s)
        if t != s:
            already_translated += 1
        else:
            needed_translation.add(s)

print(f"Already translated in catalog: {already_translated}")
print(f"Needed translations: {len(needed_translation)}")
with open('scripts/needed_translations.json', 'w', encoding='utf-8') as fp:
    json.dump(sorted(list(needed_translation)), fp, indent=2, ensure_ascii=False)
