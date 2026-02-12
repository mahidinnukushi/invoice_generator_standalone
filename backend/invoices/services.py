"""
Business logic services for invoice generation
"""
import os
import re
import uuid
from datetime import datetime, timedelta
from typing import Dict, Optional
from django.conf import settings
from django.utils import timezone
import logging
import boto3
from botocore.exceptions import ClientError
from botocore.config import Config

logger = logging.getLogger(__name__)

try:
    from weasyprint import HTML, CSS
    from weasyprint.text.fonts import FontConfiguration
    WEASYPRINT_AVAILABLE = True
    logger.info("✅ WeasyPrint is available and ready for PDF generation")
except (ImportError, OSError) as e:
    WEASYPRINT_AVAILABLE = False
    logger.warning(f"WeasyPrint not available: {e}. PDF generation will be disabled.")


class S3Service:
    """Service for S3 operations"""
    
    def __init__(self):
        # Force region to ap-southeast-1 for testbucketadjoint bucket
        # This fixes the PermanentRedirect error
        bucket_name = settings.AWS_STORAGE_BUCKET_NAME or ''
        if bucket_name == 'testbucketadjoint':
            region = 'ap-southeast-1'
        else:
            region = settings.AWS_S3_REGION_NAME or 'ap-southeast-1'
        
        # Build correct endpoint URL for the region
        # Some older regions use s3-{region} format, newer ones use s3.{region}
        # Based on AWS documentation and actual bucket behavior
        if region in ['ap-southeast-1', 'ap-southeast-2', 'ap-northeast-1', 'ap-northeast-2', 
                      'sa-east-1', 'eu-west-1', 'eu-central-1']:
            endpoint_url = f"https://s3-{region}.amazonaws.com"
        else:
            # Standard format: s3.{region}.amazonaws.com (used by ap-south-1, us-east-1, etc.)
            endpoint_url = f"https://s3.{region}.amazonaws.com"
        
        # Configure boto3 with correct region and endpoint
        config = Config(
            region_name=region,
            retries={
                'max_attempts': 3,
                'mode': 'adaptive'
            }
        )
        
        self.s3_client = boto3.client(
            's3',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=region,
            endpoint_url=endpoint_url,
            config=config
        )
        self.bucket_name = settings.AWS_STORAGE_BUCKET_NAME
        self.custom_domain = settings.AWS_S3_CUSTOM_DOMAIN
        self.base_url = settings.INVOICE_BASE_URL
        self.region = region

    def generate_presigned_url(self, s3_key: str, expiration: int = 3600, method: str = 'put_object', content_type: str = None) -> str:
        """Generate presigned URL for upload or download"""
        try:
            if method == 'put_object':
                params = {'Bucket': self.bucket_name, 'Key': s3_key}
                if content_type:
                    params['ContentType'] = content_type
                url = self.s3_client.generate_presigned_url(
                    'put_object',
                    Params=params,
                    ExpiresIn=expiration
                )
            else:
                url = self.s3_client.generate_presigned_url(
                    'get_object',
                    Params={'Bucket': self.bucket_name, 'Key': s3_key},
                    ExpiresIn=expiration
                )
            return url
        except ClientError as e:
            logger.error(f"Error generating presigned URL: {e}")
            raise

    def upload_file(self, file_path: str, s3_key: str, content_type: str = 'application/pdf') -> bool:
        """Upload file to S3 with public-read ACL so direct URLs work"""
        try:
            self.s3_client.upload_file(
                file_path,
                self.bucket_name,
                s3_key,
                ExtraArgs={
                    'ContentType': content_type,
                    'ACL': 'public-read'  # Make file publicly accessible for direct S3 URLs
                }
            )
            logger.info(f"✅ File uploaded to S3: {s3_key} (public-read)")
            return True
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', '')
            if error_code == 'PermanentRedirect':
                # Retry with explicit endpoint URL for the correct region
                logger.warning(f"PermanentRedirect detected, retrying with correct endpoint...")
                try:
                    # Recreate client with explicit endpoint
                    if self.region in ['ap-southeast-1', 'ap-southeast-2', 'ap-northeast-1', 'ap-northeast-2', 
                                      'sa-east-1', 'eu-west-1', 'eu-central-1']:
                        endpoint_url = f"https://s3-{self.region}.amazonaws.com"
                    else:
                        endpoint_url = f"https://s3.{self.region}.amazonaws.com"
                    
                    s3_client_retry = boto3.client(
                        's3',
                        aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                        region_name=self.region,
                        endpoint_url=endpoint_url
                    )
                    s3_client_retry.upload_file(
                        file_path,
                        self.bucket_name,
                        s3_key,
                        ExtraArgs={
                            'ContentType': content_type,
                            'ACL': 'public-read'
                        }
                    )
                    logger.info(f"✅ File uploaded to S3 (retry): {s3_key} (public-read)")
                    return True
                except Exception as retry_error:
                    logger.error(f"Error uploading file to S3 (retry failed): {retry_error}")
                    return False
            else:
                logger.error(f"Error uploading file to S3: {e}")
                return False

    def upload_fileobj(self, file_obj, s3_key: str, content_type: str = 'application/pdf') -> bool:
        """Upload file object to S3 with public-read ACL so direct URLs work"""
        try:
            self.s3_client.upload_fileobj(
                file_obj,
                self.bucket_name,
                s3_key,
                ExtraArgs={
                    'ContentType': content_type,
                    'ACL': 'public-read'  # Make file publicly accessible for direct S3 URLs
                }
            )
            logger.info(f"✅ File object uploaded to S3: {s3_key} (public-read)")
            return True
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', '')
            if error_code == 'PermanentRedirect':
                # Retry with explicit endpoint URL for the correct region
                logger.warning(f"PermanentRedirect detected, retrying with correct endpoint...")
                try:
                    # Recreate client with explicit endpoint
                    if self.region in ['ap-southeast-1', 'ap-southeast-2', 'ap-northeast-1', 'ap-northeast-2', 
                                      'sa-east-1', 'eu-west-1', 'eu-central-1']:
                        endpoint_url = f"https://s3-{self.region}.amazonaws.com"
                    else:
                        endpoint_url = f"https://s3.{self.region}.amazonaws.com"
                    
                    s3_client_retry = boto3.client(
                        's3',
                        aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                        region_name=self.region,
                        endpoint_url=endpoint_url
                    )
                    # Reset file object position if it's a file-like object
                    if hasattr(file_obj, 'seek'):
                        file_obj.seek(0)
                    s3_client_retry.upload_fileobj(
                        file_obj,
                        self.bucket_name,
                        s3_key,
                        ExtraArgs={
                            'ContentType': content_type,
                            'ACL': 'public-read'
                        }
                    )
                    logger.info(f"✅ File object uploaded to S3 (retry): {s3_key} (public-read)")
                    return True
                except Exception as retry_error:
                    logger.error(f"Error uploading file object to S3 (retry failed): {retry_error}")
                    return False
            else:
                logger.error(f"Error uploading file object to S3: {e}")
                return False

    def get_masked_url(self, s3_key: str) -> str:
        """Generate direct S3 URL (without custom domain)"""
        # Use correct endpoint format for the region
        region = self.region or settings.AWS_S3_REGION_NAME or 'ap-southeast-1'
        # Some older regions use s3-{region} format, newer ones use s3.{region}
        if region in ['ap-southeast-1', 'ap-southeast-2', 'ap-northeast-1', 'ap-northeast-2', 
                      'sa-east-1', 'eu-west-1', 'eu-central-1']:
            endpoint = f"s3-{region}"
        else:
            endpoint = f"s3.{region}"
        return f"https://{self.bucket_name}.{endpoint}.amazonaws.com/{s3_key}"
    
    def get_direct_s3_url(self, s3_key: str) -> str:
        """Generate direct S3 URL for invoice access"""
        # Use correct endpoint format for the region
        region = self.region or settings.AWS_S3_REGION_NAME or 'ap-southeast-1'
        # Some older regions use s3-{region} format, newer ones use s3.{region}
        if region in ['ap-southeast-1', 'ap-southeast-2', 'ap-northeast-1', 'ap-northeast-2', 
                      'sa-east-1', 'eu-west-1', 'eu-central-1']:
            endpoint = f"s3-{region}"
        else:
            endpoint = f"s3.{region}"
        return f"https://{self.bucket_name}.{endpoint}.amazonaws.com/{s3_key}"

    def generate_asset_key(self, asset_type: str, filename: str) -> str:
        """Generate S3 key for asset"""
        ext = os.path.splitext(filename)[1]
        unique_id = str(uuid.uuid4())
        return f"assets/{asset_type}s/{unique_id}{ext}"

    def generate_invoice_key(self, invoice_id: str) -> str:
        """Generate S3 key for invoice PDF"""
        now = datetime.now()
        return f"invoices/{now.year}/{now.month:02d}/{invoice_id}.pdf"


class PDFGenerationService:
    # Compile regex patterns once for better performance
    _items_pattern = None
    _discount_pattern = None
    _uom_pattern = None
    
    @classmethod
    def _get_items_pattern(cls):
        if cls._items_pattern is None:
            import re
            cls._items_pattern = re.compile(r'{{#items}}(.*?){{/items}}', re.DOTALL)
        return cls._items_pattern
    
    @classmethod
    def _get_discount_pattern(cls):
        if cls._discount_pattern is None:
            import re
            cls._discount_pattern = re.compile(r'<th[^>]*>.*?[Dd]iscount.*?</th>', re.IGNORECASE)
        return cls._discount_pattern
    
    @classmethod
    def _get_uom_pattern(cls):
        if cls._uom_pattern is None:
            import re
            cls._uom_pattern = re.compile(r'<th[^>]*>.*?[Uu][Oo][Mm].*?</th>', re.IGNORECASE)
        return cls._uom_pattern
    """Service for PDF generation from HTML templates"""
    
    def __init__(self):
        self.s3_service = S3Service()
    
    def _get_currency_symbol(self, currency_code: str) -> str:
        """Get currency symbol for currency code"""
        currency_map = {
            'USD': '$',
            'EUR': '€',
            'GBP': '£',
            'JPY': '¥',
            'INR': '₹',
            'AUD': 'A$',
            'CAD': 'C$',
            'CHF': 'CHF',
            'CNY': '¥',
            'SGD': 'S$',
        }
        return currency_map.get(currency_code, '$')
    
    def _format_currency(self, amount: float, currency_code: str = 'USD') -> str:
        """Format amount with currency symbol"""
        symbol = self._get_currency_symbol(currency_code)
        # For JPY, typically no decimals
        if currency_code == 'JPY':
            return f"{symbol}{int(amount)}"
        return f"{symbol}{amount:.2f}"

    def render_template(self, template_html: str, template_css: str, data: Dict, template=None) -> str:
        """Render template with invoice data"""
        html_content = template_html
        
        # Use tax_type from invoice payload if provided, otherwise fall back to template's tax_type
        if 'tax_type' not in data or not data.get('tax_type'):
            if template and hasattr(template, 'tax_type'):
                data['tax_type'] = template.tax_type
            else:
                data['tax_type'] = 'GST'  # Default
        
        # Get currency code (default to USD)
        currency_code = data.get('currency', 'USD')
        currency_symbol = self._get_currency_symbol(currency_code)
        data['currency'] = currency_code
        data['currency_symbol'] = currency_symbol
        
        # Handle items list separately
        if 'items' in data and isinstance(data['items'], list):
            # Check if template has discount column by looking at table headers
            # Look for "Discount" in table header (th tags) to determine column count
            import re
            # Check the items section for table headers
            items_section_match = re.search(r'{{#items}}(.*?){{/items}}', html_content, re.DOTALL)
            if items_section_match:
                items_section = items_section_match.group(1)
                # Check if "Discount" appears in table headers
                has_discount_column = bool(re.search(r'<th[^>]*>.*?[Dd]iscount.*?</th>', items_section, re.IGNORECASE))
            else:
                # Default: check entire template for discount column
                has_discount_column = bool(re.search(r'<th[^>]*>.*?[Dd]iscount.*?</th>', html_content, re.IGNORECASE))
            
            # Check if template has UOM column by looking at table headers
            has_uom_column = bool(re.search(r'<th[^>]*>.*?[Uu][Oo][Mm].*?</th>', html_content, re.IGNORECASE))
            
            items_html = self._render_items_list(data['items'], currency_code, include_discount=has_discount_column, include_uom=has_uom_column)
            # Replace items section
            items_pattern = r'{{#items}}(.*?){{/items}}'
            html_content = re.sub(items_pattern, items_html, html_content, flags=re.DOTALL)
        
        # Calculate totals with discounts
        subtotal = 0
        total_discount = 0
        for item in data.get('items', []):
            quantity = float(item.get('quantity', 0) or 0)
            unit_price = float(item.get('unit_price', 0) or 0)
            discount = float(item.get('discount', 0) or 0)
            item_subtotal = quantity * unit_price
            item_total = max(0, item_subtotal - discount)
            subtotal += item_total
            total_discount += discount
        
        # Calculate tax based on calculation type (amount or percentage)
        tax_input = data.get('tax', 0) if isinstance(data.get('tax'), (int, float)) else 0
        tax_calculation_type = data.get('tax_calculation_type', 'amount')
        
        if tax_calculation_type == 'percentage':
            # Tax is a percentage, calculate from subtotal
            tax = subtotal * (tax_input / 100) if tax_input > 0 else 0
        else:
            # Tax is a fixed amount
            tax = tax_input
        
        total = subtotal + tax
        
        # Add calculated values to data (with currency formatting)
        data['subtotal'] = self._format_currency(subtotal, currency_code)
        data['subtotal_raw'] = f"{subtotal:.2f}"  # Keep raw value for templates that want it
        data['total_discount'] = self._format_currency(total_discount, currency_code)
        data['total_discount_raw'] = f"{total_discount:.2f}"
        # Format tax with tax_type label
        tax_type = data.get('tax_type', 'GST')
        tax_calculation_type = data.get('tax_calculation_type', 'amount')
        tax_input = data.get('tax', 0) if isinstance(data.get('tax'), (int, float)) else 0
        
        # Format tax display based on calculation type
        if tax_calculation_type == 'percentage':
            # Show percentage in display
            tax_display = f"{tax_type}: {tax_input}% ({self._format_currency(tax, currency_code)})" if tax_type != 'None' else f"{tax_input}% ({self._format_currency(tax, currency_code)})"
        else:
            # Show amount only
            tax_display = f"{tax_type}: {self._format_currency(tax, currency_code)}" if tax_type != 'None' else self._format_currency(tax, currency_code)
        
        data['tax'] = tax_display
        data['tax_raw'] = f"{tax:.2f}"
        data['tax_type'] = tax_type
        data['tax_calculation_type'] = tax_calculation_type
        data['total'] = self._format_currency(total, currency_code)
        data['total_raw'] = f"{total:.2f}"
        
        # Add date if not present
        if 'date' not in data:
            from datetime import datetime
            data['date'] = datetime.now().strftime('%Y-%m-%d')
        
        
        # CRITICAL: Remove hardcoded currency symbols from template before replacement
        # Templates might have ${{subtotal}} but {{subtotal}} already includes currency symbol
        # Pattern: ${{subtotal}}, ${{total}}, ${{tax}} etc.
        currency_symbols_pattern = r'\${{(subtotal|total|tax|total_discount)}}'
        html_content = re.sub(currency_symbols_pattern, r'{{\1}}', html_content)
        # Also handle other common currency symbols that might be hardcoded
        html_content = re.sub(r'[€£¥₹]\s*{{(subtotal|total|tax|total_discount)}}', r'{{\1}}', html_content)
        
        # Replace placeholders with actual data
        # Format: {{company.name}}, {{customer.email}}, etc.
        flattened_data = self._flatten_dict(data)
        
        # Optimize placeholder replacement - batch process for better performance
        replacements = {}
        for key, value in flattened_data.items():
            placeholder = f"{{{{{key}}}}}"
            # Convert value to string, handling None and preserving newlines
            if value is None:
                str_value = ''
            elif isinstance(value, str):
                # For URLs, use as-is
                if 'http' in value or 'https' in value:
                    str_value = value
                else:
                    # For multi-line addresses, preserve newlines by converting to <br> tags
                    str_value = value
                    if '\n' in str_value and not key.startswith('items['):
                        # Replace newlines with <br> for better HTML rendering
                        if '<' not in str_value and '>' not in str_value:
                            str_value = str_value.replace('\n', '<br>')
            else:
                str_value = str(value)
            
            replacements[placeholder] = str_value
        
        # Perform all replacements at once (faster than individual replaces)
        for placeholder, str_value in replacements.items():
            html_content = html_content.replace(placeholder, str_value)
        
        # Remove empty fields from HTML after placeholder replacement
        html_content = self._remove_empty_fields(html_content)
        
        # Remove hardcoded footers from templates (they will be replaced with dynamic footer)
        html_content = self._remove_hardcoded_footers(html_content)
        
        # Also handle logo in img tags if logo_url exists
        # Check if template has img tag but no src, and we have logo_url
        logo_url = data.get('logo_url') or data.get('company', {}).get('logo_url') or data.get('assets', {}).get('logo_url')
        if logo_url:
            import re
            logger.info(f"🔍 Processing logo URL: {logo_url[:100]}...")
            logger.info(f"🔍 Logo URL found in data: logo_url={bool(data.get('logo_url'))}, company.logo_url={bool(data.get('company', {}).get('logo_url'))}, assets.logo_url={bool(data.get('assets', {}).get('logo_url'))}")
            
            # Check if template contains logo placeholders before replacement
            has_logo_placeholder = '{{logo_url}}' in html_content or '{{company.logo_url}}' in html_content or '{{assets.logo_url}}' in html_content
            logger.info(f"🔍 Template contains logo placeholder: {has_logo_placeholder}")
            
            # First, replace {{logo_url}} placeholders in img src attributes (most common case)
            # Handle various quote styles and spacing
            patterns = [
                (r'<img([^>]*?)src\s*=\s*["\']?\s*{{logo_url}}\s*["\']?([^>]*?)>', f'<img\\1src="{logo_url}"\\2>'),
                (r'<img([^>]*?)src\s*=\s*["\']?\s*{{company\.logo_url}}\s*["\']?([^>]*?)>', f'<img\\1src="{logo_url}"\\2>'),
                (r'<img([^>]*?)src\s*=\s*["\']?\s*{{assets\.logo_url}}\s*["\']?([^>]*?)>', f'<img\\1src="{logo_url}"\\2>'),
            ]
            
            for pattern, replacement in patterns:
                matches_before = len(re.findall(pattern, html_content, flags=re.IGNORECASE))
                if matches_before > 0:
                    html_content = re.sub(pattern, replacement, html_content, flags=re.IGNORECASE)
                    logger.info(f"✅ Replaced {matches_before} logo placeholder(s) in img tags using pattern: {pattern[:50]}...")
            
            # Then replace any remaining {{logo_url}} placeholders (standalone, not in img tags)
            html_content = html_content.replace('{{logo_url}}', logo_url)
            html_content = html_content.replace('{{company.logo_url}}', logo_url)
            html_content = html_content.replace('{{assets.logo_url}}', logo_url)
            
            # Verify replacement worked
            if logo_url in html_content:
                logger.info(f"✅ Logo URL successfully inserted into HTML")
            else:
                logger.warning(f"⚠️ Logo URL not found in HTML after replacement. Attempting to inject...")
                # Only inject logo if no logo was found after replacement
                # Look for logo container divs and inject logo if img tag is missing
                logo_container_pattern = r'(<div[^>]*class\s*=\s*["\'][^"\']*logo[^"\']*["\'][^>]*>)([^<]*?)(</div>)'
                def inject_logo_once(match):
                    opening = match.group(1)
                    content = match.group(2)
                    closing = match.group(3)
                    # Only inject if no img tag exists in this container
                    if '<img' not in content.lower() and logo_url not in content:
                        logger.info(f"✅ Injecting logo into container")
                        return f'{opening}<img src="{logo_url}" alt="Company Logo" style="max-height: 80px; max-width: 200px; object-fit: contain;" />{content}{closing}'
                    return match.group(0)
                html_content = re.sub(logo_container_pattern, inject_logo_once, html_content, flags=re.IGNORECASE | re.DOTALL)
            
            logger.info(f"✅ Logo URL processed: {logo_url[:100]}...")
        else:
            # Hide logo section if no logo URL
            import re
            html_content = re.sub(
                r'<div[^>]*class\s*=\s*["\']logo-container[^"\']*["\'][^>]*>.*?</div>',
                '',
                html_content,
                flags=re.IGNORECASE | re.DOTALL
            )
            # Also hide img tags with empty src or {{logo_url}} that wasn't replaced
            html_content = re.sub(
                r'<img[^>]*src\s*=\s*["\']?{{(?:company\.)?logo_url}}["\']?[^>]*>',
                '',
                html_content,
                flags=re.IGNORECASE
            )
        
        # Handle signature similar to logo
        signature_url = data.get('signature_url') or data.get('company', {}).get('signature_url')
        if signature_url:
            import re
            # Replace {{signature_url}} or {{company.signature_url}} placeholders in img src
            html_content = re.sub(
                r'<img([^>]*?)src\s*=\s*["\']?{{(?:company\.)?signature_url}}["\']?([^>]*?)>',
                f'<img\\1src="{signature_url}"\\2>',
                html_content,
                flags=re.IGNORECASE
            )
            # Replace any remaining {{signature_url}} or {{company.signature_url}} placeholders
            html_content = html_content.replace('{{signature_url}}', signature_url)
            html_content = html_content.replace('{{company.signature_url}}', signature_url)
            
            # If template has signature section but no img tag, inject signature
            signature_section_patterns = [
                r'(<div[^>]*class\s*=\s*["\'][^"\']*signature[^"\']*["\'][^>]*>)(.*?)(</div>)',
                r'(<div[^>]*id\s*=\s*["\'][^"\']*signature[^"\']*["\'][^>]*>)(.*?)(</div>)',
            ]
            
            for pattern in signature_section_patterns:
                def inject_signature(match):
                    opening = match.group(1)
                    content = match.group(2)
                    closing = match.group(3)
                    # If no img tag in content, add one at the beginning
                    if '<img' not in content.lower():
                        return f'{opening}<img src="{signature_url}" alt="Signature" style="max-height: 60px; max-width: 200px;" />{content}{closing}'
                    return match.group(0)
                html_content = re.sub(pattern, inject_signature, html_content, flags=re.IGNORECASE | re.DOTALL)
        else:
            # Hide signature section if no signature URL
            import re
            html_content = re.sub(
                r'<div[^>]*class\s*=\s*["\']signature-section[^"\']*["\'][^>]*>.*?</div>',
                '',
                html_content,
                flags=re.IGNORECASE | re.DOTALL
            )
            html_content = re.sub(
                r'<div[^>]*class\s*=\s*["\']signature-container[^"\']*["\'][^>]*>.*?</div>',
                '',
                html_content,
                flags=re.IGNORECASE | re.DOTALL
            )
            # Also hide img tags with empty src or {{signature_url}} that wasn't replaced
            html_content = re.sub(
                r'<img[^>]*src\s*=\s*["\']?{{(?:company\.)?signature_url}}["\']?[^>]*>',
                '',
                html_content,
                flags=re.IGNORECASE
            )
        
        return html_content
    
    def _remove_empty_fields(self, html_content: str) -> str:
        """Remove HTML elements that contain only empty values or whitespace"""
        import re
        
        # Remove <p> tags that contain labels followed by empty values
        # Pattern: <p>Email: </p> or <p>Phone: </p> etc.
        html_content = re.sub(
            r'<p[^>]*>\s*(?:Email|Phone|Address|Notes|Invoice #|Date|Bill To|From|To)[^:]*:\s*</p>',
            '',
            html_content,
            flags=re.IGNORECASE
        )
        
        # Remove <p> tags that are empty or contain only whitespace
        html_content = re.sub(r'<p[^>]*>\s*</p>', '', html_content)
        
        # Remove lines with labels and empty values: <p><strong>Label:</strong> </p>
        html_content = re.sub(
            r'<p[^>]*>\s*<strong[^>]*>[^<]*:</strong>\s*</p>',
            '',
            html_content,
            flags=re.IGNORECASE
        )
        
        # Remove table rows that contain only empty cells
        html_content = re.sub(
            r'<tr[^>]*>\s*(?:<td[^>]*>\s*</td>\s*)+</tr>',
            '',
            html_content,
            flags=re.IGNORECASE
        )
        
        # Remove empty <h1>, <h2>, <h3> tags
        html_content = re.sub(r'<(h[1-6])[^>]*>\s*</\1>', '', html_content)
        
        # Remove notes section if notes are empty (more flexible pattern)
        html_content = re.sub(
            r'<div[^>]*class\s*=\s*["\'][^"\']*notes[^"\']*["\'][^>]*>.*?<h[1-6][^>]*>Notes[^<]*</h[1-6]>.*?<p[^>]*>\s*</p>.*?</div>',
            '',
            html_content,
            flags=re.IGNORECASE | re.DOTALL
        )
        
        # Remove customer email/phone/address lines if empty
        html_content = re.sub(
            r'<p[^>]*>\s*(?:Email|Phone|Address)[^:]*:\s*</p>',
            '',
            html_content,
            flags=re.IGNORECASE
        )
        
        # Remove empty <div> tags
        html_content = re.sub(r'<div[^>]*>\s*</div>', '', html_content)
        
        # Remove img tags with empty or missing src (but keep ones with actual URLs)
        # Only remove if src is empty, whitespace, or contains placeholder that wasn't replaced
        # This pattern matches img tags where src is empty or just whitespace
        html_content = re.sub(
            r'<img[^>]*src\s*=\s*["\']\s*["\'][^>]*>',
            '',
            html_content,
            flags=re.IGNORECASE
        )
        # Also remove img tags with {{placeholder}} that wasn't replaced
        html_content = re.sub(
            r'<img[^>]*src\s*=\s*["\']?{{[^}]+}}["\']?[^>]*>',
            '',
            html_content,
            flags=re.IGNORECASE
        )
        
        # Clean up multiple consecutive empty lines/whitespace
        html_content = re.sub(r'\n\s*\n\s*\n+', '\n\n', html_content)
        
        return html_content
    
    def _remove_hardcoded_footers(self, html_content: str) -> str:
        """
        Remove hardcoded footers from templates so they can be replaced with dynamic footer.
        Removes common footer patterns like:
        - <div class="footer">...</div>
        - <div class="footer-professional">...</div>
        - <div class="service-footer">...</div>
        - <div class="product-footer">...</div>
        - <div class="freelancer-footer">...</div>
        - <footer>...</footer>
        """
        import re
        
        # Patterns for common hardcoded footer classes
        footer_patterns = [
            r'<div[^>]*class\s*=\s*["\']footer[^"\']*["\'][^>]*>.*?</div>',
            r'<div[^>]*class\s*=\s*["\']footer-professional[^"\']*["\'][^>]*>.*?</div>',
            r'<div[^>]*class\s*=\s*["\']service-footer[^"\']*["\'][^>]*>.*?</div>',
            r'<div[^>]*class\s*=\s*["\']product-footer[^"\']*["\'][^>]*>.*?</div>',
            r'<div[^>]*class\s*=\s*["\']freelancer-footer[^"\']*["\'][^>]*>.*?</div>',
            r'<footer[^>]*>.*?</footer>',
        ]
        
        for pattern in footer_patterns:
            html_content = re.sub(pattern, '', html_content, flags=re.IGNORECASE | re.DOTALL)
        
        # Also remove any div with id="footer" or id containing "footer"
        html_content = re.sub(
            r'<div[^>]*id\s*=\s*["\'][^"\']*footer[^"\']*["\'][^>]*>.*?</div>',
            '',
            html_content,
            flags=re.IGNORECASE | re.DOTALL
        )
        
        return html_content
    
    def _render_items_list(self, items: list, currency_code: str = 'USD', include_discount: bool = True, include_uom: bool = False) -> str:
        """Render items list as HTML table rows"""
        rows = []
        for item in items:
            quantity = float(item.get('quantity', 0) or 0)
            unit_price = float(item.get('unit_price', 0) or 0)
            discount = float(item.get('discount', 0) or 0)
            uom = item.get('uom', '') or item.get('unit_of_measure', '') or ''
            item_subtotal = quantity * unit_price
            item_total = max(0, item_subtotal - discount)
            
            # Format quantity: show as integer if whole number, otherwise show 2 decimals
            if quantity == int(quantity):
                quantity_str = str(int(quantity))
            else:
                quantity_str = f"{quantity:.2f}"
            
            # Build row based on columns to include
            if include_discount and include_uom:
                # 6-column layout: Description, Quantity, UOM, Unit Price, Discount, Amount
                discount_str = self._format_currency(discount, currency_code) if discount > 0 else "-"
                row = f"""
                <tr>
                    <td>{item.get('description', '')}</td>
                    <td>{quantity_str}</td>
                    <td>{uom}</td>
                    <td>{self._format_currency(unit_price, currency_code)}</td>
                    <td>{discount_str}</td>
                    <td>{self._format_currency(item_total, currency_code)}</td>
                </tr>
            """
            elif include_discount:
                # 5-column layout: Description, Quantity, Unit Price, Discount, Amount
                discount_str = self._format_currency(discount, currency_code) if discount > 0 else "-"
                row = f"""
                <tr>
                    <td>{item.get('description', '')}</td>
                    <td>{quantity_str}</td>
                    <td>{self._format_currency(unit_price, currency_code)}</td>
                    <td>{discount_str}</td>
                    <td>{self._format_currency(item_total, currency_code)}</td>
                </tr>
            """
            elif include_uom:
                # 5-column layout: Description, Quantity, UOM, Unit Price, Amount
                row = f"""
                <tr>
                    <td>{item.get('description', '')}</td>
                    <td>{quantity_str}</td>
                    <td>{uom}</td>
                    <td>{self._format_currency(unit_price, currency_code)}</td>
                    <td>{self._format_currency(item_total, currency_code)}</td>
                </tr>
            """
            else:
                # 4-column layout: Description, Quantity, Rate, Amount (no discount, no UOM)
                row = f"""
                <tr>
                    <td>{item.get('description', '')}</td>
                    <td>{quantity_str}</td>
                    <td>{self._format_currency(unit_price, currency_code)}</td>
                    <td>{self._format_currency(item_total, currency_code)}</td>
                </tr>
            """
            rows.append(row)
        return ''.join(rows)

    def _flatten_dict(self, d: Dict, parent_key: str = '', sep: str = '.') -> Dict:
        """Flatten nested dictionary for template replacement"""
        items = []
        for k, v in d.items():
            new_key = f"{parent_key}{sep}{k}" if parent_key else k
            if isinstance(v, dict):
                items.extend(self._flatten_dict(v, new_key, sep=sep).items())
            elif isinstance(v, list):
                for i, item in enumerate(v):
                    if isinstance(item, dict):
                        items.extend(self._flatten_dict(item, f"{new_key}[{i}]", sep=sep).items())
                    else:
                        items.append((f"{new_key}[{i}]", item))
            else:
                items.append((new_key, v))
        return dict(items)

    def generate_footer_html(self, footer_config, invoice_id: str, backend_base_url: Optional[str] = None) -> str:
        """Generate footer HTML from footer config with logo and text support"""
        if not footer_config:
            return ""
        
        # Check if FOOTER_REDIRECT_URL is set in env - if so, use it directly (bypass tracking)
        footer_redirect_url = getattr(settings, 'FOOTER_REDIRECT_URL', None)
        if footer_redirect_url:
            # Use the redirect URL directly from environment variable
            redirect_url = footer_redirect_url
        else:
            # Fall back to footer config or tracking endpoint
            backend_url = backend_base_url or getattr(settings, 'BACKEND_BASE_URL', settings.INVOICE_BASE_URL)
            actual_redirect_url = footer_config.get_redirection_url()
            if actual_redirect_url:
                # Use tracking endpoint that will increment click counts and redirect
                redirect_url = f"{backend_url}/api/v1/invoices/{invoice_id}/redirect"
            else:
                # No redirect URL configured, don't make footer clickable
                redirect_url = None
        
        # Get footer logo/image URL if asset is provided (use new field or legacy field)
        footer_logo = ""
        logo_s3_key = footer_config.get_redirection_logo_s3_key()
        if logo_s3_key:
            try:
                s3_service = S3Service()
                # Use direct S3 URL (permanent, non-expiring) instead of presigned URL
                logo_url = s3_service.get_direct_s3_url(logo_s3_key)
                footer_logo = f'<img src="{logo_url}" alt="Footer Logo" style="max-height: 30px; height: auto; vertical-align: middle; margin-left: 8px;" />'
            except Exception as e:
                logger.warning(f"Failed to generate footer logo URL: {e}")
        
        # Build footer content
        footer_content = ""
        
        # If HTML is provided, use it (with logo appended if available)
        if footer_config.html:
            footer_content = footer_config.html.replace('{{redirect_url}}', redirect_url)
            # If logo exists and HTML doesn't already include it, append it
            if footer_logo and 'img' not in footer_config.html.lower():
                footer_content = footer_content + ' ' + footer_logo
        # If text is provided, show text first, then logo
        elif footer_config.text:
            # Check if text contains a clickable part (domain names will be automatically made clickable)
            # Make the domain/company name clickable
            text = footer_config.text
            if footer_logo:
                # If text contains a domain/company name, make it clickable
                # Pattern: Find domain names in text and make them clickable
                import re
                # Try to find domain-like patterns (e.g., "example.com", "example.io")
                domain_pattern = r'([A-Za-z0-9][A-Za-z0-9-]*[A-Za-z0-9]*\.(?:io|com|net|org|co|in|ai|app|dev|tech|xyz))'
                match = re.search(domain_pattern, text)
                if match:
                    domain = match.group(1)
                    # Replace domain with clickable link
                    clickable_domain = f'<a href="{redirect_url}" style="color: inherit; text-decoration: underline; font-weight: 600;">{domain}</a>'
                    text = text.replace(domain, clickable_domain)
                    footer_content = text + ' ' + footer_logo
                else:
                    # No domain found, make entire text clickable
                    footer_content = text + ' ' + footer_logo
            else:
                # No logo, check if we should make domain clickable
                import re
                domain_pattern = r'([A-Za-z0-9][A-Za-z0-9-]*[A-Za-z0-9]*\.(?:io|com|net|org|co|in|ai|app|dev|tech|xyz))'
                match = re.search(domain_pattern, text)
                if match:
                    domain = match.group(1)
                    clickable_domain = f'<a href="{redirect_url}" style="color: inherit; text-decoration: underline; font-weight: 600;">{domain}</a>'
                    footer_content = text.replace(domain, clickable_domain)
                else:
                    footer_content = text
        # If only logo is provided
        elif footer_logo:
            footer_content = footer_logo
        else:
            return ""
        
        # Wrap in clickable link if redirect_url is provided and content doesn't already have links
        if redirect_url:
            # If footer_content already contains an <a> tag, don't wrap the whole thing
            if '<a ' in footer_content:
                footer_html = f'<div class="invoice-footer">{footer_content}</div>'
            else:
                # Wrap entire content in clickable link
                footer_html = f'<div class="invoice-footer"><a href="{redirect_url}" style="display: inline-block; text-decoration: none; color: inherit; cursor: pointer;">{footer_content}</a></div>'
        else:
            footer_html = f'<div class="invoice-footer">{footer_content}</div>'
        
        return footer_html
    
    def generate_banner_html(self, banner_config, invoice_id: str, backend_base_url: Optional[str] = None) -> str:
        """Generate banner HTML from banner config"""
        if not banner_config:
            return ""
        
        backend_url = backend_base_url or getattr(settings, 'BACKEND_BASE_URL', settings.INVOICE_BASE_URL)
        redirect_url = banner_config.redirect_url or f"{backend_url}/api/v1/invoices/{invoice_id}/redirect"
        
        # Get banner image URL if asset is provided
        banner_image = ""
        if banner_config.banner_asset_s3_key:
            try:
                s3_service = S3Service()
                # Use direct S3 URL (permanent, non-expiring) instead of presigned URL
                banner_image_url = s3_service.get_direct_s3_url(banner_config.banner_asset_s3_key)
                banner_image = f'<img src="{banner_image_url}" alt="Banner" style="max-width: 100%; height: auto;" />'
            except Exception as e:
                logger.warning(f"Failed to generate banner image URL: {e}")
        
        # If text is provided
        if banner_config.text:
            banner_content = banner_config.text
        # Otherwise use HTML if provided
        elif banner_config.html:
            banner_content = banner_config.html
        else:
            banner_content = ""
        
        # Wrap in clickable link if redirect_url is provided
        if redirect_url and (banner_config.text or banner_config.html):
            banner_html = f'<div class="invoice-banner invoice-banner-{banner_config.position}"><a href="{redirect_url}" style="display: block; text-decoration: none; color: inherit;">{banner_image}{banner_content}</a></div>'
        else:
            banner_html = f'<div class="invoice-banner invoice-banner-{banner_config.position}">{banner_image}{banner_content}</div>'
        
        return banner_html

    def generate_pdf(self, html_content: str, css_content: str, invoice_id: str) -> Optional[str]:
        """Generate PDF from HTML and upload to S3"""
        if not WEASYPRINT_AVAILABLE:
            logger.error("WeasyPrint is not available. Please install system dependencies.")
            return None
        
        # Create temporary file path
        temp_pdf_path = f"/tmp/invoice_{invoice_id}.pdf"
        
        try:
            # Add multi-page CSS support
            multi_page_css = """
            @page {
                size: A4;
                margin: 20mm;
                @bottom-center {
                    content: element(footer);
                }
            }
            .invoice-footer {
                position: running(footer);
                text-align: center;
                font-size: 10px;
                color: #666;
                padding: 10px 0;
                border-top: 1px solid #ddd;
            }
            .invoice-footer a {
                display: inline-block;
                text-decoration: none;
                color: inherit;
                cursor: pointer;
            }
            .invoice-footer img {
                max-height: 30px;
                height: auto;
                vertical-align: middle;
                margin-left: 8px;
            }
            .invoice-banner {
                width: 100%;
                text-align: center;
                padding: 10px 0;
                margin-bottom: 20px;
            }
            .invoice-banner-top {
                margin-bottom: 20px;
            }
            .invoice-banner-bottom {
                margin-top: 20px;
            }
            """
            
            # Combine CSS
            full_css = css_content + multi_page_css
            
            # Generate PDF
            font_config = FontConfiguration()
            html = HTML(string=html_content)
            css = CSS(string=full_css)
            html.write_pdf(temp_pdf_path, stylesheets=[css], font_config=font_config)
            
            # Upload to S3
            s3_key = self.s3_service.generate_invoice_key(invoice_id)
            success = self.s3_service.upload_file(temp_pdf_path, s3_key, 'application/pdf')
            
            if success:
                return s3_key
            return None
        except Exception as e:
            logger.error(f"Error generating PDF: {e}")
            return None
        finally:
            # Always clean up temp file, whether upload succeeded or failed
            try:
                if os.path.exists(temp_pdf_path):
                    os.remove(temp_pdf_path)
                    logger.info(f"Cleaned up temporary file: {temp_pdf_path}")
            except Exception as e:
                logger.warning(f"Failed to remove temporary file {temp_pdf_path}: {e}")


class EmailService:
    """Service for sending emails via SMTP"""
    
    def __init__(self):
        self.from_email = settings.EMAIL_FROM
        self.smtp_enabled = settings.EMAIL_USE_SMTP

    def send_invoice_email(self, to_email: str, subject: str, message: str, invoice_url: str, invoice_id: str = None, request=None) -> bool:
        """Send invoice via email using SMTP with HTML support"""
        if not self.smtp_enabled:
            logger.warning("SMTP email not enabled")
            return False
        
        try:
            from django.core.mail import EmailMultiAlternatives
            from django.conf import settings
            
            # Convert newlines to HTML breaks
            html_message = message.replace('\n', '<br>')
            
            # Make domain names in message clickable with tracking URL if invoice_id is provided
            if invoice_id:
                # Build tracking URL using request if available, otherwise use INVOICE_BASE_URL
                if request:
                    # Use request to build absolute URI for the tracking endpoint
                    # Get the base URL from the request
                    base_url = request.build_absolute_uri('/').rstrip('/')
                    tracking_url = f"{base_url}/api/v1/invoices/{invoice_id}/track_email_link/"
                else:
                    # Fallback to backend base URL
                    backend_url = getattr(settings, 'BACKEND_BASE_URL', settings.INVOICE_BASE_URL)
                    tracking_url = f"{backend_url}/api/v1/invoices/{invoice_id}/track_email_link/"
                
                logger.info(f"Email tracking URL: {tracking_url}")
                logger.info(f"Original HTML message: {html_message[:200]}...")
                
                import re
                # Pattern to match domain names (case insensitive, can be at word boundaries)
                # Try multiple patterns to ensure we catch it
                patterns = [
                    r'\bThriwin\.io\b',  # Word boundary
                    r'Thriwin\.io',      # Without word boundary (in case it's part of a sentence)
                ]
                
                for pattern in patterns:
                    if re.search(pattern, html_message, flags=re.IGNORECASE):
                        html_message = re.sub(
                            pattern,
                            f'<a href="{tracking_url}" target="_blank" style="color: #007bff; text-decoration: underline;">Thriwin.io</a>',
                            html_message,
                            flags=re.IGNORECASE
                        )
                        logger.info(f"Replaced Thriwin.io with tracking link using pattern: {pattern}")
                        break
                
                logger.info(f"HTML message after link replacement: {html_message[:200]}...")
                
                # Verify the link was created
                if tracking_url not in html_message:
                    logger.warning(f"WARNING: Tracking URL not found in HTML message! URL: {tracking_url}")
                else:
                    logger.info("✓ Tracking URL successfully added to HTML message")
            
            # Create HTML email content with clickable invoice link
            html_content = f"""
            <html>
            <body>
                <p>{html_message}</p>
                <p><a href="{invoice_url}" style="color: #007bff; text-decoration: none;">View Invoice</a></p>
            </body>
            </html>
            """
            
            # Plain text version for email clients that don't support HTML
            import re
            # Strip HTML tags from message for plain text version
            text_message = re.sub(r'<[^>]+>', '', message)
            text_content = f"{text_message}\n\nView Invoice: {invoice_url}"
            
            email = EmailMultiAlternatives(
                subject=subject,
                body=text_content,
                from_email=self.from_email,
                to=[to_email],
            )
            email.attach_alternative(html_content, "text/html")
            email.send(fail_silently=False)
            
            logger.info(f"Email sent successfully to {to_email}")
            return True
        except Exception as e:
            logger.error(f"Error sending email: {e}")
            return False

