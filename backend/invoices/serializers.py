"""
Serializers for invoice API
"""
from rest_framework import serializers
from .models import Template, FooterConfig, BannerConfig, Asset, Invoice


class TemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Template
        fields = ['id', 'name', 'description', 'is_active', 'created_at']


class TemplateDetailSerializer(serializers.ModelSerializer):
    """Serializer for template with HTML and CSS (for editing)"""
    class Meta:
        model = Template
        fields = ['id', 'name', 'description', 'html_template', 'css', 'tax_type', 'is_active', 'created_at']


class FooterConfigSerializer(serializers.ModelSerializer):
    redirection_logo_url = serializers.SerializerMethodField()
    watermark_url = serializers.SerializerMethodField()
    
    class Meta:
        model = FooterConfig
        fields = [
            'id', 'name', 'text', 'html', 
            'redirection_url', 'redirection_logo_s3_key', 'watermark_s3_key',
            'redirection_logo_url', 'watermark_url',  # Computed URL fields
            'product_tag', 'click_count', 'created_at'
        ]
    
    def get_redirection_logo_url(self, obj):
        """Get the direct S3 URL for redirection logo"""
        return obj.get_redirection_logo_url()
    
    def get_watermark_url(self, obj):
        """Get the direct S3 URL for watermark"""
        return obj.get_watermark_url()


class BannerConfigSerializer(serializers.ModelSerializer):
    class Meta:
        model = BannerConfig
        fields = ['id', 'name', 'text', 'html', 'redirect_url', 'banner_asset_s3_key', 'position', 'product_tag', 'created_at']


class AssetSerializer(serializers.ModelSerializer):
    class Meta:
        model = Asset
        fields = ['id', 's3_key', 'type', 'content_type', 'uploaded_at']


class InvoiceSerializer(serializers.ModelSerializer):
    template_name = serializers.CharField(source='template.name', read_only=True)
    pdf_path = serializers.CharField(read_only=True)  # Include pdf_path for frontend
    
    class Meta:
        model = Invoice
        fields = [
            'id', 'template', 'template_name', 'masked_url',
            'invoice_url', 'pdf_path', 'logo_url', 'signature_url', 'banner_url', 'footer_url',
            'created_at', 'expires_at', 'share_count', 'redirect_count'
        ]
        read_only_fields = ['id', 'created_at', 'share_count', 'redirect_count', 'pdf_path']


class InvoiceGenerateSerializer(serializers.Serializer):
    template_id = serializers.UUIDField(required=True)
    invoice_payload = serializers.DictField(required=True)
    assets = serializers.DictField(required=False, allow_null=True, default=dict)
    expire_in_days = serializers.IntegerField(default=365, min_value=1, max_value=3650, required=False)
    
    def validate_invoice_payload(self, value):
        """Validate invoice payload structure and field types"""
        errors = {}
        
        # Validate company information if provided
        if 'company' in value:
            company = value['company']
            if not isinstance(company, dict):
                errors['company'] = 'Company must be a dictionary'
            else:
                company_errors = {}
                if 'name' in company and not isinstance(company['name'], str):
                    company_errors['name'] = 'Company name must be a string'
                if 'email' in company and company['email']:
                    email = company['email']
                    if not isinstance(email, str):
                        company_errors['email'] = 'Company email must be a string'
                    elif '@' not in email:
                        company_errors['email'] = 'Company email must be a valid email address'
                if 'phone' in company and company['phone'] and not isinstance(company['phone'], str):
                    company_errors['phone'] = 'Company phone must be a string'
                if 'address' in company and company['address'] and not isinstance(company['address'], str):
                    company_errors['address'] = 'Company address must be a string'
                if company_errors:
                    errors['company'] = company_errors
        
        # Validate customer information if provided
        if 'customer' in value:
            customer = value['customer']
            if not isinstance(customer, dict):
                errors['customer'] = 'Customer must be a dictionary'
            else:
                customer_errors = {}
                if 'name' in customer and customer['name'] and not isinstance(customer['name'], str):
                    customer_errors['name'] = 'Customer name must be a string'
                if 'email' in customer and customer['email']:
                    email = customer['email']
                    if not isinstance(email, str):
                        customer_errors['email'] = 'Customer email must be a string'
                    elif '@' not in email:
                        customer_errors['email'] = 'Customer email must be a valid email address'
                if 'address' in customer and customer['address'] and not isinstance(customer['address'], str):
                    customer_errors['address'] = 'Customer address must be a string'
                if customer_errors:
                    errors['customer'] = customer_errors
        
        # Validate date if provided
        if 'date' in value and value['date']:
            if not isinstance(value['date'], str):
                errors['date'] = 'Date must be a string'
        
        # Validate currency if provided
        if 'currency' in value and value['currency']:
            if not isinstance(value['currency'], str):
                errors['currency'] = 'Currency must be a string'
            elif len(value['currency']) > 10:
                errors['currency'] = 'Currency code must be 10 characters or less'
        
        # Validate notes if provided
        if 'notes' in value and value['notes']:
            if not isinstance(value['notes'], str):
                errors['notes'] = 'Notes must be a string'
        
        # Validate items
        if 'items' in value and isinstance(value['items'], list):
            for idx, item in enumerate(value['items']):
                item_errors = {}
                
                # Validate description (should be string)
                if 'description' in item:
                    if not isinstance(item['description'], str):
                        item_errors['description'] = 'Description must be a string'
                
                # Validate UOM (should be string if provided)
                if 'uom' in item and item['uom']:
                    if not isinstance(item['uom'], str):
                        item_errors['uom'] = 'UOM must be a string'
                if 'unit_of_measure' in item and item['unit_of_measure']:
                    if not isinstance(item['unit_of_measure'], str):
                        item_errors['unit_of_measure'] = 'Unit of measure must be a string'
                
                # Validate quantity (should be float >= 0)
                if 'quantity' in item:
                    try:
                        qty = float(item['quantity'])
                        if qty < 0:
                            item_errors['quantity'] = 'Quantity must be >= 0'
                        item['quantity'] = qty  # Normalize to float (allows decimals)
                    except (ValueError, TypeError):
                        item_errors['quantity'] = 'Quantity must be a number'
                
                # Validate unit_price (should be number >= 0)
                if 'unit_price' in item:
                    try:
                        price = float(item['unit_price'])
                        if price < 0:
                            item_errors['unit_price'] = 'Unit price must be >= 0'
                        item['unit_price'] = price  # Normalize to float
                    except (ValueError, TypeError):
                        item_errors['unit_price'] = 'Unit price must be a number'
                
                # Validate discount (should be number >= 0)
                # First, normalize quantity and unit_price to ensure we have correct values for comparison
                qty = 0.0
                price = 0.0
                if 'quantity' in item:
                    try:
                        qty = float(item.get('quantity', 0) or 0)
                    except (ValueError, TypeError):
                        qty = 0.0
                if 'unit_price' in item:
                    try:
                        price = float(item.get('unit_price', 0) or 0)
                    except (ValueError, TypeError):
                        price = 0.0
                
                if 'discount' in item:
                    try:
                        discount = float(item.get('discount', 0) or 0)
                        if discount < 0:
                            item_errors['discount'] = 'Discount must be >= 0'
                        # Validate discount doesn't exceed item subtotal
                        item_subtotal = qty * price
                        if discount > item_subtotal:
                            item_errors['discount'] = f'Discount (${discount:.2f}) cannot exceed item subtotal (${item_subtotal:.2f})'
                        item['discount'] = discount  # Normalize to float
                    except (ValueError, TypeError):
                        item_errors['discount'] = 'Discount must be a number'
                else:
                    item['discount'] = 0.0  # Default discount
                
                if item_errors:
                    errors[f'items[{idx}]'] = item_errors
        
        # Validate tax (should be number >= 0)
        if 'tax' in value:
            try:
                tax = float(value['tax'])
                if tax < 0:
                    errors['tax'] = 'Tax must be >= 0'
                value['tax'] = tax  # Normalize to float
            except (ValueError, TypeError):
                errors['tax'] = 'Tax must be a number'
        
        # Validate tax_type if provided (allow any string value for custom tax types)
        if 'tax_type' in value and value['tax_type']:
            if not isinstance(value['tax_type'], str):
                errors['tax_type'] = 'Tax type must be a string'
            elif len(value['tax_type']) > 50:
                errors['tax_type'] = 'Tax type must be 50 characters or less'
        
        # Validate tax_calculation_type if provided
        if 'tax_calculation_type' in value and value['tax_calculation_type']:
            valid_calc_types = ['amount', 'percentage']
            if value['tax_calculation_type'] not in valid_calc_types:
                errors['tax_calculation_type'] = f'Tax calculation type must be one of: {", ".join(valid_calc_types)}'
        
        # Validate tax percentage range if percentage type
        if 'tax_calculation_type' in value and value.get('tax_calculation_type') == 'percentage':
            if 'tax' in value:
                try:
                    tax_pct = float(value['tax'])
                    if tax_pct < 0 or tax_pct > 100:
                        errors['tax'] = 'Tax percentage must be between 0 and 100'
                except (ValueError, TypeError):
                    pass  # Already validated above
        
        if errors:
            raise serializers.ValidationError(errors)
        
        return value
    
    def validate_assets(self, value):
        """Validate assets dictionary structure and values"""
        if not value:
            return value
        
        if not isinstance(value, dict):
            raise serializers.ValidationError('Assets must be a dictionary')
        
        errors = {}
        
        # Validate logo_key if provided
        if 'logo_key' in value:
            logo_key = value.get('logo_key')
            if logo_key:
                if not isinstance(logo_key, str):
                    errors['logo_key'] = 'Logo key must be a string'
                elif not logo_key.startswith('assets/logos/'):
                    errors['logo_key'] = 'Logo key must start with "assets/logos/"'
                elif len(logo_key) > 500:
                    errors['logo_key'] = 'Logo key must be 500 characters or less'
                else:
                    # Verify asset exists in database
                    from .models import Asset
                    try:
                        asset = Asset.objects.get(s3_key=logo_key, type='logo')
                    except Asset.DoesNotExist:
                        errors['logo_key'] = f'Logo asset not found: {logo_key}. Please upload the logo first.'
        
        # Validate signature_key if provided
        if 'signature_key' in value:
            signature_key = value.get('signature_key')
            if signature_key:
                if not isinstance(signature_key, str):
                    errors['signature_key'] = 'Signature key must be a string'
                elif not signature_key.startswith('assets/signatures/'):
                    errors['signature_key'] = 'Signature key must start with "assets/signatures/"'
                elif len(signature_key) > 500:
                    errors['signature_key'] = 'Signature key must be 500 characters or less'
                else:
                    # Verify asset exists in database
                    from .models import Asset
                    try:
                        asset = Asset.objects.get(s3_key=signature_key, type='signature')
                    except Asset.DoesNotExist:
                        errors['signature_key'] = f'Signature asset not found: {signature_key}. Please upload the signature first.'
        
        # Validate watermark_key if provided
        if 'watermark_key' in value:
            watermark_key = value.get('watermark_key')
            if watermark_key:
                if not isinstance(watermark_key, str):
                    errors['watermark_key'] = 'Watermark key must be a string'
                elif not watermark_key.startswith('assets/watermarks/'):
                    errors['watermark_key'] = 'Watermark key must start with "assets/watermarks/"'
                elif len(watermark_key) > 500:
                    errors['watermark_key'] = 'Watermark key must be 500 characters or less'
                else:
                    # Verify asset exists in database
                    from .models import Asset
                    try:
                        asset = Asset.objects.get(s3_key=watermark_key, type='watermark')
                    except Asset.DoesNotExist:
                        errors['watermark_key'] = f'Watermark asset not found: {watermark_key}. Please upload the watermark first.'
        
        # Validate that only allowed keys are present
        allowed_keys = {'logo_key', 'signature_key', 'watermark_key'}
        for key in value.keys():
            if key not in allowed_keys:
                errors[key] = f'Invalid asset key: {key}. Allowed keys: {", ".join(allowed_keys)}'
        
        if errors:
            raise serializers.ValidationError(errors)
        
        return value


class AssetPresignSerializer(serializers.Serializer):
    filename = serializers.CharField()
    content_type = serializers.CharField()
    purpose = serializers.ChoiceField(choices=['logo', 'signature', 'watermark'])


class ShareEmailSerializer(serializers.Serializer):
    to = serializers.EmailField()
    subject = serializers.CharField(max_length=200)
    message = serializers.CharField(max_length=1000)

