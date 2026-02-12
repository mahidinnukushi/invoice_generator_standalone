# Generated migration to make clicked_date required

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('invoices', '0014_populate_clicked_date'),
    ]

    operations = [
        migrations.AlterField(
            model_name='footerclick',
            name='clicked_date',
            field=models.DateField(help_text='Date of the click (YYYY-MM-DD)'),
        ),
    ]
