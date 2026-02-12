#!/bin/bash

# Setup script for Invoice Generator Backend using Conda

echo "Setting up Invoice Generator Backend with Conda..."

# Check if conda is installed
if ! command -v conda &> /dev/null; then
    echo "Error: Conda is not installed. Please install Anaconda or Miniconda first."
    echo "Visit: https://docs.conda.io/en/latest/miniconda.html"
    exit 1
fi

# Create conda environment
echo "Creating conda environment 'invoice_generator'..."
conda create -n invoice_generator python=3.10 -y

# Activate conda environment
echo "Activating conda environment..."
eval "$(conda shell.bash hook)"
conda activate invoice_generator

# Install system dependencies for WeasyPrint (macOS)
if [[ "$OSTYPE" == "darwin"* ]]; then
    echo "Installing system dependencies for WeasyPrint (macOS)..."
    if command -v brew &> /dev/null; then
        brew install cairo pango gdk-pixbuf libffi
    else
        echo "Warning: Homebrew not found. Please install system dependencies manually:"
        echo "  brew install cairo pango gdk-pixbuf libffi"
    fi
fi

# Install Python dependencies
echo "Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "Creating .env file from .env.example..."
    cp .env.example .env
    echo "Please edit .env file with your configuration"
fi

# Run migrations
echo "Running migrations..."
python manage.py makemigrations
python manage.py migrate

# Create default templates
echo "Creating default invoice templates..."
python manage.py create_default_templates

echo ""
echo "Setup complete!"
echo ""
echo "To activate the environment in the future, run:"
echo "  conda activate invoice_generator"
echo ""
echo "To start the server, run:"
echo "  conda activate invoice_generator"
echo "  python manage.py runserver"

