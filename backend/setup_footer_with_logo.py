#!/usr/bin/env python
"""
Script to set up footer configuration with logo
Usage: python setup_footer_with_logo.py <logo_s3_key_or_url>
"""
import sys
import os
import django
import re

# Setup Django
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'invoice_generator.settings')
django.setup()

from invoices.models import FooterConfig
from invoices.services import S3Service

def extract_s3_key_from_url(s3_url):
    """Extract S3 key from S3 URL"""
    # Pattern: https://bucket.s3-region.amazonaws.com/key
    # or: https://bucket.s3-region.amazonaws.com/key
    pattern = r'https?://[^/]+/(.+)'
    match = re.search(pattern, s3_url)
    if match:
        return match.group(1)
    return None

def main():
    if len(sys.argv) < 2:
        print("Usage: python setup_footer_with_logo.py <logo_s3_key_or_url>")
        print("\nExamples:")
        print("  python setup_footer_with_logo.py assets/watermarks/logo.png")
        print("  python setup_footer_with_logo.py https://bucket.s3.amazonaws.com/assets/watermarks/logo.png")
        sys.exit(1)
    
    logo_input = sys.argv[1]
    
    # Check if footer config exists, use it; otherwise require user to provide values
    from invoices.models import FooterConfig
    existing_footer = FooterConfig.objects.filter(product_tag__isnull=True).first()
    
    if existing_footer:
        # Use existing footer config values
        redirect_url = existing_footer.redirection_url
        footer_text = existing_footer.text
        if not redirect_url:
            print("Error: Footer config exists but has no redirect URL. Please set it via Django admin.")
            sys.exit(1)
        if not footer_text:
            print("Error: Footer config exists but has no text. Please set it via Django admin.")
            sys.exit(1)
    else:
        print("Error: No footer configuration found. Please create one first using:")
        print("  python manage.py create_default_footer --text 'Your footer text' --redirect-url 'https://example.com'")
        sys.exit(1)
    
    # Determine if input is URL or key
    if logo_input.startswith('http://') or logo_input.startswith('https://'):
        # It's a URL, extract the key
        logo_s3_key = extract_s3_key_from_url(logo_input)
        if not logo_s3_key:
            print(f"Error: Could not extract S3 key from URL: {logo_input}")
            sys.exit(1)
        print(f"Extracted S3 key from URL: {logo_s3_key}")
    else:
        # It's already an S3 key
        logo_s3_key = logo_input
    
    # Verify the S3 key exists (optional check)
    try:
        s3_service = S3Service()
        # Try to generate URL to verify key exists
        test_url = s3_service.get_direct_s3_url(logo_s3_key)
        print(f"✓ Verified logo S3 key: {logo_s3_key}")
        print(f"  Direct S3 URL: {test_url}")
    except Exception as e:
        print(f"Warning: Could not verify S3 key: {e}")
        print("Continuing anyway...")
    
    # Check if default footer exists
    existing_default = FooterConfig.objects.filter(product_tag__isnull=True).first()
    
    footer_data = {
        'name': 'Default Footer',
        'text': footer_text,
        'redirection_url': redirect_url,
        'redirect_url': redirect_url,  # Legacy field
        'redirection_logo_s3_key': logo_s3_key,
        'watermark_asset_s3_key': logo_s3_key,  # Legacy field
    }
    
    if existing_default:
        # Update existing
        for key, value in footer_data.items():
            setattr(existing_default, key, value)
        existing_default.save()
        print(f"\n✓ Updated default footer configuration:")
    else:
        # Create new
        existing_default = FooterConfig.objects.create(**footer_data)
        print(f"\n✓ Created default footer configuration:")
    
    print(f"  Name: {existing_default.name}")
    print(f"  Text: '{footer_text}'")
    print(f"  Logo S3 Key: {logo_s3_key}")
    print(f"  Redirect URL: {redirect_url}")
    print(f"\nThe footer will now appear on all invoices with:")
    print(f"  '{footer_text}' + your logo")
    print(f"  Clicking on it will redirect to: {redirect_url}")

if __name__ == '__main__':
    main()

