"""Generate schema field dictionary from the actual Django model state."""
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
from django.apps import apps
parts=['# Data dictionary\n\nGenerated from Django models by scripts/export_dictionary.py.\n']
for model in apps.get_app_config('parking').get_models():
    parts.append(f'\n## {model.__name__} / `{model._meta.db_table}`\n\n| Column | Type | Length / precision | Nullable | Key or related model | Collation |\n|---|---|---|---|---|---|')
    for field in model._meta.fields:
        relation = field.remote_field.model.__name__ if field.is_relation else 'PK' if field.primary_key else 'UNIQUE' if field.unique else ''
        size = str(field.max_length or '')
        if hasattr(field, 'decimal_places'):
            size = f'{field.max_digits},{field.decimal_places}'
        parts.append(f'| {field.column} | {field.get_internal_type()} | {size} | {field.null} | {relation} | {getattr(field, "db_collation", None) or "Database default"} |')
Path('docs/DATA_DICTIONARY.md').write_text('\n'.join(parts)+'\n')
