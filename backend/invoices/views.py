"""
API views for invoice generation
"""
import uuid
import logging
from datetime import timedelta
from django.utils import timezone
from django.conf import settings
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from django.core.cache import cache
from django.core.exceptions import ValidationError
from .models import Template, FooterConfig, BannerConfig, Asset, Invoice
from .serializers import (
    TemplateSerializer, TemplateDetailSerializer, FooterConfigSerializer, AssetSerializer,
    InvoiceSerializer, InvoiceGenerateSerializer, AssetPresignSerializer,
    ShareEmailSerializer
)
from .services import S3Service, PDFGenerationService, EmailService
from .utils import check_admin_access, rate_limit_check, create_share_event

logger = logging.getLogger(__name__)


class TemplateViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for listing active templates"""
    queryset = Template.objects.filter(is_active=True)
    serializer_class = TemplateSerializer
    permission_classes = [AllowAny]
    
    def get_serializer_class(self):
        """Use detail serializer when retrieving single template"""
        if self.action == 'retrieve':
            return TemplateDetailSerializer
        return TemplateSerializer


class InvoiceViewSet(viewsets.ModelViewSet):
    """ViewSet for invoice operations"""
    queryset = Invoice.objects.all()
    serializer_class = InvoiceSerializer
    permission_classes = [AllowAny]

    @action(detail=False, methods=['post'])
    def generate(self, request):
        """Generate and save invoice PDF"""
        # Rate limiting
        if settings.RATE_LIMIT_ENABLED:
            if not rate_limit_check(request):
                return Response(
                    {'error': 'Rate limit exceeded. Please try again later.'},
                    status=status.HTTP_429_TOO_MANY_REQUESTS
                )

        serializer = InvoiceGenerateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        template_id = data['template_id']
        invoice_payload = data['invoice_payload']
        assets = data.get('assets', {})
        expire_in_days = data.get('expire_in_days', 365)

        try:
            # Get template
            template = Template.objects.get(id=template_id, is_active=True)
        except Template.DoesNotExist:
            return Response(
                {'error': 'Template not found or inactive'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Get footer and banner configs if specified
        footer_config = None
        banner_config = None
        product_tag = invoice_payload.get('product_tag')
        if product_tag:
            try:
                footer_config = FooterConfig.objects.filter(product_tag=product_tag).first()
                banner_config = BannerConfig.objects.filter(product_tag=product_tag).first()
            except (FooterConfig.DoesNotExist, BannerConfig.DoesNotExist):
                pass
        
        # If no product-specific footer config found, use default footer config (no product_tag)
        if not footer_config:
            footer_config = FooterConfig.objects.filter(product_tag__isnull=True).order_by('-created_at').first()

        # Generate invoice
        invoice_id = str(uuid.uuid4())
        pdf_service = PDFGenerationService()
        s3_service = S3Service()

        # Process assets and add URLs to invoice payload
        # Store asset keys in metadata for later retrieval
        if 'assets' not in invoice_payload:
            invoice_payload['assets'] = {}
        
        if assets:
            # Get logo URL if provided
            logo_key = assets.get('logo_key')
            if logo_key:
                try:
                    # Store logo key in metadata
                    invoice_payload['assets']['logo_key'] = logo_key
                    invoice_payload['logo_key'] = logo_key  # Also at root for easy access
                    
                    # Use direct S3 URL (not presigned) for logo
                    logo_url = s3_service.get_direct_s3_url(logo_key)
                    logger.info(f"Generated logo URL (direct S3): {logo_url[:100]}...")
                    
                    # Add to invoice payload for template rendering
                    if 'company' not in invoice_payload:
                        invoice_payload['company'] = {}
                    invoice_payload['company']['logo_url'] = logo_url
                    invoice_payload['logo_url'] = logo_url  # Also add at root level
                except Exception as e:
                    logger.warning(f"Failed to generate logo URL: {e}")
                    import traceback
                    logger.error(traceback.format_exc())
            
            # Get signature URL if provided
            signature_key = assets.get('signature_key')
            if signature_key:
                try:
                    # Store signature key in metadata
                    invoice_payload['assets']['signature_key'] = signature_key
                    invoice_payload['signature_key'] = signature_key  # Also at root for easy access
                    
                    # Use direct S3 URL (not presigned) for signature
                    signature_url = s3_service.get_direct_s3_url(signature_key)
                    logger.info(f"Generated signature URL (direct S3): {signature_url[:100]}...")
                    
                    if 'company' not in invoice_payload:
                        invoice_payload['company'] = {}
                    invoice_payload['company']['signature_url'] = signature_url
                    invoice_payload['signature_url'] = signature_url  # Also add at root level
                except Exception as e:
                    logger.warning(f"Failed to generate signature URL: {e}")
                    import traceback
                    logger.error(traceback.format_exc())

        # Add invoice_number to payload (use invoice_id or generate a readable number)
        # Generate a readable invoice number from invoice_id (use first 8 chars of UUID)
        invoice_number = invoice_id[:8].upper()
        invoice_payload['invoice_number'] = invoice_number
        
        # Render template
        html_content = pdf_service.render_template(
            template.html_template,
            template.css,
            invoice_payload,
            template=template
        )

        # Add banner if configured (at top)
        if banner_config and banner_config.position == 'top':
            banner_html = pdf_service.generate_banner_html(banner_config, invoice_id)
            html_content = banner_html + html_content

        # Add footer if configured - replace placeholder or append
        if footer_config:
            footer_html = pdf_service.generate_footer_html(footer_config, invoice_id)
            # Replace footer placeholder if it exists, otherwise append
            import re
            if re.search(r'<div[^>]*class\s*=\s*["\']invoice-footer-placeholder["\']', html_content, re.IGNORECASE):
                html_content = re.sub(
                    r'<div[^>]*class\s*=\s*["\']invoice-footer-placeholder["\'][^>]*></div>',
                    footer_html,
                    html_content,
                    flags=re.IGNORECASE
                )
            else:
                html_content += footer_html

        # Add banner if configured (at bottom)
        if banner_config and banner_config.position == 'bottom':
            banner_html = pdf_service.generate_banner_html(banner_config, invoice_id)
            html_content += banner_html

        # Generate PDF and upload to S3
        logger.info(f"Generating PDF for invoice {invoice_id}...")
        pdf_s3_key = pdf_service.generate_pdf(html_content, template.css, invoice_id)
        
        # Prepare response data
        response_data = {
            'invoice_id': invoice_id,
            'preview_html_url': f"/api/v1/invoices/{invoice_id}/preview"
        }
        
        invoice_url = None
        masked_url = None
        
        # Extract asset URLs for saving to database
        # Try multiple locations where logo_url might be stored
        logo_url = (
            invoice_payload.get('logo_url') or 
            invoice_payload.get('company', {}).get('logo_url') or
            invoice_payload.get('assets', {}).get('logo_url')
        )
        signature_url = (
            invoice_payload.get('signature_url') or 
            invoice_payload.get('company', {}).get('signature_url') or
            invoice_payload.get('assets', {}).get('signature_url')
        )
        banner_url = None
        footer_url = None
        
        # Log extracted URLs for debugging
        logger.info(f"Extracted URLs - Logo: {logo_url[:100] if logo_url else 'None'}..., Signature: {signature_url[:100] if signature_url else 'None'}...")
        
        # Generate banner URL if banner_config has an asset
        if banner_config and banner_config.banner_asset_s3_key:
            try:
                banner_url = s3_service.get_direct_s3_url(banner_config.banner_asset_s3_key)
                logger.info(f"Generated banner URL (direct S3): {banner_url[:100]}...")
            except Exception as e:
                logger.warning(f"Failed to generate banner URL: {e}")
        
        # Generate footer URL if footer_config has an asset (use new field or legacy field)
        if footer_config:
            logo_s3_key = footer_config.get_redirection_logo_s3_key()
            if logo_s3_key:
                try:
                    footer_url = s3_service.get_direct_s3_url(logo_s3_key)
                    logger.info(f"Generated footer URL (direct S3): {footer_url[:100]}...")
                except Exception as e:
                    logger.warning(f"Failed to generate footer URL: {e}")
        
        if pdf_s3_key:
            # PDF generated and uploaded to S3 successfully
            logger.info(f"PDF generated successfully. S3 key: {pdf_s3_key}")
            
            # Store direct S3 URL in invoice_url field (permanent, non-expiring)
            direct_s3_url = s3_service.get_direct_s3_url(pdf_s3_key)
            invoice_url = direct_s3_url
            masked_url = direct_s3_url  # Use direct S3 URL for masked_url field
            
            logger.info(f"Direct S3 URL generated: {invoice_url}")
            
            response_data['pdf_s3_key'] = pdf_s3_key
            response_data['invoice_url'] = invoice_url  # Direct S3 URL (permanent)
            response_data['direct_s3_url'] = direct_s3_url
            response_data['masked_url'] = direct_s3_url  # For backward compatibility
        else:
            # PDF generation failed (e.g., WeasyPrint not available)
            logger.warning("PDF generation failed. Invoice will be created without PDF.")
            response_data['warning'] = 'PDF generation is not available. HTML preview is available.'
            response_data['pdf_available'] = False
            pdf_s3_key = None
            # Use download endpoint as invoice_url (it will redirect to preview if no PDF)
            download_url = f"{request.build_absolute_uri('/').rstrip('/')}/api/v1/invoices/{invoice_id}/download"
            invoice_url = download_url  # Save download endpoint to database
            masked_url = download_url
            response_data['invoice_url'] = download_url  # Use download endpoint instead of preview
            response_data['masked_url'] = download_url
            response_data['direct_s3_url'] = None  # No S3 URL available
            logger.info(f"PDF generation failed. Using download endpoint: {download_url}")
            logger.info(f"Setting invoice_url to: {invoice_url}")
            logger.info(f"Setting masked_url to: {masked_url}")

        # Create invoice record in database (even without PDF)
        expires_at = timezone.now() + timedelta(days=expire_in_days) if expire_in_days else None

        logger.info(f"Creating invoice record in database with ID: {invoice_id}")
        logger.info(f"Invoice URL to be stored: {invoice_url}")
        logger.info(f"PDF S3 key to be stored: {pdf_s3_key}")
        logger.info(f"Logo URL to be stored: {logo_url}")
        logger.info(f"Signature URL to be stored: {signature_url}")
        logger.info(f"Banner URL to be stored: {banner_url}")
        logger.info(f"Footer URL to be stored: {footer_url}")
        
        # Ensure we have valid URL strings (not None) for database
        logo_url = logo_url if logo_url else None
        signature_url = signature_url if signature_url else None
        banner_url = banner_url if banner_url else None
        footer_url = footer_url if footer_url else None
        
        # CRITICAL: Ensure invoice_url is always set - use download endpoint as fallback if not set
        if not invoice_url:
            download_url = f"{request.build_absolute_uri('/').rstrip('/')}/api/v1/invoices/{invoice_id}/download"
            invoice_url = download_url
            masked_url = masked_url or download_url
            logger.warning(f"Invoice URL was not set! Using download endpoint as fallback: {invoice_url}")
        
        # Final check - ensure masked_url is also set
        if not masked_url:
            masked_url = invoice_url
            logger.warning(f"Masked URL was not set! Using invoice_url as fallback: {masked_url}")
        
        logger.info(f"Final values before database save:")
        logger.info(f"  invoice_url: {invoice_url}")
        logger.info(f"  masked_url: {masked_url}")
        logger.info(f"  pdf_s3_key: {pdf_s3_key}")
        
        try:
            invoice = Invoice.objects.create(
                id=invoice_id,
                template=template,
                footer_config=footer_config,
                banner_config=banner_config,
                pdf_path=pdf_s3_key,
                invoice_url=invoice_url,
                masked_url=masked_url,
                logo_url=logo_url,
                signature_url=signature_url,
                banner_url=banner_url,
                footer_url=footer_url,
                metadata=invoice_payload,
                expires_at=expires_at
            )
            logger.info(f"✅ Invoice saved to database successfully. ID: {invoice.id}")
            logger.info(f"   📄 Invoice URL: {invoice.invoice_url}")
            logger.info(f"   🖼️  Logo URL: {invoice.logo_url}")
            logger.info(f"   ✍️  Signature URL: {invoice.signature_url}")
            logger.info(f"   🎨 Banner URL: {invoice.banner_url}")
            logger.info(f"   📋 Footer URL: {invoice.footer_url}")
        except Exception as e:
            logger.error(f"❌ Failed to save invoice to database: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return Response(
                {'error': f'Failed to save invoice to database: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        return Response(response_data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        """Redirect to invoice PDF URL"""
        try:
            invoice = self.get_object()
        except Invoice.DoesNotExist:
            return Response(
                {'error': 'Invoice not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Use invoice_url if available (presigned URL), otherwise use masked_url
        if invoice.invoice_url:
            from django.shortcuts import redirect
            return redirect(invoice.invoice_url)
        elif invoice.masked_url:
            from django.shortcuts import redirect
            return redirect(invoice.masked_url)
        else:
            return Response(
                {'error': 'Invoice PDF not available'},
                status=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=True, methods=['get'])
    def preview(self, request, pk=None):
        """Get HTML preview of invoice"""
        try:
            # Optimize query with select_related
            invoice = Invoice.objects.select_related('template', 'footer_config', 'banner_config').get(pk=pk)
        except Invoice.DoesNotExist:
            return Response(
                {'error': 'Invoice not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Re-render template for preview
        pdf_service = PDFGenerationService()
        s3_service = S3Service()
        
        # Get invoice metadata and process assets
        invoice_data = invoice.metadata.copy() if invoice.metadata else {}
        
        # Add invoice_number to invoice_data (use first 8 chars of invoice ID)
        invoice_data['invoice_number'] = str(invoice.id)[:8].upper()
        
        # Check if metadata has asset keys and generate URLs (optimized)
        if isinstance(invoice_data, dict):
            # Look for logo_key or logo_url in metadata
            logo_key = invoice_data.get('logo_key') or (invoice_data.get('assets', {}).get('logo_key') if isinstance(invoice_data.get('assets'), dict) else None)
            if logo_key and not invoice_data.get('logo_url'):
                try:
                    logo_url = s3_service.get_direct_s3_url(logo_key)
                    if 'company' not in invoice_data:
                        invoice_data['company'] = {}
                    invoice_data['company']['logo_url'] = logo_url
                    invoice_data['logo_url'] = logo_url
                except Exception:
                    pass  # Silently fail for preview performance
            
            # Handle signature
            signature_key = invoice_data.get('signature_key') or (invoice_data.get('assets', {}).get('signature_key') if isinstance(invoice_data.get('assets'), dict) else None)
            if signature_key and not invoice_data.get('signature_url'):
                try:
                    signature_url = s3_service.get_direct_s3_url(signature_key)
                    if 'company' not in invoice_data:
                        invoice_data['company'] = {}
                    invoice_data['company']['signature_url'] = signature_url
                    invoice_data['signature_url'] = signature_url
                except Exception:
                    pass  # Silently fail for preview performance
        
        html_content = pdf_service.render_template(
            invoice.template.html_template,
            invoice.template.css,
            invoice_data,
            template=invoice.template
        )

        # Add banner if configured (at top)
        if invoice.banner_config and invoice.banner_config.position == 'top':
            banner_html = pdf_service.generate_banner_html(invoice.banner_config, str(invoice.id))
            html_content = banner_html + html_content

        # Add footer if configured - replace placeholder or append
        if invoice.footer_config:
            footer_html = pdf_service.generate_footer_html(invoice.footer_config, str(invoice.id))
            # Replace footer placeholder if it exists, otherwise append
            import re
            if re.search(r'<div[^>]*class\s*=\s*["\']invoice-footer-placeholder["\']', html_content, re.IGNORECASE):
                html_content = re.sub(
                    r'<div[^>]*class\s*=\s*["\']invoice-footer-placeholder["\'][^>]*></div>',
                    footer_html,
                    html_content,
                    flags=re.IGNORECASE
                )
            else:
                html_content += footer_html

        # Add banner if configured (at bottom)
        if invoice.banner_config and invoice.banner_config.position == 'bottom':
            banner_html = pdf_service.generate_banner_html(invoice.banner_config, str(invoice.id))
            html_content += banner_html

        return Response({'html': html_content, 'css': invoice.template.css})

    @action(detail=True, methods=['post'])
    def share_email(self, request, pk=None):
        """Share invoice via email"""
        try:
            invoice = self.get_object()
        except Invoice.DoesNotExist:
            return Response(
                {'error': 'Invoice not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = ShareEmailSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        email_service = EmailService()
        success = email_service.send_invoice_email(
            data['to'],
            data['subject'],
            data['message'],
            invoice.masked_url,
            invoice_id=str(invoice.id),
            request=request
        )

        if success:
            invoice.share_count += 1
            invoice.save()
            # Track email share event
            create_share_event(invoice, 'email', request, recipient_email=data['to'])
            return Response({'message': 'Email sent successfully'})
        else:
            return Response(
                {'error': 'Failed to send email'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=True, methods=['post'])
    def track_url_copy(self, request, pk=None):
        """Track URL copy event"""
        try:
            invoice = self.get_object()
        except Invoice.DoesNotExist:
            return Response(
                {'error': 'Invoice not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Track URL copy event
        create_share_event(invoice, 'url_copy', request)
        
        return Response({'message': 'URL copy tracked successfully'})

    @action(detail=True, methods=['post'])
    def track_whatsapp(self, request, pk=None):
        """Track WhatsApp share event"""
        try:
            invoice = self.get_object()
        except Invoice.DoesNotExist:
            return Response(
                {'error': 'Invoice not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Track WhatsApp share event
        create_share_event(invoice, 'whatsapp', request)
        
        return Response({'message': 'WhatsApp share tracked successfully'})

    @action(detail=True, methods=['get'])
    def redirect(self, request, pk=None):
        """Handle footer redirect and track clicks"""
        try:
            invoice = self.get_object()
        except Invoice.DoesNotExist:
            return Response(
                {'error': 'Invoice not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Priority 1: environment override
        redirect_url = getattr(settings, 'FOOTER_REDIRECT_URL', None)
        footer_config = invoice.footer_config
        
        # Priority 2: invoice footer config
        if not redirect_url and footer_config:
            redirect_url = footer_config.get_redirection_url()
        
        # Priority 3: default footer config
        if not redirect_url:
            default_footer = FooterConfig.objects.filter(product_tag__isnull=True).order_by('-created_at').first()
            if default_footer:
                footer_config = default_footer
                redirect_url = default_footer.get_redirection_url()
        
        # Final fallback: environment default or safe constant
        if not redirect_url:
            redirect_url = getattr(settings, 'FOOTER_REDIRECT_URL', None) or 'https://www.thriwin.io'
        
        # Track click if we have a footer config
        if footer_config:
            footer_config.click_count += 1
            footer_config.save()
            
            # Track detailed click with date, month, year, and geography
            from invoices.utils import get_client_ip, get_geolocation
            from django.utils import timezone
            from invoices.models import FooterClick
            
            client_ip = get_client_ip(request)
            geolocation = get_geolocation(client_ip)
            now = timezone.now()
            click_date = now.date()
            
            FooterClick.objects.create(
                footer_config=footer_config,
                invoice=invoice,
                clicked_date=click_date,
                year=now.year,
                month=now.month,
                ip_address=client_ip,
                country=geolocation.get('country') if geolocation else None,
                region=geolocation.get('region') if geolocation else None,
                city=geolocation.get('city') if geolocation else None,
            )
        
        # Increment invoice redirect count
        invoice.redirect_count += 1
        invoice.save()

        # Redirect to configured URL from footer config
        from django.shortcuts import redirect
        return redirect(redirect_url)

    @action(detail=True, methods=['get'], permission_classes=[AllowAny])
    def track_email_link(self, request, pk=None):
        """Handle email link redirect and track clicks from email"""
        logger.info(f"Email link click tracking requested for invoice {pk}")
        
        try:
            invoice = self.get_object()
            logger.info(f"Invoice found: {invoice.id}")
        except Invoice.DoesNotExist:
            logger.error(f"Invoice not found: {pk}")
            return Response(
                {'error': 'Invoice not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Determine redirect URL priority: env > invoice footer > default footer
        redirect_url = getattr(settings, 'FOOTER_REDIRECT_URL', None)
        if not redirect_url and invoice.footer_config:
            redirect_url = invoice.footer_config.get_redirection_url()
        if not redirect_url:
            default_footer = FooterConfig.objects.filter(product_tag__isnull=True).order_by('-created_at').first()
            if default_footer and default_footer.get_redirection_url():
                redirect_url = default_footer.get_redirection_url()
        
        # Final fallback - if still no URL, use env default or return error
        if not redirect_url:
            redirect_url = getattr(settings, 'FOOTER_REDIRECT_URL', None)
            if not redirect_url:
                logger.error(f"No redirect URL configured for invoice {invoice.id}")
                return Response(
                    {'error': 'No redirect URL configured. Please set REDIRECT_URL env or FooterConfig.redirection_url'},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )

        # Track the email link click with geolocation
        from invoices.utils import get_client_ip, get_geolocation
        from django.utils import timezone
        from invoices.models import InvoiceShareEvent
        
        client_ip = get_client_ip(request)
        geolocation = get_geolocation(client_ip)
        now = timezone.now()
        click_date = now.date()
        
        logger.info(f"Creating email link click event for invoice {invoice.id}, IP: {client_ip}")
        
        # Create a share event to track email link clicks
        try:
            InvoiceShareEvent.objects.create(
                invoice=invoice,
                share_type='email_link',  # Track as email link click
                shared_date=click_date,
                year=now.year,
                month=now.month,
                ip_address=client_ip,
                country=geolocation.get('country') if geolocation else None,
                region=geolocation.get('region') if geolocation else None,
                city=geolocation.get('city') if geolocation else None,
            )
            logger.info(f"Email link click event created successfully for invoice {invoice.id}")
        except Exception as e:
            logger.error(f"Error creating email link click event: {e}")
            # Continue with redirect even if tracking fails

        # Increment redirect count on invoice
        invoice.redirect_count += 1
        invoice.save()

        logger.info(f"Redirecting to: {redirect_url}")
        # Redirect to configured URL
        from django.shortcuts import redirect
        return redirect(redirect_url)


@api_view(['POST'])
@permission_classes([AllowAny])
def preview_invoice(request):
    """Preview invoice HTML without saving to database or S3"""
    serializer = InvoiceGenerateSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    data = serializer.validated_data
    template_id = data['template_id']
    invoice_payload = data['invoice_payload']
    assets = data.get('assets', {})
    
    # Reduced logging for performance

    try:
        # Get template
        template = Template.objects.get(id=template_id, is_active=True)
    except Template.DoesNotExist:
        return Response(
            {'error': 'Template not found or inactive'},
            status=status.HTTP_404_NOT_FOUND
        )

    # Get footer and banner configs if specified
    footer_config = None
    banner_config = None
    product_tag = invoice_payload.get('product_tag')
    if product_tag:
        try:
            footer_config = FooterConfig.objects.filter(product_tag=product_tag).first()
            banner_config = BannerConfig.objects.filter(product_tag=product_tag).first()
        except (FooterConfig.DoesNotExist, BannerConfig.DoesNotExist):
            pass
    
    # If no product-specific footer config found, use default footer config (no product_tag)
    if not footer_config:
        footer_config = FooterConfig.objects.filter(product_tag__isnull=True).order_by('-created_at').first()

    pdf_service = PDFGenerationService()
    s3_service = S3Service()

    # Process assets and add URLs to invoice payload (for preview only)
    if 'assets' not in invoice_payload:
        invoice_payload['assets'] = {}
    
    if assets:
        # Get logo URL if provided
        logo_key = assets.get('logo_key')
        if logo_key:
            try:
                # Use direct S3 URL (not presigned) for logo in preview
                logo_url = s3_service.get_direct_s3_url(logo_key)
                if 'company' not in invoice_payload:
                    invoice_payload['company'] = {}
                invoice_payload['company']['logo_url'] = logo_url
                invoice_payload['logo_url'] = logo_url
                # Also store in assets for template access
                invoice_payload['assets']['logo_url'] = logo_url
                logger.info(f"Generated logo URL for preview: {logo_url[:100]}...")
                logger.info(f"Logo URL stored in: company.logo_url={bool(invoice_payload.get('company', {}).get('logo_url'))}, logo_url={bool(invoice_payload.get('logo_url'))}, assets.logo_url={bool(invoice_payload.get('assets', {}).get('logo_url'))}")
            except Exception as e:
                logger.warning(f"Failed to generate logo URL for preview: {e}")
                import traceback
                logger.error(traceback.format_exc())
        else:
            logger.warning("No logo_key found in assets for preview")
            logger.info(f"Assets received: {list(assets.keys())}")
        
        # Get signature URL if provided
        signature_key = assets.get('signature_key')
        if signature_key:
            try:
                # Use direct S3 URL (not presigned) for signature in preview
                signature_url = s3_service.get_direct_s3_url(signature_key)
                if 'company' not in invoice_payload:
                    invoice_payload['company'] = {}
                invoice_payload['company']['signature_url'] = signature_url
                invoice_payload['signature_url'] = signature_url
                # Also store in assets for template access
                invoice_payload['assets']['signature_url'] = signature_url
            except Exception as e:
                logger.warning(f"Failed to generate signature URL for preview: {e}")

    # Generate a temporary invoice ID for preview
    temp_invoice_id = str(uuid.uuid4())
    # Add invoice_number to payload for preview
    invoice_payload['invoice_number'] = temp_invoice_id[:8].upper()
    
    # Render template (no saving)
    html_content = pdf_service.render_template(
        template.html_template,
        template.css,
        invoice_payload
    )

    # Add banner if configured (at top)
    if banner_config and banner_config.position == 'top':
        banner_html = pdf_service.generate_banner_html(banner_config, temp_invoice_id)
        html_content = banner_html + html_content

    # Add footer if configured - replace placeholder or append
    if footer_config:
        footer_html = pdf_service.generate_footer_html(footer_config, temp_invoice_id)
        # Replace footer placeholder if it exists, otherwise append
        import re
        if re.search(r'<div[^>]*class\s*=\s*["\']invoice-footer-placeholder["\']', html_content, re.IGNORECASE):
            html_content = re.sub(
                r'<div[^>]*class\s*=\s*["\']invoice-footer-placeholder["\'][^>]*></div>',
                footer_html,
                html_content,
                flags=re.IGNORECASE
            )
        else:
            html_content += footer_html

    # Add banner if configured (at bottom)
    if banner_config and banner_config.position == 'bottom':
        banner_html = pdf_service.generate_banner_html(banner_config, temp_invoice_id)
        html_content += banner_html

    return Response({
        'html': html_content,
        'css': template.css
    })


@api_view(['POST'])
@permission_classes([AllowAny])
def upload_asset(request):
    """Upload asset file directly through backend (no CORS needed)"""
    # Rate limiting
    if settings.RATE_LIMIT_ENABLED:
        if not rate_limit_check(request):
            return Response(
                {'error': 'Rate limit exceeded'},
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )

    # Get file and purpose from request
    if 'file' not in request.FILES:
        return Response(
            {'error': 'No file provided'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    file = request.FILES['file']
    purpose = request.data.get('purpose', 'logo')
    
    # Validate purpose
    if purpose not in ['logo', 'signature', 'watermark']:
        return Response(
            {'error': 'Invalid purpose. Must be: logo, signature, or watermark'},
            status=status.HTTP_400_BAD_REQUEST
        )

    # Validate file type
    content_type = file.content_type
    if content_type not in settings.ALLOWED_IMAGE_TYPES:
        return Response(
            {'error': f'File type not allowed. Allowed types: {settings.ALLOWED_IMAGE_TYPES}'},
            status=status.HTTP_400_BAD_REQUEST
        )

    # Validate file size
    if file.size > settings.MAX_UPLOAD_SIZE:
        return Response(
            {'error': f'File too large. Maximum size: {settings.MAX_UPLOAD_SIZE / (1024*1024):.1f}MB'},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        s3_service = S3Service()
        s3_key = s3_service.generate_asset_key(purpose, file.name)
        
        # Upload file to S3
        success = s3_service.upload_fileobj(
            file,
            s3_key,
            content_type=content_type
        )

        if not success:
            return Response(
                {'error': 'Failed to upload file to S3'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        # Create asset record
        asset = Asset.objects.create(
            s3_key=s3_key,
            type=purpose,
            content_type=content_type
        )

        return Response({
            's3_key': s3_key,
            'asset_id': str(asset.id),
            'message': 'File uploaded successfully'
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        logger.error(f"Error uploading asset: {e}")
        return Response(
            {'error': f'Upload failed: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([AllowAny])
def presign_asset(request):
    """Generate presigned URL for asset upload (legacy - use upload_asset instead)"""
    # Rate limiting
    if settings.RATE_LIMIT_ENABLED:
        if not rate_limit_check(request):
            return Response(
                {'error': 'Rate limit exceeded'},
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )

    serializer = AssetPresignSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    data = serializer.validated_data
    filename = data['filename']
    content_type = data['content_type']
    purpose = data['purpose']

    # Validate file type
    if content_type not in settings.ALLOWED_IMAGE_TYPES:
        return Response(
            {'error': f'File type not allowed. Allowed types: {settings.ALLOWED_IMAGE_TYPES}'},
            status=status.HTTP_400_BAD_REQUEST
        )

    s3_service = S3Service()
    s3_key = s3_service.generate_asset_key(purpose, filename)
    presigned_url = s3_service.generate_presigned_url(
        s3_key, 
        expiration=3600, 
        method='put_object',
        content_type=content_type
    )

    # Create asset record
    asset = Asset.objects.create(
        s3_key=s3_key,
        type=purpose,
        content_type=content_type
    )

    return Response({
        'presigned_url': presigned_url,
        's3_key': s3_key,
        'asset_id': str(asset.id)
    })


# Admin views
@api_view(['GET', 'POST'])
@permission_classes([AllowAny])
def admin_templates(request):
    """Admin endpoint for template management"""
    if not check_admin_access(request):
        return Response(
            {'error': 'Unauthorized'},
            status=status.HTTP_401_UNAUTHORIZED
        )

    if request.method == 'GET':
        templates = Template.objects.all()
        serializer = TemplateSerializer(templates, many=True)
        return Response(serializer.data)
    elif request.method == 'POST':
        serializer = TemplateSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET', 'PUT'])
@permission_classes([AllowAny])
def admin_footer_configs(request):
    """Admin endpoint for footer config management"""
    if not check_admin_access(request):
        return Response(
            {'error': 'Unauthorized'},
            status=status.HTTP_401_UNAUTHORIZED
        )

    if request.method == 'GET':
        configs = FooterConfig.objects.all()
        serializer = FooterConfigSerializer(configs, many=True)
        return Response(serializer.data)
    elif request.method == 'PUT':
        config_id = request.data.get('id')
        if config_id:
            try:
                config = FooterConfig.objects.get(id=config_id)
                serializer = FooterConfigSerializer(config, data=request.data, partial=True)
            except FooterConfig.DoesNotExist:
                return Response(
                    {'error': 'Footer config not found'},
                    status=status.HTTP_404_NOT_FOUND
                )
        else:
            serializer = FooterConfigSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

