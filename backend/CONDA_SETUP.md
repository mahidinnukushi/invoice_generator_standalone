# Conda Environment Setup Guide

This project uses Conda for environment management. Follow these steps to set up the backend.

## Prerequisites

- Anaconda or Miniconda installed
  - Download: https://docs.conda.io/en/latest/miniconda.html

## Quick Setup

1. **Navigate to backend directory:**
   ```bash
   cd backend
   ```

2. **Run the setup script:**
   ```bash
   ./setup_conda.sh
   ```

This will:
- Create a conda environment named `invoice_generator`
- Install Python 3.10
- Install all Python dependencies
- Install system dependencies for WeasyPrint (on macOS)
- Create `.env` file from template
- Run database migrations
- Create a sample invoice template

## Manual Setup

If you prefer to set up manually:

1. **Create conda environment:**
   ```bash
   conda create -n invoice_generator python=3.10 -y
   ```

2. **Activate the environment:**
   ```bash
   conda activate invoice_generator
   ```

3. **Install system dependencies (macOS):**
   ```bash
   brew install cairo pango gdk-pixbuf libffi
   ```

   For Ubuntu/Debian:
   ```bash
   sudo apt-get install python3-cffi python3-brotli libpango-1.0-0 libpangoft2-1.0-0
   ```

4. **Install Python dependencies:**
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

5. **Configure environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your credentials
   ```

6. **Set up database:**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   python manage.py create_sample_template
   ```

## Using the Environment

**Activate the environment:**
```bash
conda activate invoice_generator
```

**Deactivate the environment:**
```bash
conda deactivate
```

**Run the server:**
```bash
conda activate invoice_generator
python manage.py runserver
```

## Troubleshooting

### Conda command not found
- Make sure Anaconda/Miniconda is installed
- On macOS/Linux, you may need to initialize conda: `conda init`
- Restart your terminal after installation

### WeasyPrint installation issues
- Make sure system dependencies are installed (cairo, pango, etc.)
- On macOS, use Homebrew: `brew install cairo pango gdk-pixbuf libffi`
- On Linux, use your package manager to install the required libraries

### Environment activation issues
- If `conda activate` doesn't work, try: `source activate invoice_generator`
- Or use: `source $(conda info --base)/etc/profile.d/conda.sh && conda activate invoice_generator`

## Environment Information

- **Environment name:** `invoice_generator`
- **Python version:** 3.10
- **Location:** Managed by Conda (usually in `~/anaconda3/envs/` or `~/miniconda3/envs/`)

