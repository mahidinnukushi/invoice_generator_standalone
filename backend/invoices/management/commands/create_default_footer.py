"""
Management command to create a default footer configuration with logo and text
"""
from django.core.management.base import BaseCommand
from invoices.models import FooterConfig


class Command(BaseCommand):
    help = 'Creates a default footer configuration with logo and text support'

    def add_arguments(self, parser):
        parser.add_argument(
            '--name',
            type=str,
            default='Default Footer',
            help='Name for the footer configuration'
        )
        parser.add_argument(
            '--text',
            type=str,
            required=True,
            help='Footer text to display (required)'
        )
        parser.add_argument(
            '--redirect-url',
            type=str,
            required=True,
            help='URL to redirect when footer is clicked (required)'
        )
        parser.add_argument(
            '--logo-s3-key',
            type=str,
            default=None,
            help='S3 key for the footer logo image (optional)'
        )
        parser.add_argument(
            '--product-tag',
            type=str,
            default=None,
            help='Product tag for mapping this footer to specific invoices (optional). If not provided, this will be the default footer for all invoices.'
        )
        parser.add_argument(
            '--update',
            action='store_true',
            help='Update existing footer config if it exists'
        )

    def handle(self, *args, **options):
        name = options['name']
        text = options['text']
        redirect_url = options['redirect_url']
        logo_s3_key = options.get('logo_s3_key')
        product_tag = options.get('product_tag')
        update = options.get('update', False)

        # Check if footer config with this name already exists
        existing_footer = FooterConfig.objects.filter(name=name).first()
        
        # For default footer (no product_tag), check if any default footer exists
        if not product_tag:
            existing_default = FooterConfig.objects.filter(product_tag__isnull=True).first()
            if existing_default and not update:
                self.stdout.write(
                    self.style.WARNING(
                        f'Default footer config "{existing_default.name}" already exists. Use --update to update it, or specify a --product-tag for a product-specific footer.'
                    )
                )
                return
        
        if existing_footer and not update:
            self.stdout.write(
                self.style.WARNING(
                    f'Footer config "{name}" already exists. Use --update to update it.'
                )
            )
            return

        footer_data = {
            'name': name,
            'text': text,
            'redirection_url': redirect_url,
        }

        if logo_s3_key:
            footer_data['redirection_logo_s3_key'] = logo_s3_key

        if product_tag:
            footer_data['product_tag'] = product_tag
        # If no product_tag, leave it as None (default footer)

        # For default footer updates, find the existing default
        if not product_tag and update:
            existing_default = FooterConfig.objects.filter(product_tag__isnull=True).first()
            if existing_default:
                for key, value in footer_data.items():
                    setattr(existing_default, key, value)
                existing_default.save()
                self.stdout.write(
                    self.style.SUCCESS(f'✓ Updated default footer config: {existing_default.name}')
                )
                return
        
        if existing_footer and update:
            # Update existing footer
            for key, value in footer_data.items():
                setattr(existing_footer, key, value)
            existing_footer.save()
            self.stdout.write(
                self.style.SUCCESS(f'✓ Updated footer config: {name}')
            )
        else:
            # Create new footer
            footer = FooterConfig.objects.create(**footer_data)
            footer_type = "default footer (applies to all invoices)" if not product_tag else f"product-specific footer (product_tag: {product_tag})"
            self.stdout.write(
                self.style.SUCCESS(
                    f'✓ Created {footer_type}: {name}\n'
                    f'  - Text: {text}\n'
                    f'  - Redirect URL: {redirect_url}\n'
                    f'  - Logo S3 Key: {logo_s3_key or "Not set"}\n'
                    f'  - Product Tag: {product_tag or "None (default for all invoices)"}'
                )
            )

