#!/bin/bash
# Start Django server with WeasyPrint support
# This script ensures WeasyPrint libraries are available

cd "$(dirname "$0")"

# Activate conda environment
source /opt/homebrew/Caskroom/miniconda/base/etc/profile.d/conda.sh
conda activate invoice_generator

# Set library paths for WeasyPrint and MySQL to find system libraries
export DYLD_LIBRARY_PATH="/opt/homebrew/lib:/opt/homebrew/Cellar/mysql/9.3.0/lib:/opt/homebrew/Cellar/mysql/9.3.0/lib/plugin:$DYLD_LIBRARY_PATH"
export PKG_CONFIG_PATH="/opt/homebrew/lib/pkgconfig:$PKG_CONFIG_PATH"
export PATH="/opt/homebrew/bin:$PATH"

# Verify WeasyPrint is available
python -c "from weasyprint import HTML, CSS; from weasyprint.text.fonts import FontConfiguration; print('✅ WeasyPrint is ready')" 2>/dev/null || {
    echo "❌ WeasyPrint not available. Installing dependencies..."
    conda install -c conda-forge gobject-introspection glib cairo pango -y
    pip install pydyf==0.8.0
}

# Start Django server
echo "🚀 Starting Django server with WeasyPrint support..."
python manage.py runserver

