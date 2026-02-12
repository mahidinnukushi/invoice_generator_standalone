"""
Utility functions for invoice app
"""
import hashlib
import requests
from django.conf import settings
from django.core.cache import cache
from ipaddress import ip_address, ip_network


def check_admin_access(request):
    """Check if request has admin access"""
    # Check secret token in header
    auth_header = request.headers.get('Authorization', '')
    if auth_header.startswith('Bearer '):
        token = auth_header.split(' ')[1]
        if token == settings.ADMIN_SECRET_TOKEN:
            return True
    
    # Check IP allowlist
    client_ip = get_client_ip(request)
    if settings.ADMIN_IP_ALLOWLIST:
        for allowed_ip in settings.ADMIN_IP_ALLOWLIST:
            try:
                if ip_address(client_ip) in ip_network(allowed_ip, strict=False):
                    return True
            except ValueError:
                pass
    
    return False


def get_client_ip(request):
    """Get client IP address from request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def rate_limit_check(request):
    """Check rate limit for request"""
    if not settings.RATE_LIMIT_ENABLED:
        return True
    
    client_ip = get_client_ip(request)
    cache_key = f"rate_limit:{client_ip}"
    count = cache.get(cache_key, 0)
    
    if count >= settings.RATE_LIMIT_PER_MINUTE:
        return False
    
    cache.set(cache_key, count + 1, 60)  # 60 seconds
    return True


def get_geolocation(ip_addr):
    """
    Get geolocation information for an IP address
    Uses ip-api.com free service (no API key required, rate limited)
    Returns dict with country, region, city or None if unavailable
    """
    if not ip_addr:
        return None
    
    # Skip private/local IPs
    try:
        ip_obj = ip_address(ip_addr)
        if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local:
            return {'country': 'Local', 'region': None, 'city': None}
    except ValueError:
        return None
    
    # Use ip-api.com free service (150 requests/minute limit)
    try:
        url = f"http://ip-api.com/json/{ip_addr}?fields=status,country,regionName,city"
        response = requests.get(url, timeout=2)
        if response.status_code == 200:
            data = response.json()
            if data.get('status') == 'success':
                return {
                    'country': data.get('country', ''),
                    'region': data.get('regionName', ''),
                    'city': data.get('city', '')
                }
    except Exception as e:
        # Silently fail - geolocation is optional
        pass
    
    return None


def create_share_event(invoice, share_type, request, recipient_email=None):
    """
    Create an InvoiceShareEvent record with geolocation data
    Args:
        invoice: Invoice instance
        share_type: 'email', 'url_copy', or 'whatsapp'
        request: Django request object
        recipient_email: Optional email address (for email shares)
    """
    from invoices.models import InvoiceShareEvent
    from django.utils import timezone
    
    client_ip = get_client_ip(request)
    geolocation = get_geolocation(client_ip)
    now = timezone.now()
    share_date = now.date()
    
    InvoiceShareEvent.objects.create(
        invoice=invoice,
        share_type=share_type,
        shared_date=share_date,
        year=now.year,
        month=now.month,
        ip_address=client_ip,
        country=geolocation.get('country') if geolocation else None,
        region=geolocation.get('region') if geolocation else None,
        city=geolocation.get('city') if geolocation else None,
        recipient_email=recipient_email,
    )

