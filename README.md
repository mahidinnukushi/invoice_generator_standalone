# Standalone Invoice Generator

A full-stack invoice generation application built with Django REST API and Next.js frontend. Generate professional invoices without requiring user authentication, with support for custom templates, asset uploads, and sharing via email/WhatsApp.

## Features

- **No Authentication Required**: Generate invoices without creating an account
- **Template System**: Choose from multiple invoice templates
- **Asset Upload**: Upload logos and signatures via presigned S3 URLs
- **PDF Generation**: Server-side PDF generation using WeasyPrint
- **S3 Storage**: All invoices and assets stored in Amazon S3
- **URL Masking**: Custom domain support for invoice URLs
- **Sharing**: Share invoices via email and WhatsApp
- **Admin Dashboard**: Manage templates, footers, and watermarks
- **Rate Limiting**: Protection against abuse

## Tech Stack

### Backend
- Django 4.2.7
- Django REST Framework
- MySQL (configured via environment variables)
- WeasyPrint (PDF generation)
- Boto3 (AWS S3 integration)
- SMTP (Email sending via Django's built-in email backend)

### Frontend
- Next.js 16
- React 18
- TypeScript
- Tailwind CSS

## Project Structure

```
.
├── backend/
│   ├── invoice_generator/     # Django project settings
│   ├── invoices/              # Main app
│   │   ├── models.py         # Database models
│   │   ├── views.py          # API views
│   │   ├── serializers.py   # DRF serializers
│   │   ├── services.py       # Business logic (S3, PDF, Email)
│   │   └── urls.py           # URL routing
│   ├── manage.py
│   └── requirements.txt
├── frontend/
│   ├── app/                  # Next.js app directory
│   │   ├── page.tsx         # Home page
│   │   └── layout.tsx       # Root layout
│   ├── components/           # React components
│   ├── lib/                  # Utilities and API service
│   ├── package.json
│   └── next.config.ts
└── README.md
```

## Setup Instructions

### Backend Setup

1. **Navigate to backend directory:**
   ```bash
   cd backend
   ```

2. **Create conda environment:**
   ```bash
   conda create -n invoice_generator python=3.10 -y
   conda activate invoice_generator
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

5. **Run migrations:**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

6. **Create superuser (optional, for Django admin):**
   ```bash
   python manage.py createsuperuser
   ```

7. **Run development server:**
   ```bash
   python manage.py runserver
   ```

The API will be available at `http://localhost:8000`

### Frontend Setup

1. **Navigate to frontend directory:**
   ```bash
   cd frontend
   ```

2. **Install dependencies:**
   ```bash
   npm install
   ```

3. **Configure environment variables:**
   ```bash
   cp .env.example .env.local
   # Edit .env.local with your API URL if needed
   ```

4. **Run development server:**
   ```bash
   npm run dev
   ```

The frontend will be available at `http://localhost:3000`

## Environment Variables

### Backend (.env)

Required variables:
- `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` - MySQL database configuration
- `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` - AWS credentials
- `AWS_STORAGE_BUCKET_NAME` - S3 bucket name
- `AWS_S3_REGION_NAME` - AWS region
- `SECRET_KEY` - Django secret key

Optional variables:
- `AWS_S3_CUSTOM_DOMAIN` - Custom domain for invoice URLs
- `INVOICE_BASE_URL` - Base URL for invoice links
- `EMAIL_USE_SMTP` - Enable SMTP email (True/False)
- `EMAIL_HOST` - SMTP server host (e.g., smtp.gmail.com)
- `EMAIL_PORT` - SMTP port (usually 587 for TLS)
- `EMAIL_HOST_USER` - SMTP username/email
- `EMAIL_HOST_PASSWORD` - SMTP password or app password
- `EMAIL_FROM` - From email address
- `ADMIN_SECRET_TOKEN` - Token for admin API access

## API Endpoints

### Public Endpoints

- `GET /api/v1/templates/` - List active templates
- `POST /api/v1/invoices/generate/` - Generate invoice
- `GET /api/v1/invoices/{id}/preview/` - Get invoice preview
- `POST /api/v1/invoices/{id}/share_email/` - Share via email
- `POST /api/v1/assets/presign` - Get presigned URL for asset upload

### Admin Endpoints

- `GET /api/v1/admin/templates` - List all templates (requires admin token)
- `POST /api/v1/admin/templates` - Create template
- `GET /api/v1/admin/footerconfigs` - List footer configs
- `PUT /api/v1/admin/footerconfigs` - Create/update footer config

Admin endpoints require `Authorization: Bearer {ADMIN_SECRET_TOKEN}` header.

## Usage

1. **Select Template**: Choose a template from the gallery
2. **Fill Invoice Data**: Enter company, customer, and item details
3. **Upload Assets**: Upload logo and signature (optional)
4. **Preview**: Preview the invoice before generating
5. **Generate**: Create PDF and get shareable URL
6. **Share**: Share via email, WhatsApp, or copy URL

## Admin Features

Access the admin dashboard at `/admin` and enter your admin token.

- Manage invoice templates
- Configure product-specific footers
- Set watermark assets
- Configure redirect URLs

## S3 Setup

1. Create an S3 bucket
2. Configure bucket policies for CloudFront (if using custom domain)
3. Set up CloudFront distribution (optional, for custom domain)
4. Configure DNS to point custom domain to CloudFront

## Database Models

- **Template**: Invoice templates with HTML/CSS
- **FooterConfig**: Product-specific footer configurations
- **Asset**: Uploaded logos, signatures, watermarks
- **Invoice**: Generated invoice metadata

## Security

- Rate limiting on invoice generation
- File type validation for uploads
- Admin access via secret token
- IP allowlist for admin (optional)
- Input sanitization for template rendering

## Development

### Running Tests
```bash
# Backend
cd backend
python manage.py test

# Frontend
cd frontend
npm test
```

### Building for Production
```bash
# Frontend
cd frontend
npm run build
```

## License

This project is provided as-is for the invoice generation use case.

## Support

For issues or questions, please refer to the project documentation or contact the development team.

# invoice_generator_standalone
