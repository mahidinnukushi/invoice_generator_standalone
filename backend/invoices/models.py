"""
Invoice generator models
"""
import uuid
from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator


class Template(models.Model):
    """Invoice template"""
    # TAX_TYPES kept for admin interface suggestions, but field allows any value
    TAX_TYPES = [
        ('GST', 'GST'),
        ('VAT', 'VAT'),
        ('Sales Tax', 'Sales Tax'),
        ('Service Tax', 'Service Tax'),
        ('None', 'None'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    html_template = models.TextField(help_text="HTML template with placeholder tokens")
    css = models.TextField(help_text="CSS styles for the template")
    tax_type = models.CharField(max_length=50, default='GST', help_text="Type of tax to display (e.g., GST, VAT, Sales Tax, or custom)")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class FooterConfig(models.Model):
    """Invoice footer configuration with redirection logo, URL, and watermark"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    text = models.TextField(blank=True, help_text="Footer text that will be clickable as hyperlink")
    html = models.TextField(blank=True, help_text="Footer HTML content (alternative to text)")
    redirection_url = models.URLField(blank=True, null=True, help_text="URL to redirect when footer logo/text is clicked")
    redirection_logo_s3_key = models.CharField(max_length=500, blank=True, null=True, help_text="S3 key for the redirection logo (appears in footer)")
    watermark_s3_key = models.CharField(max_length=500, blank=True, null=True, help_text="S3 key for watermark image")
    product_tag = models.CharField(max_length=100, blank=True, null=True, help_text="Optional product tag for mapping. If null, this is the default footer config.")
    click_count = models.IntegerField(default=0, validators=[MinValueValidator(0)], help_text="Total number of clicks on footer redirect URL/logo")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Invoice Footer Config"
        verbose_name_plural = "Invoice Footer Configs"

    def __str__(self):
        return self.name
    
    def get_redirection_url(self):
        """Get redirection URL"""
        return self.redirection_url
    
    def get_redirection_logo_s3_key(self):
        """Get redirection logo S3 key"""
        return self.redirection_logo_s3_key
    
    def get_redirection_logo_url(self):
        """Get direct S3 URL for redirection logo"""
        from .services import S3Service
        logo_s3_key = self.get_redirection_logo_s3_key()
        if logo_s3_key:
            try:
                s3_service = S3Service()
                return s3_service.get_direct_s3_url(logo_s3_key)
            except Exception:
                return None
        return None
    
    def get_watermark_url(self):
        """Get direct S3 URL for watermark image"""
        from .services import S3Service
        watermark_s3_key = self.watermark_s3_key
        if watermark_s3_key:
            try:
                s3_service = S3Service()
                return s3_service.get_direct_s3_url(watermark_s3_key)
            except Exception:
                return None
        return None
    
    def get_clicks_by_date(self, start_date=None, end_date=None, date=None):
        """Get click statistics by date range or specific date"""
        from django.db.models import Count
        clicks = self.clicks.all()
        
        if date:
            clicks = clicks.filter(clicked_date=date)
        elif start_date and end_date:
            clicks = clicks.filter(clicked_date__gte=start_date, clicked_date__lte=end_date)
        elif start_date:
            clicks = clicks.filter(clicked_date__gte=start_date)
        elif end_date:
            clicks = clicks.filter(clicked_date__lte=end_date)
        
        return clicks.count()
    
    def get_clicks_by_month_year(self, year=None, month=None):
        """Get click statistics by month and year"""
        from django.db.models import Count
        clicks = self.clicks.all()
        
        if year:
            clicks = clicks.filter(year=year)
        if month:
            clicks = clicks.filter(month=month)
        
        return clicks.count()
    
    def get_clicks_by_geography(self, country=None, region=None):
        """Get click statistics by geography"""
        from django.db.models import Count
        clicks = self.clicks.all()
        
        if country:
            clicks = clicks.filter(country=country)
        if region:
            clicks = clicks.filter(region=region)
        
        return clicks.count()
    
    def get_click_statistics(self, start_date=None, end_date=None):
        """Get comprehensive click statistics with date filtering"""
        from django.db.models import Count
        from django.db.models.functions import TruncDate
        
        clicks = self.clicks.all()
        if start_date:
            clicks = clicks.filter(clicked_date__gte=start_date)
        if end_date:
            clicks = clicks.filter(clicked_date__lte=end_date)
        
        stats = {
            'total_clicks': clicks.count(),
            'by_date': {},
            'by_month_year': {},
            'by_country': {},
            'by_region': {},
        }
        
        # Group by date
        by_date = clicks.values('clicked_date').annotate(count=Count('id')).order_by('-clicked_date')
        for item in by_date:
            date_str = item['clicked_date'].strftime('%Y-%m-%d')
            stats['by_date'][date_str] = item['count']
        
        # Group by month and year
        monthly = clicks.values('year', 'month').annotate(count=Count('id')).order_by('-year', '-month')
        for item in monthly:
            key = f"{item['year']}-{item['month']:02d}"
            stats['by_month_year'][key] = item['count']
        
        # Group by country
        by_country = clicks.values('country').annotate(count=Count('id')).order_by('-count')
        for item in by_country:
            if item['country']:
                stats['by_country'][item['country']] = item['count']
        
        # Group by region
        by_region = clicks.values('region').annotate(count=Count('id')).order_by('-count')
        for item in by_region:
            if item['region']:
                stats['by_region'][item['region']] = item['count']
        
        return stats


class FooterClick(models.Model):
    """Track individual footer clicks with timestamp, date, month, year, and geography"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    footer_config = models.ForeignKey(FooterConfig, on_delete=models.CASCADE, related_name='clicks', help_text="Footer config that was clicked")
    invoice = models.ForeignKey('Invoice', on_delete=models.CASCADE, related_name='footer_clicks', null=True, blank=True, help_text="Invoice where click occurred")
    clicked_at = models.DateTimeField(auto_now_add=True, help_text="Timestamp when footer was clicked")
    clicked_date = models.DateField(help_text="Date of the click (YYYY-MM-DD)")
    year = models.IntegerField(help_text="Year of the click")
    month = models.IntegerField(help_text="Month of the click (1-12)")
    # Geography fields
    ip_address = models.GenericIPAddressField(null=True, blank=True, help_text="IP address of the clicker")
    country = models.CharField(max_length=100, blank=True, null=True, help_text="Country code or name")
    region = models.CharField(max_length=100, blank=True, null=True, help_text="Region/State")
    city = models.CharField(max_length=100, blank=True, null=True, help_text="City")
    
    class Meta:
        ordering = ['-clicked_at']
        indexes = [
            models.Index(fields=['footer_config', 'clicked_date']),
            models.Index(fields=['footer_config', 'year', 'month']),
            models.Index(fields=['clicked_date']),
            models.Index(fields=['year', 'month']),
            models.Index(fields=['country']),
            models.Index(fields=['clicked_at']),
        ]
        verbose_name = "Footer Click"
        verbose_name_plural = "Footer Clicks"
    
    def __str__(self):
        return f"{self.footer_config.name} - {self.clicked_date} - {self.country or 'Unknown'}"


class BannerConfig(models.Model):
    """Banner configuration for invoices"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    text = models.TextField(blank=True, help_text="Banner text")
    html = models.TextField(blank=True, help_text="Banner HTML content (alternative to text)")
    redirect_url = models.URLField(blank=True, null=True, help_text="URL to redirect when banner is clicked")
    banner_asset_s3_key = models.CharField(max_length=500, blank=True, null=True, help_text="S3 key for banner image")
    position = models.CharField(
        max_length=20,
        choices=[('top', 'Top'), ('bottom', 'Bottom')],
        default='top',
        help_text="Banner position"
    )
    product_tag = models.CharField(max_length=100, blank=True, null=True, help_text="Optional product tag for mapping")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class Asset(models.Model):
    """Uploaded assets (logos, signatures, watermarks)"""
    ASSET_TYPES = [
        ('logo', 'Logo'),
        ('signature', 'Signature'),
        ('watermark', 'Watermark'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    s3_key = models.CharField(max_length=500, unique=True)
    type = models.CharField(max_length=20, choices=ASSET_TYPES)
    content_type = models.CharField(max_length=100, default='image/png')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"{self.type} - {self.s3_key}"


class Invoice(models.Model):
    """Generated invoice metadata"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    template = models.ForeignKey(Template, on_delete=models.PROTECT, related_name='invoices')
    footer_config = models.ForeignKey(FooterConfig, on_delete=models.SET_NULL, null=True, blank=True)
    banner_config = models.ForeignKey(BannerConfig, on_delete=models.SET_NULL, null=True, blank=True)
    html_path = models.CharField(max_length=500, blank=True, null=True, help_text="S3 key for HTML version")
    pdf_path = models.CharField(max_length=500, blank=True, null=True, help_text="S3 key for PDF file")
    invoice_url = models.URLField(blank=True, null=True, help_text="Direct URL to invoice PDF on S3")
    masked_url = models.URLField(blank=True, null=True, help_text="Masked URL for sharing")
    logo_url = models.URLField(blank=True, null=True, help_text="Direct URL to logo image on S3")
    signature_url = models.URLField(blank=True, null=True, help_text="Direct URL to signature image on S3")
    banner_url = models.URLField(blank=True, null=True, help_text="Direct URL to banner image on S3")
    footer_url = models.URLField(blank=True, null=True, help_text="Direct URL to footer image on S3")
    metadata = models.JSONField(help_text="Raw invoice payload for reference")
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    share_count = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    redirect_count = models.IntegerField(default=0, validators=[MinValueValidator(0)])

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Invoice {self.id}"

    def is_expired(self):
        if self.expires_at:
            return timezone.now() > self.expires_at
        return False
    
    def get_share_statistics(self, start_date=None, end_date=None, share_type=None):
        """Get comprehensive share statistics with date filtering"""
        from django.db.models import Count
        
        events = self.share_events.all()
        if start_date:
            events = events.filter(shared_date__gte=start_date)
        if end_date:
            events = events.filter(shared_date__lte=end_date)
        if share_type:
            events = events.filter(share_type=share_type)
        
        stats = {
            'total_shares': events.count(),
            'by_type': {},
            'by_date': {},
            'by_month_year': {},
            'by_country': {},
            'by_region': {},
        }
        
        # Group by share type
        by_type = events.values('share_type').annotate(count=Count('id')).order_by('-count')
        for item in by_type:
            stats['by_type'][item['share_type']] = item['count']
        
        # Group by date
        by_date = events.values('shared_date').annotate(count=Count('id')).order_by('-shared_date')
        for item in by_date:
            date_str = item['shared_date'].strftime('%Y-%m-%d')
            stats['by_date'][date_str] = item['count']
        
        # Group by month and year
        monthly = events.values('year', 'month').annotate(count=Count('id')).order_by('-year', '-month')
        for item in monthly:
            key = f"{item['year']}-{item['month']:02d}"
            stats['by_month_year'][key] = item['count']
        
        # Group by country
        by_country = events.values('country').annotate(count=Count('id')).order_by('-count')
        for item in by_country:
            if item['country']:
                stats['by_country'][item['country']] = item['count']
        
        # Group by region
        by_region = events.values('region').annotate(count=Count('id')).order_by('-count')
        for item in by_region:
            if item['region']:
                stats['by_region'][item['region']] = item['count']
        
        return stats
    
    def get_email_count(self):
        """Get total number of emails sent"""
        return self.share_events.filter(share_type='email').count()
    
    def get_url_copy_count(self):
        """Get total number of URL copies"""
        return self.share_events.filter(share_type='url_copy').count()
    
    def get_whatsapp_count(self):
        """Get total number of WhatsApp shares"""
        return self.share_events.filter(share_type='whatsapp').count()
    
    def get_email_link_count(self):
        """Get total number of email link clicks"""
        return self.share_events.filter(share_type='email_link').count()
    
    def get_email_statistics(self):
        """Get comprehensive email statistics including sends and link clicks"""
        return {
            'emails_sent': self.get_email_count(),
            'email_link_clicks': self.get_email_link_count(),
            'email_click_rate': (
                (self.get_email_link_count() / self.get_email_count() * 100) 
                if self.get_email_count() > 0 else 0
            ),
        }


class InvoiceShareEvent(models.Model):
    """Track invoice sharing events: email sends, URL copies, and WhatsApp shares"""
    SHARE_TYPES = [
        ('email', 'Email'),
        ('url_copy', 'URL Copy'),
        ('whatsapp', 'WhatsApp'),
        ('email_link', 'Email Link Click'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='share_events', help_text="Invoice that was shared")
    share_type = models.CharField(max_length=20, choices=SHARE_TYPES, help_text="Type of share event")
    shared_at = models.DateTimeField(auto_now_add=True, help_text="Timestamp when share event occurred")
    shared_date = models.DateField(help_text="Date of the share event (YYYY-MM-DD)")
    year = models.IntegerField(help_text="Year of the share event")
    month = models.IntegerField(help_text="Month of the share event (1-12)")
    # Geography fields
    ip_address = models.GenericIPAddressField(null=True, blank=True, help_text="IP address of the user")
    country = models.CharField(max_length=100, blank=True, null=True, help_text="Country code or name")
    region = models.CharField(max_length=100, blank=True, null=True, help_text="Region/State")
    city = models.CharField(max_length=100, blank=True, null=True, help_text="City")
    # Additional metadata
    recipient_email = models.EmailField(blank=True, null=True, help_text="Recipient email (for email shares)")
    
    class Meta:
        ordering = ['-shared_at']
        indexes = [
            models.Index(fields=['invoice', 'share_type', 'shared_date']),
            models.Index(fields=['invoice', 'year', 'month']),
            models.Index(fields=['shared_date']),
            models.Index(fields=['year', 'month']),
            models.Index(fields=['share_type']),
            models.Index(fields=['country']),
            models.Index(fields=['shared_at']),
        ]
        verbose_name = "Invoice Share Event"
        verbose_name_plural = "Invoice Share Events"
    
    def __str__(self):
        return f"{self.invoice.invoice_number or self.invoice.id} - {self.get_share_type_display()} - {self.shared_date}"

