"""
URL configuration for invoices app
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    TemplateViewSet, InvoiceViewSet,
    preview_invoice, upload_asset, presign_asset, admin_templates, admin_footer_configs
)

router = DefaultRouter()
router.register(r'templates', TemplateViewSet, basename='template')
router.register(r'invoices', InvoiceViewSet, basename='invoice')

urlpatterns = [
    # Preview endpoint (must be before router to avoid conflicts)
    path('invoices/preview', preview_invoice, name='preview-invoice'),
    path('', include(router.urls)),
    path('assets/upload', upload_asset, name='upload-asset'),
    path('assets/presign', presign_asset, name='presign-asset'),  # Legacy endpoint
    path('admin/templates', admin_templates, name='admin-templates'),
    path('admin/footerconfigs', admin_footer_configs, name='admin-footer-configs'),
]

