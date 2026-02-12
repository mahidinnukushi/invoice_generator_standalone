"""
Management command to create a sample invoice template
"""
from django.core.management.base import BaseCommand
from invoices.models import Template


class Command(BaseCommand):
    help = 'Creates a sample invoice template'

    def handle(self, *args, **options):
        template_html = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Invoice</title>
</head>
<body>
    <div class="invoice-container">
        <div class="header">
            <div class="company-info">
                <h1>{{company.name}}</h1>
                <p>{{company.address}}</p>
                <p>Email: {{company.email}}</p>
                <p>Phone: {{company.phone}}</p>
            </div>
            <div class="invoice-info">
                <h2>INVOICE</h2>
                <p><strong>Invoice #:</strong> {{invoice_number}}</p>
                <p><strong>Date:</strong> {{date}}</p>
            </div>
        </div>
        
        <div class="customer-section">
            <h3>Bill To:</h3>
            <p><strong>{{customer.name}}</strong></p>
            <p>{{customer.address}}</p>
            <p>Email: {{customer.email}}</p>
        </div>
        
        <table class="items-table">
            <thead>
                <tr>
                    <th>Description</th>
                    <th>Quantity</th>
                    <th>Unit Price</th>
                    <th>Total</th>
                </tr>
            </thead>
            <tbody>
                {{#items}}
                {{/items}}
            </tbody>
        </table>
        
        <div class="totals-section">
            <p><strong>Subtotal:</strong> ${{subtotal}}</p>
            <p><strong>Tax:</strong> ${{tax}}</p>
            <p><strong>Total:</strong> ${{total}}</p>
        </div>
        
        <div class="notes-section">
            <h3>Notes:</h3>
            <p>{{notes}}</p>
        </div>
        
        <div class="footer">
            <p>Thank you for your business!</p>
        </div>
    </div>
</body>
</html>
        """

        template_css = """
body {
    font-family: Arial, sans-serif;
    margin: 0;
    padding: 20px;
    color: #333;
}

.invoice-container {
    max-width: 800px;
    margin: 0 auto;
    background: white;
    padding: 40px;
    box-shadow: 0 0 10px rgba(0,0,0,0.1);
}

.header {
    display: flex;
    justify-content: space-between;
    margin-bottom: 30px;
    border-bottom: 2px solid #007bff;
    padding-bottom: 20px;
}

.company-info h1 {
    margin: 0 0 10px 0;
    color: #007bff;
}

.invoice-info h2 {
    margin: 0 0 10px 0;
    color: #333;
}

.customer-section {
    margin-bottom: 30px;
}

.items-table {
    width: 100%;
    border-collapse: collapse;
    margin-bottom: 30px;
}

.items-table th,
.items-table td {
    padding: 12px;
    text-align: left;
    border-bottom: 1px solid #ddd;
}

.items-table th {
    background-color: #f8f9fa;
    font-weight: bold;
}

.totals-section {
    text-align: right;
    margin-bottom: 30px;
}

.totals-section p {
    margin: 5px 0;
    font-size: 16px;
}

.notes-section {
    margin-bottom: 30px;
    padding: 15px;
    background-color: #f8f9fa;
    border-radius: 4px;
}

.footer {
    text-align: center;
    margin-top: 40px;
    padding-top: 20px;
    border-top: 1px solid #ddd;
    color: #666;
}
        """

        template, created = Template.objects.get_or_create(
            name='Basic Invoice Template',
            defaults={
                'description': 'A simple and clean invoice template',
                'html_template': template_html,
                'css': template_css,
                'is_active': True
            }
        )

        if created:
            self.stdout.write(
                self.style.SUCCESS(f'Successfully created template: {template.name}')
            )
        else:
            self.stdout.write(
                self.style.WARNING(f'Template already exists: {template.name}')
            )

