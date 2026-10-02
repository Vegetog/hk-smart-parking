"""Generate schema field dictionary from the actual Django model state."""
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
from django.apps import apps
parts=['# 数据字典\n\n由 scripts/export_dictionary.py 从实际 Django models 自动生成。\n']
for model in apps.get_app_config('parking').get_models():
    parts.append(f'\n## {model.__name__} / `{model._meta.db_table}`\n\n| 字段 | 类型 | 长度/精度 | 可空 | 键或关联 | 显式排序规则 |\n|---|---|---|---|---|---|')
    for field in model._meta.fields:
        relation = field.remote_field.model.__name__ if field.is_relation else 'PK' if field.primary_key else 'UNIQUE' if field.unique else ''
        size = str(field.max_length or '')
        if hasattr(field, 'decimal_places'):
            size = f'{field.max_digits},{field.decimal_places}'
        parts.append(f'| {field.column} | {field.get_internal_type()} | {size} | {field.null} | {relation} | {getattr(field, "db_collation", None) or "数据库默认"} |')
Path('docs/DATA_DICTIONARY.md').write_text('\n'.join(parts)+'\n')
