# InternAI - Database Backup and Restore Procedures

This guide provides concrete, verified instructions for managing, backing up, and restoring the InternAI database under both **MySQL 8.0** (Production) and **SQLite** (Development / Testing).

---

## 1. Production MySQL 8.0 Management

### A. Creating a Full Database Backup (`mysqldump`)
Run the following command in terminal or PowerShell to generate a timestamped compressed SQL dump of the entire database schema, stored procedures, and tables:

```bash
mysqldump -u root -p \
  --single-transaction \
  --quick \
  --lock-tables=false \
  --routines \
  --triggers \
  internai_db > internai_backup_$(date +%Y%m%d_%H%M%S).sql
```

*(On Windows PowerShell:)*
```powershell
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
mysqldump.exe -u root -p internai_db > "internai_backup_$timestamp.sql"
```

### B. Restoring from a Backup
To restore or migrate an existing backup into a fresh or existing MySQL instance:

1. Create the database if it doesn't already exist:
```bash
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS internai_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
```

2. Import the backup file:
```bash
mysql -u root -p internai_db < internai_backup_file.sql
```

### C. Seeding Initial Taxonomy and Master Data
If configuring a fresh environment without an existing database backup, use the master schema:
```bash
mysql -u root -p internai_db < database/schema.sql
```
And populate initial internship records:
```bash
python backend/init_db.py
```

---

## 2. Development / Fallback SQLite Management

InternAI includes built-in fallback resilience. When MySQL is unreachable or offline, the system safely operates on SQLite at `database/internai.db`.

### A. SQLite Backup
Because SQLite is self-contained in a single binary file, backups can be created safely while the server is running using the SQLite `.backup` API or copy command:

```powershell
Copy-Item database\internai.db "database\internai_backup_$(Get-Date -Format 'yyyyMMdd_HHmmss').db"
```

### B. SQLite Restore
```powershell
Copy-Item database\internai_backup_20261126.db database\internai.db
```

---

## 3. Automated Backup Cron Job (Linux Production Server)

For automated daily backups at 02:00 AM, add the following cron entry:

```cron
0 2 * * * /usr/bin/mysqldump -u internai_user -p'YourPassword' internai_db | gzip > /var/backups/internai/internai_db_$(date +\%F).sql.gz
```
