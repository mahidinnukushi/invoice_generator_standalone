#!/usr/bin/env python
"""
Script to add footer configuration to database
"""
import sys
import os
import django

# Setup Django
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'invoice_generator.settings')
django.setup()

from invoices.models import FooterConfig

def main():
    import sys
    
    # Check if default footer exists
    existing_default = FooterConfig.objects.filter(product_tag__isnull=True).first()
    
    if existing_default:
        print(f"Found existing default footer: {existing_default.name}")
        print(f"  Current text: '{existing_default.text}'")
        print(f"  Current redirect URL: {existing_default.redirection_url or 'Not set'}")
        print(f"\nTo update, use Django admin or the create_default_footer management command.")
        print(f"Example: python manage.py create_default_footer --text 'Your text' --redirect-url 'https://example.com' --update")
        return
    
    # No default footer exists - require user to provide configuration
    print("No default footer configuration found.")
    print("Please use the Django admin or management command to create one:")
    print("  python manage.py create_default_footer --text 'Your footer text' --redirect-url 'https://example.com'")
    sys.exit(1)

if __name__ == '__main__':
    main()

