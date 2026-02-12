-- Fix MySQL authentication for MySQL 9.0+
-- Run this script to update your MySQL user to use caching_sha2_password
-- 
-- Usage: mysql -u root -p < fix_mysql_auth.sql
-- Or: mysql -u root -p -e "ALTER USER 'your_username'@'localhost' IDENTIFIED WITH caching_sha2_password BY 'your_password';"

-- Replace 'your_username' and 'your_password' with your actual database credentials
-- Example:
-- ALTER USER 'invoice_user'@'localhost' IDENTIFIED WITH caching_sha2_password BY 'your_password';
-- FLUSH PRIVILEGES;

-- To check current authentication method:
-- SELECT user, host, plugin FROM mysql.user WHERE user = 'your_username';

