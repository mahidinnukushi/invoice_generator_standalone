#!/bin/bash
# Set library paths for WeasyPrint and MySQL
export DYLD_LIBRARY_PATH="/opt/homebrew/lib:/opt/homebrew/Cellar/mysql/9.3.0/lib:/opt/homebrew/Cellar/mysql/9.3.0/lib/plugin:$DYLD_LIBRARY_PATH"
export PKG_CONFIG_PATH="/opt/homebrew/lib/pkgconfig:$PKG_CONFIG_PATH"
export PATH="/opt/homebrew/bin:$PATH"

cd backend
source /opt/homebrew/Caskroom/miniconda/base/etc/profile.d/conda.sh
conda activate invoice_generator
python manage.py runserver
