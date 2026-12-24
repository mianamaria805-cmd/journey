import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'electronic_journal.settings')
django.setup()

from django.apps import apps
from django.db import models


def get_field_type(field):
    if isinstance(field, models.ForeignKey):
        return 'FK'
    if isinstance(field, models.ManyToManyField):
        return 'M2M'
    if isinstance(field, models.OneToOneField):
        return '1:1'
    return field.get_internal_type()


def generate_mermaid():
    lines = ['erDiagram']

    for model in apps.get_models():
        # берём только наши приложения
        if model._meta.app_label not in ('accounts', 'journal'):
            continue

        table = f"{model._meta.app_label}_{model._meta.model_name}"
        lines.append(f'    {table} {{')
        lines.append(f'        int id PK')

        for field in model._meta.get_fields():
            if not field.concrete:
                continue
            if field.name == 'id':
                continue

            if isinstance(field, models.ForeignKey):
                lines.append(f'        int {field.name}_id FK')
            elif isinstance(field, models.ManyToManyField):
                continue
            elif isinstance(field, models.CharField):
                lines.append(f'        string {field.name}')
            elif isinstance(field, models.TextField):
                lines.append(f'        text {field.name}')
            elif isinstance(field, models.IntegerField):
                lines.append(f'        int {field.name}')
            elif isinstance(field, models.BooleanField):
                lines.append(f'        bool {field.name}')
            elif isinstance(field, models.DateField):
                lines.append(f'        date {field.name}')
            elif isinstance(field, models.DateTimeField):
                lines.append(f'        datetime {field.name}')
            elif isinstance(field, models.TimeField):
                lines.append(f'        time {field.name}')
            elif isinstance(field, models.FileField):
                lines.append(f'        string {field.name}')
            else:
                lines.append(f'        string {field.name}')

        lines.append('    }')

    # Связи
    for model in apps.get_models():
        if model._meta.app_label not in ('accounts', 'journal'):
            continue

        source = f"{model._meta.app_label}_{model._meta.model_name}"
        for field in model._meta.get_fields():
            if isinstance(field, (models.ForeignKey, models.OneToOneField)):
                target_model = field.related_model
                if target_model._meta.app_label not in ('accounts', 'journal'):
                    continue
                target = f"{target_model._meta.app_label}_{target_model._meta.model_name}"
                # many-to-one: target ||--o{ source
                lines.append(f'    {target} ||--o{{ {source} : "{field.name}"')
            elif isinstance(field, models.ManyToManyField):
                target_model = field.related_model
                if target_model._meta.app_label not in ('accounts', 'journal'):
                    continue
                target = f"{target_model._meta.app_label}_{target_model._meta.model_name}"
                lines.append(f'    {source} }}o--o{{ {target} : "{field.name}"')

    return '\n'.join(lines)


if __name__ == '__main__':
    mermaid = generate_mermaid()
    with open('er_diagram.mmd', 'w', encoding='utf-8') as f:
        f.write(mermaid)
    print('ER-диаграмма сохранена в er_diagram.mmd')
    print('Скопируй содержимое файла в https://mermaid.live для экспорта в PNG/SVG')