"""
Admin configuration for invoices app
"""
from django.contrib import admin
from django.utils.html import format_html
from .models import Template, FooterConfig, FooterClick, Asset, Invoice, InvoiceShareEvent


@admin.register(Template)
class TemplateAdmin(admin.ModelAdmin):
    list_display = ['name', 'tax_type', 'is_active', 'created_at']
    list_filter = ['is_active', 'tax_type', 'created_at']
    search_fields = ['name', 'description']


@admin.register(FooterConfig)
class FooterConfigAdmin(admin.ModelAdmin):
    list_display = ['name', 'text', 'product_tag', 'redirection_url', 'has_logo', 'click_count', 'created_at']
    list_filter = ['created_at', 'product_tag']
    search_fields = ['name', 'product_tag', 'text']
    readonly_fields = ['id', 'created_at', 'updated_at', 'redirection_logo_url', 'watermark_url', 'click_count']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'name', 'product_tag', 'created_at', 'updated_at'),
            'description': 'Product tag: Leave empty for default footer (applies to all invoices)'
        }),
        ('Footer Content', {
            'fields': ('text', 'html'),
            'description': 'Footer text (domain names will be automatically made clickable)'
        }),
        ('Redirection', {
            'fields': ('redirection_url', 'click_count'),
            'description': 'URL to redirect when footer is clicked. Click count tracks total clicks on this footer.'
        }),
        ('Logo & Watermark', {
            'fields': ('redirection_logo_s3_key', 'redirection_logo_url', 'watermark_s3_key', 'watermark_url'),
            'description': 'S3 keys for logo and watermark. URLs are computed automatically from S3 keys.'
        }),
    )
    
    def has_logo(self, obj):
        return bool(obj.get_redirection_logo_s3_key())
    has_logo.boolean = True
    has_logo.short_description = 'Has Logo'
    
    def redirection_logo_url(self, obj):
        """Display the computed logo URL"""
        url = obj.get_redirection_logo_url()
        if url:
            return format_html('<a href="{}" target="_blank">{}</a>', url, url)
        return '-'
    redirection_logo_url.short_description = 'Logo URL'
    
    def watermark_url(self, obj):
        """Display the computed watermark URL"""
        url = obj.get_watermark_url()
        if url:
            return format_html('<a href="{}" target="_blank">{}</a>', url, url)
        return '-'
    watermark_url.short_description = 'Watermark URL'


@admin.register(FooterClick)
class FooterClickAdmin(admin.ModelAdmin):
    list_display = ['footer_config', 'invoice', 'clicked_date', 'clicked_at', 'country', 'region', 'city', 'ip_address']
    list_filter = ['clicked_date', 'country', 'region', 'footer_config', 'year', 'month']
    search_fields = ['footer_config__name', 'invoice__invoice_number', 'country', 'region', 'city', 'ip_address']
    readonly_fields = ['id', 'clicked_at', 'clicked_date', 'year', 'month']
    date_hierarchy = 'clicked_date'
    
    fieldsets = (
        ('Click Information', {
            'fields': ('id', 'footer_config', 'invoice', 'clicked_at', 'clicked_date', 'year', 'month'),
        }),
        ('Geography', {
            'fields': ('ip_address', 'country', 'region', 'city'),
        }),
    )
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('footer_config', 'invoice')


@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = ['type', 's3_key', 'uploaded_at']
    list_filter = ['type', 'uploaded_at']
    search_fields = ['s3_key']


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ['id', 'template', 'created_at', 'expires_at', 'share_count', 'email_stats', 'has_pdf', 'has_assets']
    list_filter = ['created_at', 'expires_at']
    search_fields = ['id']
    readonly_fields = ['id', 'created_at', 'share_count', 'redirect_count', 'email_stats', 'invoice_url', 'logo_url', 'signature_url', 'banner_url', 'footer_url']
    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'template', 'created_at', 'expires_at')
        }),
        ('URLs', {
            'fields': ('invoice_url', 'masked_url', 'logo_url', 'signature_url', 'banner_url', 'footer_url'),
            'description': 'Direct S3 URLs for invoice PDF and assets'
        }),
        ('S3 Paths', {
            'fields': ('pdf_path', 'html_path'),
        }),
        ('Configurations', {
            'fields': ('footer_config', 'banner_config'),
        }),
        ('Statistics', {
            'fields': ('share_count', 'redirect_count', 'email_stats'),
            'description': 'Share count: Total shares. Redirect count: Total redirects. Email stats: Email sends and link clicks.'
        }),
        ('Metadata', {
            'fields': ('metadata',),
            'classes': ('collapse',)
        }),
    )
    
    def has_pdf(self, obj):
        return bool(obj.invoice_url and 's3.amazonaws.com' in obj.invoice_url)
    has_pdf.boolean = True
    has_pdf.short_description = 'Has PDF'
    
    def has_assets(self, obj):
        return bool(obj.logo_url or obj.signature_url or obj.banner_url or obj.footer_url)
    has_assets.boolean = True
    has_assets.short_description = 'Has Assets'
    
    def email_stats(self, obj):
        """Display email statistics"""
        stats = obj.get_email_statistics()
        return format_html(
            '<strong>Emails Sent:</strong> {}<br>'
            '<strong>Link Clicks:</strong> {}<br>'
            '<strong>Click Rate:</strong> {:.1f}%',
            stats['emails_sent'],
            stats['email_link_clicks'],
            stats['email_click_rate']
        )
    email_stats.short_description = 'Email Statistics'


@admin.register(InvoiceShareEvent)
class InvoiceShareEventAdmin(admin.ModelAdmin):
    list_display = ['invoice', 'share_type', 'shared_date', 'shared_at', 'country', 'region', 'city', 'recipient_email', 'ip_address']
    list_filter = ['share_type', 'shared_date', 'country', 'region', 'year', 'month']
    search_fields = ['invoice__id', 'recipient_email', 'country', 'region', 'city', 'ip_address']
    readonly_fields = ['id', 'shared_at', 'shared_date', 'year', 'month']
    date_hierarchy = 'shared_date'
    
    fieldsets = (
        ('Share Information', {
            'fields': ('id', 'invoice', 'share_type', 'shared_at', 'shared_date', 'year', 'month', 'recipient_email'),
        }),
        ('Geography', {
            'fields': ('ip_address', 'country', 'region', 'city'),
        }),
    )
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('invoice')

