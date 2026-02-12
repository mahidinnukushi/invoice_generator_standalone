#!/bin/bash

# Setup script for Invoice Generator Backend

echo "Setting up Invoice Generator Backend..."

# Create conda environment
echo "Creating conda environment..."
conda create -n invoice_generator python=3.10 -y

# Activate conda environment
echo "Activating conda environment..."
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate invoice_generator

# Install dependencies
echo "Installing dependencies..."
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

echo "Setup complete!"
echo "To start the server, run: python manage.py runserver"

