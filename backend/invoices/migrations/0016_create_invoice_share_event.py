# Generated migration for InvoiceShareEvent model

from django.db import migrations, models
import django.db.models.deletion
import uuid


class Migration(migrations.Migration):

    dependencies = [
        ('invoices', '0015_make_clicked_date_required'),
    ]

    operations = [
        migrations.CreateModel(
            name='InvoiceShareEvent',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('share_type', models.CharField(choices=[('email', 'Email'), ('url_copy', 'URL Copy'), ('whatsapp', 'WhatsApp')], help_text='Type of share event', max_length=20)),
                ('shared_at', models.DateTimeField(auto_now_add=True, help_text='Timestamp when share event occurred')),
                ('shared_date', models.DateField(help_text='Date of the share event (YYYY-MM-DD)')),
                ('year', models.IntegerField(help_text='Year of the share event')),
                ('month', models.IntegerField(help_text='Month of the share event (1-12)')),
                ('ip_address', models.GenericIPAddressField(blank=True, help_text='IP address of the user', null=True)),
                ('country', models.CharField(blank=True, help_text='Country code or name', max_length=100, null=True)),
                ('region', models.CharField(blank=True, help_text='Region/State', max_length=100, null=True)),
                ('city', models.CharField(blank=True, help_text='City', max_length=100, null=True)),
                ('recipient_email', models.EmailField(blank=True, help_text='Recipient email (for email shares)', max_length=254, null=True)),
                ('invoice', models.ForeignKey(help_text='Invoice that was shared', on_delete=django.db.models.deletion.CASCADE, related_name='share_events', to='invoices.invoice')),
            ],
            options={
                'verbose_name': 'Invoice Share Event',
                'verbose_name_plural': 'Invoice Share Events',
                'ordering': ['-shared_at'],
            },
        ),
        migrations.AddIndex(
            model_name='invoiceshareevent',
            index=models.Index(fields=['invoice', 'share_type', 'shared_date'], name='invoices_in_invoice_share_idx'),
        ),
        migrations.AddIndex(
            model_name='invoiceshareevent',
            index=models.Index(fields=['invoice', 'year', 'month'], name='invoices_in_invoice_year_idx'),
        ),
        migrations.AddIndex(
            model_name='invoiceshareevent',
            index=models.Index(fields=['shared_date'], name='invoices_in_shared_d_idx'),
        ),
        migrations.AddIndex(
            model_name='invoiceshareevent',
            index=models.Index(fields=['year', 'month'], name='invoices_in_year_mon_idx'),
        ),
        migrations.AddIndex(
            model_name='invoiceshareevent',
            index=models.Index(fields=['share_type'], name='invoices_in_share_t_idx'),
        ),
        migrations.AddIndex(
            model_name='invoiceshareevent',
            index=models.Index(fields=['country'], name='invoices_in_country_idx'),
        ),
        migrations.AddIndex(
            model_name='invoiceshareevent',
            index=models.Index(fields=['shared_at'], name='invoices_in_shared_a_idx'),
        ),
    ]

