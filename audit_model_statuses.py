import os, django, re
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.apps import apps

print("=== AUDITING MODEL STATUS CHOICES ===")
status_choices = {}
for model in apps.get_models():
    for field in model._meta.fields:
        if field.name in ['status', 'verification_status', 'id_verification_status', 'state', 'check_level', 'event_type'] or 'status' in field.name:
            if field.choices:
                status_choices[f"{model._meta.label}.{field.name}"] = [str(c[1]) for c in field.choices]

for k, choices in sorted(status_choices.items()):
    print(f"\n{k}:")
    for c in choices:
        print(f"  - {c}")

with open('model_status_choices.txt', 'w', encoding='utf-8') as out:
    for k, choices in sorted(status_choices.items()):
        out.write(f"{k}:\n")
        for c in choices:
            out.write(f"  - {c}\n")

print("\nSaved to model_status_choices.txt")
