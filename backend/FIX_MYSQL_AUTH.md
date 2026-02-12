# Fix MySQL Authentication for MySQL 9.0+

## Problem
MySQL 9.3.0 removed support for `mysql_native_password` authentication plugin. Your database user needs to use `caching_sha2_password` instead.

## Solution

### Option 1: Run the fix script (Recommended)
```bash
cd backend
./fix_mysql_auth.sh
```

### Option 2: Manual fix via MySQL command line

1. **Connect to MySQL as root:**
   ```bash
   mysql -u root -p
   ```

2. **Update the user authentication method:**
   ```sql
   ALTER USER 'awsspycamera'@'localhost' IDENTIFIED WITH caching_sha2_password BY 'your_password';
   FLUSH PRIVILEGES;
   ```

3. **Verify the change:**
   ```sql
   SELECT user, host, plugin FROM mysql.user WHERE user = 'awsspycamera';
   ```
   
   You should see `caching_sha2_password` in the plugin column.

4. **Exit MySQL:**
   ```sql
   exit;
   ```

### Option 3: If you don't know the password

If you need to reset the password:

```sql
ALTER USER 'awsspycamera'@'localhost' IDENTIFIED WITH caching_sha2_password BY 'new_password';
FLUSH PRIVILEGES;
```

Then update your `.env` file with the new password.

## After fixing

Restart your Django server:
```bash
cd backend
./start_server.sh
```

The database connection should now work without the authentication plugin error.

