# Quick Start Guide

## Prerequisites

- Python 3.8+
- Node.js 18+ and npm
- MySQL database
- AWS account with S3 bucket configured
- (Optional) SMTP email account (Gmail, Outlook, or any SMTP server) for email functionality

## Backend Setup (5 minutes)

1. **Navigate to backend directory:**
   ```bash
   cd backend
   ```

2. **Run setup script:**
   ```bash
   ./setup_conda.sh
   ```
   
   Or manually:
   ```bash
   conda create -n invoice_generator python=3.10 -y
   conda activate invoice_generator
   pip install -r requirements.txt
   cp .env.example .env
   # Edit .env with your MySQL and AWS credentials
   python manage.py makemigrations
   python manage.py migrate
   python manage.py create_sample_template
   ```

3. **Configure .env file:**
   - Set your MySQL database credentials
   - Set AWS S3 credentials
   - Set admin secret token
   - (Optional) Configure SMTP for email (EMAIL_HOST, EMAIL_HOST_USER, EMAIL_HOST_PASSWORD)

4. **Start server:**
   ```bash
   python manage.py runserver
   ```

Backend will run on `http://localhost:8000`

## Frontend Setup (3 minutes)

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

4. **Start development server:**
   ```bash
   npm run dev
   ```

Frontend will run on `http://localhost:3000`

## First Invoice

1. Open `http://localhost:3000` in your browser
2. Select a template
3. Fill in company and customer details
4. Add invoice items
5. (Optional) Upload logo and signature
6. Click "Generate & Save"
7. Share the invoice URL!

## Admin Access

1. Navigate to `/admin` in the frontend
2. Enter your admin token (from `.env` file)
3. Manage templates and footer configurations

## Troubleshooting

### Backend Issues

- **Database connection error**: Check MySQL is running and credentials in `.env` are correct
- **S3 upload fails**: Verify AWS credentials and bucket name in `.env`
- **PDF generation fails**: Ensure WeasyPrint dependencies are installed (may need system libraries)

### Frontend Issues

- **API connection error**: Check backend is running and `.env.local` has correct API URL
- **CORS errors**: Verify `CORS_ALLOWED_ORIGINS` in backend `.env` includes `http://localhost:3000`

## Next Steps

- Configure custom domain for invoice URLs (CloudFront setup)
- Set up production deployment
- Configure email service (SMTP settings)
- Customize invoice templates via admin panel

