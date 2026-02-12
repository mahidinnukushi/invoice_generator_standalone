#!/bin/bash
# Script to fix MySQL authentication for MySQL 9.0+
# This updates the database user to use caching_sha2_password instead of mysql_native_password

echo "🔧 Fixing MySQL authentication for MySQL 9.0+"
echo ""
echo "This script will update your MySQL user to use caching_sha2_password"
echo "which is the default authentication method in MySQL 8.0+ and required in MySQL 9.0+"
echo ""
echo "You'll need to provide your MySQL root password"
echo ""

# Read database credentials from .env file if it exists
if [ -f .env ]; then
    DB_USER=$(grep "^DB_USER=" .env | cut -d '=' -f2 | tr -d '"' | tr -d "'")
    DB_NAME=$(grep "^DB_NAME=" .env | cut -d '=' -f2 | tr -d '"' | tr -d "'")
    DB_PASSWORD=$(grep "^DB_PASSWORD=" .env | cut -d '=' -f2 | tr -d '"' | tr -d "'")
    
    if [ -n "$DB_USER" ] && [ -n "$DB_PASSWORD" ]; then
        echo "Found database credentials from .env file:"
        echo "  User: $DB_USER"
        echo "  Database: $DB_NAME"
        echo ""
        echo "Updating MySQL user authentication method..."
        
        mysql -u root -p <<EOF
ALTER USER '$DB_USER'@'localhost' IDENTIFIED WITH caching_sha2_password BY '$DB_PASSWORD';
FLUSH PRIVILEGES;
SELECT user, host, plugin FROM mysql.user WHERE user = '$DB_USER';
EOF
        
        if [ $? -eq 0 ]; then
            echo ""
            echo "✅ MySQL user authentication updated successfully!"
            echo "   The user '$DB_USER' now uses caching_sha2_password"
        else
            echo ""
            echo "❌ Failed to update MySQL user. Please run manually:"
            echo "   mysql -u root -p"
            echo "   Then run:"
            echo "   ALTER USER '$DB_USER'@'localhost' IDENTIFIED WITH caching_sha2_password BY 'your_password';"
            echo "   FLUSH PRIVILEGES;"
        fi
    else
        echo "⚠️  Could not find DB_USER or DB_PASSWORD in .env file"
        echo "Please update manually:"
        echo "   mysql -u root -p"
        echo "   ALTER USER 'your_username'@'localhost' IDENTIFIED WITH caching_sha2_password BY 'your_password';"
        echo "   FLUSH PRIVILEGES;"
    fi
else
    echo "⚠️  No .env file found. Please update manually:"
    echo "   mysql -u root -p"
    echo "   ALTER USER 'your_username'@'localhost' IDENTIFIED WITH caching_sha2_password BY 'your_password';"
    echo "   FLUSH PRIVILEGES;"
fi

