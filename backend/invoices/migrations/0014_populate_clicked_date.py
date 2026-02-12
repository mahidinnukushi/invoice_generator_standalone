# Generated migration to populate clicked_date from clicked_at

from django.db import migrations


def populate_clicked_date(apps, schema_editor):
    """Populate clicked_date from clicked_at for existing records"""
    FooterClick = apps.get_model('invoices', 'FooterClick')
    for click in FooterClick.objects.filter(clicked_date__isnull=True):
        if click.clicked_at:
            click.clicked_date = click.clicked_at.date()
            click.save()


def reverse_populate(apps, schema_editor):
    """Reverse migration - no action needed"""
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('invoices', '0013_add_clicked_date_field'),
    ]

    operations = [
        migrations.RunPython(populate_clicked_date, reverse_populate),
    ]
