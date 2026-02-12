"""
Management command to create default invoice templates for various purposes
"""
from django.core.management.base import BaseCommand
from invoices.models import Template


class Command(BaseCommand):
    help = 'Creates default invoice templates for various purposes'

    def handle(self, *args, **options):
        templates = [
            self._get_basic_template(),
            self._get_professional_template(),
            self._get_modern_template(),
            self._get_service_template(),
            self._get_product_template(),
            self._get_freelancer_template(),
            self._get_consulting_template(),
            self._get_construction_template(),
            self._get_medical_template(),
            self._get_restaurant_template(),
            self._get_ecommerce_template(),
            self._get_legal_template(),
            self._get_creative_template(),
            self._get_real_estate_template(),
        ]

        created_count = 0
        updated_count = 0

        for template_data in templates:
            template, created = Template.objects.get_or_create(
                name=template_data['name'],
                defaults=template_data['defaults']
            )
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'✓ Created: {template.name}')
                )
            else:
                # Update existing template
                for key, value in template_data['defaults'].items():
                    setattr(template, key, value)
                template.save()
                updated_count += 1
                self.stdout.write(
                    self.style.WARNING(f'↻ Updated: {template.name}')
                )

        self.stdout.write(
            self.style.SUCCESS(
                f'\nCompleted: {created_count} created, {updated_count} updated'
            )
        )

    def _get_basic_template(self):
        return {
            'name': 'Basic Invoice Template',
            'defaults': {
                'description': 'A simple and clean invoice template for general use',
                'html_template': """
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
                <div class="logo-container">
                    <img src="{{logo_url}}" alt="Company Logo" class="company-logo" />
                </div>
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
                    <th>UOM</th>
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
        
        <div class="signature-section">
            <div class="signature-container">
                <img src="{{signature_url}}" alt="Signature" class="signature-image" />
            </div>
        </div>
        
        <div class="footer">
            <p>Thank you for your business!</p>
        </div>
        
        <!-- Footer config placeholder - will be replaced with redirectable footer if configured -->
        <div class="invoice-footer-placeholder"></div>
    </div>
</body>
</html>
                """,
                'css': """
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
.items-table {
    width: 100%;
    border-collapse: collapse;
    margin-bottom: 30px;
}
.items-table th, .items-table td {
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
.notes-section {
    margin-bottom: 30px;
    padding: 15px;
    background-color: #f8f9fa;
    border-radius: 4px;
}
.logo-container {
    margin-bottom: 20px;
}
.company-logo {
    max-width: 200px;
    max-height: 80px;
    object-fit: contain;
}
.signature-section {
    margin: 40px 0 20px 0;
    text-align: right;
}
.signature-container {
    display: inline-block;
}
.signature-image {
    max-width: 200px;
    max-height: 80px;
    object-fit: contain;
}
.invoice-footer-placeholder {
    margin-top: 30px;
    padding: 10px 0;
}
.invoice-footer {
    text-align: center;
    font-size: 10px;
    color: #666;
    padding: 10px 0;
    border-top: 1px solid #ddd;
    margin-top: 20px;
}
.invoice-footer a {
    color: inherit;
    text-decoration: underline;
}
                """,
                'is_active': True
            }
        }

    def _get_professional_template(self):
        return {
            'name': 'Professional Corporate Template',
            'defaults': {
                'description': 'Elegant corporate invoice template with formal styling',
                'html_template': """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Invoice</title>
</head>
<body>
    <div class="invoice-container">
        <div class="header-professional">
            <div class="company-header">
                <div class="logo-container-professional">
                    <img src="{{logo_url}}" alt="Company Logo" class="company-logo-professional" />
                </div>
                <h1 class="company-name">{{company.name}}</h1>
                <div class="company-details">
                    <p>{{company.address}}</p>
                    <p>{{company.email}} | {{company.phone}}</p>
                </div>
            </div>
            <div class="invoice-header">
                <div class="invoice-box">
                    <h2>INVOICE</h2>
                    <div class="invoice-details">
                        <p><span class="label">Invoice #:</span> <span class="value">{{invoice_number}}</span></p>
                        <p><span class="label">Date:</span> <span class="value">{{date}}</span></p>
                    </div>
                </div>
            </div>
        </div>
        
        <div class="billing-section">
            <div class="bill-to">
                <h3>Bill To</h3>
                <p class="customer-name">{{customer.name}}</p>
                <p>{{customer.address}}</p>
                <p>{{customer.email}}</p>
            </div>
        </div>
        
        <table class="items-table-professional">
            <thead>
                <tr>
                    <th>Item Description</th>
                    <th class="text-right">Qty</th>
                    <th class="text-right">UOM</th>
                    <th class="text-right">Unit Price</th>
                    <th class="text-right">Amount</th>
                </tr>
            </thead>
            <tbody>
                {{#items}}
                {{/items}}
            </tbody>
        </table>
        
        <div class="summary-section">
            <div class="summary-box">
                <div class="summary-row">
                    <span class="summary-label">Subtotal:</span>
                    <span class="summary-value">${{subtotal}}</span>
                </div>
                <div class="summary-row">
                    <span class="summary-label">Tax:</span>
                    <span class="summary-value">${{tax}}</span>
                </div>
                <div class="summary-row total-row">
                    <span class="summary-label">Total Amount Due:</span>
                    <span class="summary-value">${{total}}</span>
                </div>
            </div>
        </div>
        
        <div class="notes-section-professional">
            <h4>Payment Terms</h4>
            <p>{{notes}}</p>
        </div>
        
        <div class="signature-section-professional">
            <div class="signature-container-professional">
                <img src="{{signature_url}}" alt="Signature" class="signature-image-professional" />
            </div>
        </div>
        
        <div class="footer-professional">
            <p>Please remit payment within 30 days. Thank you for your business.</p>
        </div>
        
        <!-- Footer config placeholder - will be replaced with redirectable footer if configured -->
        <div class="invoice-footer-placeholder"></div>
    </div>
</body>
</html>
                """,
                'css': """
body {
    font-family: 'Georgia', 'Times New Roman', serif;
    margin: 0;
    padding: 30px;
    background: #f5f5f5;
    color: #2c3e50;
}
.invoice-container {
    max-width: 900px;
    margin: 0 auto;
    background: white;
    padding: 50px;
    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
}
.header-professional {
    border-bottom: 3px solid #2c3e50;
    padding-bottom: 25px;
    margin-bottom: 30px;
}
.company-name {
    font-size: 32px;
    margin: 0 0 15px 0;
    color: #2c3e50;
    font-weight: bold;
}
.invoice-box {
    background: #2c3e50;
    color: white;
    padding: 20px;
    text-align: center;
    border-radius: 4px;
}
.invoice-box h2 {
    margin: 0 0 15px 0;
    font-size: 28px;
}
.invoice-details {
    display: flex;
    justify-content: space-around;
}
.label {
    font-weight: bold;
    margin-right: 10px;
}
.items-table-professional {
    width: 100%;
    border-collapse: collapse;
    margin: 30px 0;
}
.items-table-professional th {
    background: #34495e;
    color: white;
    padding: 15px;
    text-align: left;
    font-weight: bold;
}
.items-table-professional td {
    padding: 15px;
    border-bottom: 1px solid #ecf0f1;
}
.text-right {
    text-align: right;
}
.summary-box {
    background: #ecf0f1;
    padding: 20px;
    border-radius: 4px;
    margin: 30px 0;
    float: right;
    min-width: 300px;
}
.summary-row {
    display: flex;
    justify-content: space-between;
    margin-bottom: 10px;
    padding: 8px 0;
    border-bottom: 1px solid #bdc3c7;
}
.total-row {
    border-top: 2px solid #2c3e50;
    border-bottom: none;
    font-size: 18px;
    font-weight: bold;
    margin-top: 10px;
    padding-top: 15px;
}
.logo-container-professional {
    margin-bottom: 20px;
}
.company-logo-professional {
    max-width: 250px;
    max-height: 100px;
    object-fit: contain;
}
.signature-section-professional {
    margin: 40px 0 20px 0;
    text-align: right;
}
.signature-container-professional {
    display: inline-block;
}
.signature-image-professional {
    max-width: 250px;
    max-height: 100px;
    object-fit: contain;
}
.invoice-footer-placeholder {
    margin-top: 30px;
    padding: 10px 0;
}
.invoice-footer {
    text-align: center;
    font-size: 10px;
    color: #666;
    padding: 10px 0;
    border-top: 1px solid #ddd;
    margin-top: 20px;
}
.invoice-footer a {
    color: inherit;
    text-decoration: underline;
}
                """,
                'is_active': True
            }
        }

    def _get_modern_template(self):
        return {
            'name': 'Modern Minimalist Template',
            'defaults': {
                'description': 'Clean, modern invoice design with minimalist aesthetics',
                'html_template': """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Invoice</title>
</head>
<body>
    <div class="invoice-container-modern">
        <div class="modern-header">
            <div class="logo-section">
                <div class="logo-container-modern">
                    <img src="{{logo_url}}" alt="Company Logo" class="company-logo-modern" />
                </div>
                <h1>{{company.name}}</h1>
            </div>
            <div class="invoice-number-section">
                <span class="invoice-label">INVOICE</span>
                <span class="invoice-number">{{invoice_number}}</span>
                <span class="invoice-date">{{date}}</span>
            </div>
        </div>
        
        <div class="modern-content">
            <div class="from-to-section">
                <div class="from-box">
                    <h3>From</h3>
                    <p>{{company.name}}</p>
                    <p>{{company.address}}</p>
                    <p>{{company.email}}</p>
                    <p>{{company.phone}}</p>
                </div>
                <div class="to-box">
                    <h3>To</h3>
                    <p>{{customer.name}}</p>
                    <p>{{customer.address}}</p>
                    <p>{{customer.email}}</p>
                </div>
            </div>
            
            <table class="modern-table">
                <thead>
                    <tr>
                        <th>Item</th>
                        <th>Qty</th>
                        <th>UOM</th>
                        <th>Price</th>
                        <th>Total</th>
                    </tr>
                </thead>
                <tbody>
                    {{#items}}
                    {{/items}}
                </tbody>
            </table>
            
            <div class="modern-totals">
                <div class="total-line">
                    <span>Subtotal</span>
                    <span>${{subtotal}}</span>
                </div>
                <div class="total-line">
                    <span>Tax</span>
                    <span>${{tax}}</span>
                </div>
                <div class="total-line final-total">
                    <span>Total</span>
                    <span>${{total}}</span>
                </div>
            </div>
            
            <div class="modern-notes">
                <p>{{notes}}</p>
            </div>
            
            <div class="signature-section-modern">
                <div class="signature-container-modern">
                    <img src="{{signature_url}}" alt="Signature" class="signature-image-modern" />
                </div>
            </div>
            
            <!-- Footer config placeholder - will be replaced with redirectable footer if configured -->
            <div class="invoice-footer-placeholder"></div>
        </div>
    </div>
</body>
</html>
                """,
                'css': """
body {
    font-family: 'Helvetica Neue', Arial, sans-serif;
    margin: 0;
    padding: 40px;
    background: #ffffff;
    color: #1a1a1a;
}
.invoice-container-modern {
    max-width: 850px;
    margin: 0 auto;
    background: white;
}
.modern-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-bottom: 40px;
    border-bottom: 1px solid #e0e0e0;
    margin-bottom: 40px;
}
.logo-section h1 {
    font-size: 36px;
    font-weight: 300;
    margin: 0;
    color: #1a1a1a;
    letter-spacing: -1px;
}
.invoice-number-section {
    text-align: right;
}
.invoice-label {
    display: block;
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 2px;
    color: #999;
    margin-bottom: 5px;
}
.invoice-number {
    display: block;
    font-size: 24px;
    font-weight: 600;
    margin-bottom: 5px;
}
.invoice-date {
    display: block;
    font-size: 14px;
    color: #666;
}
.from-to-section {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 40px;
    margin-bottom: 40px;
}
.from-box h3, .to-box h3 {
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 1px;
    color: #999;
    margin-bottom: 15px;
}
.modern-table {
    width: 100%;
    border-collapse: collapse;
    margin: 40px 0;
}
.modern-table th {
    text-align: left;
    padding: 15px 0;
    border-bottom: 2px solid #1a1a1a;
    font-weight: 600;
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 1px;
}
.modern-table td {
    padding: 20px 0;
    border-bottom: 1px solid #e0e0e0;
}
.modern-totals {
    margin-top: 40px;
    text-align: right;
}
.total-line {
    display: flex;
    justify-content: space-between;
    padding: 10px 0;
    width: 300px;
    margin-left: auto;
}
.final-total {
    border-top: 2px solid #1a1a1a;
    margin-top: 10px;
    padding-top: 15px;
    font-size: 20px;
    font-weight: 600;
}
.logo-container-modern {
    margin-bottom: 20px;
}
.company-logo-modern {
    max-width: 200px;
    max-height: 80px;
    object-fit: contain;
}
.signature-section-modern {
    margin: 40px 0 20px 0;
    text-align: right;
}
.signature-container-modern {
    display: inline-block;
}
.signature-image-modern {
    max-width: 200px;
    max-height: 80px;
    object-fit: contain;
}
.invoice-footer-placeholder {
    margin-top: 30px;
    padding: 10px 0;
}
.invoice-footer {
    text-align: center;
    font-size: 10px;
    color: #666;
    padding: 10px 0;
    border-top: 1px solid #e0e0e0;
    margin-top: 20px;
}
.invoice-footer a {
    color: inherit;
    text-decoration: underline;
}
                """,
                'is_active': True
            }
        }

    def _get_service_template(self):
        return {
            'name': 'Service Invoice Template',
            'defaults': {
                'description': 'Template designed for service-based businesses',
                'html_template': """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Service Invoice</title>
</head>
<body>
    <div class="service-invoice">
        <div class="service-header">
            <div class="service-company">
                <div class="logo-container-service">
                    <img src="{{logo_url}}" alt="Company Logo" class="company-logo-service" />
                </div>
                <h1>{{company.name}}</h1>
                <p class="service-tagline">Professional Services</p>
            </div>
            <div class="service-invoice-info">
                <h2>SERVICE INVOICE</h2>
                <table class="info-table">
                    <tr>
                        <td>Invoice #:</td>
                        <td>{{invoice_number}}</td>
                    </tr>
                    <tr>
                        <td>Date:</td>
                        <td>{{date}}</td>
                    </tr>
                </table>
            </div>
        </div>
        
        <div class="service-client">
            <h3>Client Information</h3>
            <div class="client-details">
                <p><strong>{{customer.name}}</strong></p>
                <p>{{customer.address}}</p>
                <p>{{customer.email}}</p>
            </div>
        </div>
        
        <div class="service-items">
            <h3>Services Provided</h3>
            <table class="service-table">
                <thead>
                    <tr>
                        <th>Service Description</th>
                        <th>Hours/Qty</th>
                        <th>UOM</th>
                        <th>Rate</th>
                        <th>Amount</th>
                    </tr>
                </thead>
                <tbody>
                    {{#items}}
                    {{/items}}
                </tbody>
            </table>
        </div>
        
        <div class="service-summary">
            <div class="summary-details">
                <div class="summary-item">
                    <span>Subtotal:</span>
                    <span>${{subtotal}}</span>
                </div>
                <div class="summary-item">
                    <span>Tax:</span>
                    <span>${{tax}}</span>
                </div>
                <div class="summary-item total">
                    <span>Total Due:</span>
                    <span>${{total}}</span>
                </div>
            </div>
        </div>
        
        <div class="service-notes">
            <h4>Additional Notes</h4>
            <p>{{notes}}</p>
        </div>
        
        <div class="signature-section-service">
            <div class="signature-container-service">
                <img src="{{signature_url}}" alt="Signature" class="signature-image-service" />
            </div>
        </div>
        
        <div class="service-footer">
            <p>Payment is due within 15 days. Thank you for choosing our services.</p>
        </div>
        
        <!-- Footer config placeholder - will be replaced with redirectable footer if configured -->
        <div class="invoice-footer-placeholder"></div>
    </div>
</body>
</html>
                """,
                'css': """
body {
    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    margin: 0;
    padding: 30px;
    background: #f8f9fa;
}
.service-invoice {
    max-width: 800px;
    margin: 0 auto;
    background: white;
    padding: 40px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.1);
}
.service-header {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    padding: 30px;
    border-radius: 8px;
    margin-bottom: 30px;
    display: flex;
    justify-content: space-between;
    align-items: center;
}
.service-company h1 {
    margin: 0 0 10px 0;
    font-size: 32px;
}
.service-tagline {
    margin: 0;
    opacity: 0.9;
    font-size: 14px;
}
.service-invoice-info h2 {
    margin: 0 0 15px 0;
    font-size: 24px;
}
.info-table td {
    padding: 5px 10px;
    font-size: 14px;
}
.service-client {
    background: #f8f9fa;
    padding: 20px;
    border-radius: 6px;
    margin-bottom: 30px;
}
.service-client h3 {
    margin: 0 0 15px 0;
    color: #667eea;
}
.service-table {
    width: 100%;
    border-collapse: collapse;
    margin: 30px 0;
}
.service-table th {
    background: #667eea;
    color: white;
    padding: 15px;
    text-align: left;
}
.service-table td {
    padding: 15px;
    border-bottom: 1px solid #e0e0e0;
}
.service-summary {
    background: #f8f9fa;
    padding: 20px;
    border-radius: 6px;
    margin: 30px 0;
}
.summary-details {
    max-width: 400px;
    margin-left: auto;
}
.summary-item {
    display: flex;
    justify-content: space-between;
    padding: 10px 0;
    border-bottom: 1px solid #ddd;
}
.summary-item.total {
    border-top: 2px solid #667eea;
    border-bottom: none;
    font-size: 18px;
    font-weight: bold;
    margin-top: 10px;
    padding-top: 15px;
}
.logo-container-service {
    margin-bottom: 15px;
}
.company-logo-service {
    max-width: 200px;
    max-height: 80px;
    object-fit: contain;
}
.signature-section-service {
    margin: 40px 0 20px 0;
    text-align: right;
}
.signature-container-service {
    display: inline-block;
}
.signature-image-service {
    max-width: 200px;
    max-height: 80px;
    object-fit: contain;
}
.invoice-footer-placeholder {
    margin-top: 30px;
    padding: 10px 0;
}
.invoice-footer {
    text-align: center;
    font-size: 10px;
    color: #666;
    padding: 10px 0;
    border-top: 1px solid #ddd;
    margin-top: 20px;
}
.invoice-footer a {
    color: inherit;
    text-decoration: underline;
}
                """,
                'is_active': True
            }
        }

    def _get_product_template(self):
        return {
            'name': 'Product/Retail Invoice Template',
            'defaults': {
                'description': 'Template optimized for product sales and retail businesses',
                'html_template': """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Sales Invoice</title>
</head>
<body>
    <div class="product-invoice">
        <div class="product-header">
            <div class="store-info">
                <div class="logo-container-product">
                    <img src="{{logo_url}}" alt="Company Logo" class="company-logo-product" />
                </div>
                <h1>{{company.name}}</h1>
                <p>{{company.address}}</p>
                <p>Tel: {{company.phone}} | Email: {{company.email}}</p>
            </div>
            <div class="invoice-details-box">
                <h2>SALES INVOICE</h2>
                <div class="invoice-meta">
                    <p><strong>Invoice #:</strong> {{invoice_number}}</p>
                    <p><strong>Date:</strong> {{date}}</p>
                </div>
            </div>
        </div>
        
        <div class="customer-box">
            <h3>Customer Details</h3>
            <p><strong>Name:</strong> {{customer.name}}</p>
            <p><strong>Address:</strong> {{customer.address}}</p>
            <p><strong>Email:</strong> {{customer.email}}</p>
        </div>
        
        <div class="products-section">
            <h3>Items Purchased</h3>
            <table class="product-table">
                <thead>
                    <tr>
                        <th>#</th>
                        <th>Product Description</th>
                        <th>Qty</th>
                        <th>UOM</th>
                        <th>Unit Price</th>
                        <th>Total</th>
                    </tr>
                </thead>
                <tbody>
                    {{#items}}
                    {{/items}}
                </tbody>
            </table>
        </div>
        
        <div class="payment-summary">
            <div class="payment-box">
                <div class="payment-row">
                    <span>Subtotal:</span>
                    <span>${{subtotal}}</span>
                </div>
                <div class="payment-row">
                    <span>Tax:</span>
                    <span>${{tax}}</span>
                </div>
                <div class="payment-row payment-total">
                    <span>Grand Total:</span>
                    <span>${{total}}</span>
                </div>
            </div>
        </div>
        
        <div class="product-notes">
            <h4>Terms & Conditions</h4>
            <p>{{notes}}</p>
        </div>
        
        <div class="signature-section-product">
            <div class="signature-container-product">
                <img src="{{signature_url}}" alt="Signature" class="signature-image-product" />
            </div>
        </div>
        
        <div class="product-footer">
            <p>Thank you for your purchase! Please keep this invoice for your records.</p>
        </div>
        
        <!-- Footer config placeholder - will be replaced with redirectable footer if configured -->
        <div class="invoice-footer-placeholder"></div>
    </div>
</body>
</html>
                """,
                'css': """
body {
    font-family: Arial, sans-serif;
    margin: 0;
    padding: 20px;
    background: #ffffff;
}
.product-invoice {
    max-width: 900px;
    margin: 0 auto;
    background: white;
    border: 2px solid #333;
    padding: 30px;
}
.product-header {
    border-bottom: 3px double #333;
    padding-bottom: 20px;
    margin-bottom: 25px;
    display: flex;
    justify-content: space-between;
}
.store-info h1 {
    margin: 0 0 10px 0;
    font-size: 28px;
    color: #333;
}
.invoice-details-box {
    text-align: right;
}
.invoice-details-box h2 {
    margin: 0 0 15px 0;
    font-size: 24px;
    color: #333;
}
.customer-box {
    background: #f0f0f0;
    padding: 15px;
    border-left: 4px solid #333;
    margin-bottom: 25px;
}
.customer-box h3 {
    margin: 0 0 10px 0;
    color: #333;
}
.product-table {
    width: 100%;
    border-collapse: collapse;
    margin: 25px 0;
    border: 1px solid #333;
}
.product-table th {
    background: #333;
    color: white;
    padding: 12px;
    text-align: left;
    font-weight: bold;
}
.product-table td {
    padding: 12px;
    border-bottom: 1px solid #ddd;
    border-right: 1px solid #ddd;
}
.product-table tr:last-child td {
    border-bottom: none;
}
.payment-summary {
    margin: 25px 0;
}
.payment-box {
    border: 2px solid #333;
    padding: 20px;
    max-width: 400px;
    margin-left: auto;
}
.payment-row {
    display: flex;
    justify-content: space-between;
    padding: 8px 0;
    border-bottom: 1px solid #ddd;
}
.payment-total {
    border-top: 2px solid #333;
    border-bottom: none;
    font-size: 18px;
    font-weight: bold;
    margin-top: 10px;
    padding-top: 15px;
}
.logo-container-product {
    margin-bottom: 15px;
}
.company-logo-product {
    max-width: 200px;
    max-height: 80px;
    object-fit: contain;
}
.signature-section-product {
    margin: 40px 0 20px 0;
    text-align: right;
}
.signature-container-product {
    display: inline-block;
}
.signature-image-product {
    max-width: 200px;
    max-height: 80px;
    object-fit: contain;
}
.invoice-footer-placeholder {
    margin-top: 30px;
    padding: 10px 0;
}
.invoice-footer {
    text-align: center;
    font-size: 10px;
    color: #666;
    padding: 10px 0;
    border-top: 1px solid #ddd;
    margin-top: 20px;
}
.invoice-footer a {
    color: inherit;
    text-decoration: underline;
}
                """,
                'is_active': True
            }
        }

    def _get_freelancer_template(self):
        return {
            'name': 'Freelancer Invoice Template',
            'defaults': {
                'description': 'Simple, friendly template perfect for freelancers and independent contractors',
                'html_template': """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Invoice</title>
</head>
<body>
    <div class="freelancer-invoice">
        <div class="freelancer-top">
            <div class="freelancer-info">
                <div class="logo-container-freelancer">
                    <img src="{{logo_url}}" alt="Company Logo" class="company-logo-freelancer" />
                </div>
                <h1>{{company.name}}</h1>
                <p>{{company.address}}</p>
                <p>{{company.email}} • {{company.phone}}</p>
            </div>
            <div class="invoice-badge">
                <span>INVOICE</span>
            </div>
        </div>
        
        <div class="invoice-meta-freelancer">
            <div class="meta-item">
                <span class="meta-label">Invoice #</span>
                <span class="meta-value">{{invoice_number}}</span>
            </div>
            <div class="meta-item">
                <span class="meta-label">Date</span>
                <span class="meta-value">{{date}}</span>
            </div>
        </div>
        
        <div class="client-info-freelancer">
            <h3>Bill To</h3>
            <p class="client-name">{{customer.name}}</p>
            <p>{{customer.address}}</p>
            <p>{{customer.email}}</p>
        </div>
        
        <div class="work-items">
            <table class="freelancer-table">
                <thead>
                    <tr>
                        <th>Description</th>
                        <th>Quantity</th>
                        <th>UOM</th>
                        <th>Rate</th>
                        <th>Amount</th>
                    </tr>
                </thead>
                <tbody>
                    {{#items}}
                    {{/items}}
                </tbody>
            </table>
        </div>
        
        <div class="freelancer-totals">
            <div class="total-item">
                <span>Subtotal</span>
                <span>${{subtotal}}</span>
            </div>
            <div class="total-item">
                <span>Tax</span>
                <span>${{tax}}</span>
            </div>
            <div class="total-item highlight">
                <span>Total</span>
                <span>${{total}}</span>
            </div>
        </div>
        
        <div class="freelancer-message">
            <p>{{notes}}</p>
        </div>
        
        <div class="signature-section-freelancer">
            <div class="signature-container-freelancer">
                <img src="{{signature_url}}" alt="Signature" class="signature-image-freelancer" />
            </div>
        </div>
        
        <div class="freelancer-footer">
            <p>Thanks for working with me!</p>
        </div>
        
        <!-- Footer config placeholder - will be replaced with redirectable footer if configured -->
        <div class="invoice-footer-placeholder"></div>
    </div>
</body>
</html>
                """,
                'css': """
body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    margin: 0;
    padding: 30px;
    background: #fafafa;
}
.freelancer-invoice {
    max-width: 750px;
    margin: 0 auto;
    background: white;
    padding: 40px;
    border-radius: 12px;
    box-shadow: 0 4px 12px rgba(0,0,0,0.1);
}
.freelancer-top {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 30px;
    padding-bottom: 30px;
    border-bottom: 2px solid #f0f0f0;
}
.freelancer-info h1 {
    margin: 0 0 10px 0;
    font-size: 28px;
    color: #2d3748;
    font-weight: 600;
}
.invoice-badge {
    background: #4299e1;
    color: white;
    padding: 12px 24px;
    border-radius: 6px;
    font-weight: 600;
    font-size: 14px;
    text-transform: uppercase;
    letter-spacing: 1px;
}
.invoice-meta-freelancer {
    display: flex;
    gap: 30px;
    margin-bottom: 30px;
    padding: 20px;
    background: #f7fafc;
    border-radius: 8px;
}
.meta-label {
    display: block;
    font-size: 12px;
    color: #718096;
    margin-bottom: 5px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}
.meta-value {
    display: block;
    font-size: 16px;
    font-weight: 600;
    color: #2d3748;
}
.client-info-freelancer {
    background: #edf2f7;
    padding: 20px;
    border-radius: 8px;
    margin-bottom: 30px;
}
.client-info-freelancer h3 {
    margin: 0 0 15px 0;
    font-size: 14px;
    text-transform: uppercase;
    color: #718096;
    letter-spacing: 1px;
}
.client-name {
    font-weight: 600;
    font-size: 18px;
    color: #2d3748;
    margin: 10px 0;
}
.freelancer-table {
    width: 100%;
    border-collapse: collapse;
    margin: 30px 0;
}
.freelancer-table th {
    background: #4299e1;
    color: white;
    padding: 15px;
    text-align: left;
    font-weight: 600;
    font-size: 13px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}
.freelancer-table td {
    padding: 15px;
    border-bottom: 1px solid #e2e8f0;
}
.freelancer-totals {
    background: #f7fafc;
    padding: 20px;
    border-radius: 8px;
    margin: 30px 0;
    max-width: 350px;
    margin-left: auto;
}
.total-item {
    display: flex;
    justify-content: space-between;
    padding: 10px 0;
    border-bottom: 1px solid #e2e8f0;
}
.total-item.highlight {
    border-top: 2px solid #4299e1;
    border-bottom: none;
    font-size: 20px;
    font-weight: 700;
    margin-top: 10px;
    padding-top: 15px;
    color: #2d3748;
}
.freelancer-message {
    background: #fff5e6;
    padding: 20px;
    border-radius: 8px;
    border-left: 4px solid #f6ad55;
    margin: 30px 0;
}
.freelancer-footer {
    text-align: center;
    padding-top: 30px;
    border-top: 2px solid #f0f0f0;
    color: #718096;
    font-size: 14px;
}
.logo-container-freelancer {
    margin-bottom: 15px;
}
.company-logo-freelancer {
    max-width: 180px;
    max-height: 70px;
    object-fit: contain;
}
.signature-section-freelancer {
    margin: 40px 0 20px 0;
    text-align: right;
}
.signature-container-freelancer {
    display: inline-block;
}
.signature-image-freelancer {
    max-width: 180px;
    max-height: 70px;
    object-fit: contain;
}
.invoice-footer-placeholder {
    margin-top: 30px;
    padding: 10px 0;
}
.invoice-footer {
    text-align: center;
    font-size: 10px;
    color: #666;
    padding: 10px 0;
    border-top: 1px solid #e2e8f0;
    margin-top: 20px;
}
.invoice-footer a {
    color: inherit;
    text-decoration: underline;
}
                """,
                'is_active': True
            }
        }

