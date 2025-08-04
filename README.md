# QlikSense License Cleaner

Automated tool for deallocating unused Analyzer licenses in QlikSense On-Premise.

## 📋 Description

The QlikSense License Cleaner is a Python-based solution that automatically identifies and deallocates licenses from inactive users in QlikSense On-Premise. The tool uses the QRS API to monitor user activity and remove unused licenses after a configurable period.

## ✨ Features

- 🔍 **Automatic identification** of inactive users
- 🎫 **Support for multiple license types** (Analyzer, Professional)
- 🔒 **Secure authentication** via certificates or Windows credentials
- 🚫 **Exclusion lists** for critical users/domains
- 🧪 **Dry-run mode** for simulation without changes
- 📊 **Detailed reports** with JSON export
- 📝 **Structured logging system** with rotation
- ⚙️ **Flexible configuration** via YAML file

## 🛠️ Prerequisites

- Python 3.7+
- Access to QlikSense QRS API
- Authentication certificates or Windows credentials
- Permissions to manage licenses in QlikSense

## 📦 Installation

1. Clone or download the project files
2. Install dependencies:

```bash
pip install -r requirements.txt
```

## ⚙️ Configuration

1. Edit the `config.yaml` file with your information:

```yaml
qliksense:
  server_url: "https://your-qlik-server.com"
  qrs_port: 4242
  certificates:
    client_cert: "path/to/client.crt"
    client_key: "path/to/client.key"
    ca_cert: "path/to/ca.crt"

license_cleanup:
  inactive_days: 30
  license_types:
    - "analyzer"
  excluded_users:
    - "admin"
    - "service_account"
  dry_run: true
```

2. Configure authentication certificates or Windows credentials

## 🚀 Usage

### Basic execution

```bash
python qlik_license_cleaner.py
```

### Available options

```bash
# Connection test
python qlik_license_cleaner.py --test-connection

# Dry-run mode (simulation)
python qlik_license_cleaner.py --dry-run

# Configure inactive days
python qlik_license_cleaner.py --inactive-days 45

# Specify license types
python qlik_license_cleaner.py --license-types analyzer --license-types professional

# Export results
python qlik_license_cleaner.py --export results.json

# Detailed output
python qlik_license_cleaner.py --verbose

# Custom configuration file
python qlik_license_cleaner.py --config my_config.yaml
```

### Script execution

```bash
chmod +x run_cleaner.sh
./run_cleaner.sh
```

## 📊 Example Output

```
🚀 QlikSense License Cleaner
📁 Configuration: config.yaml
🔧 Dry-run mode: Yes
📅 Inactive days: 30
🎫 License types: analyzer

🔄 Executing license cleanup...

============================================================
EXECUTION SUMMARY
============================================================
🔍 DRY-RUN MODE - Simulation only

📊 Licenses checked: 150
👤 Inactive users found: 12
🎯 Licenses that would be deallocated: 12

📋 Users that would be affected:
  🟡 user1@DOMAIN (analyzer, 45 days inactive)
  🟡 user2@DOMAIN (analyzer, 62 days inactive)
  ...
============================================================
```

## 🔄 Automation

### Cron Scheduling (Linux)

```bash
# Run daily at 2:00 AM
0 2 * * * /usr/bin/python3 /path/to/qlik_license_cleaner.py

# Run weekly with report
0 2 * * 1 /usr/bin/python3 /path/to/qlik_license_cleaner.py --export /path/to/reports/weekly_$(date +\%Y-\%m-\%d).json
```

### Task Scheduler (Windows)

1. Open Task Scheduler
2. Create Basic Task
3. Configure to run: `python qlik_license_cleaner.py`
4. Set desired frequency

## 📁 File Structure

```
QlikLicenseCleaner/
├── config.yaml              # Main configuration
├── qlik_license_cleaner.py   # Main script
├── qrs_client.py            # QRS API client
├── license_manager.py       # Management logic
├── logger_config.py         # Logging configuration
├── requirements.txt         # Python dependencies
├── run_cleaner.sh          # Execution script
├── README.md               # This documentation
└── logs/                   # Log directory
```

## 🔧 Advanced Configuration

### SSL Certificates

For environments with self-signed certificates:

```yaml
qliksense:
  verify_ssl: false  # Disable SSL verification
```

### Custom Filters

```yaml
license_cleanup:
  excluded_users:
    - "admin"
    - "service_*"     # Wildcard support
  excluded_domains:
    - "SYSTEM"
    - "SERVICE"
```

### Detailed Logging

```yaml
logging:
  level: "DEBUG"
  file: "logs/cleaner_debug.log"
  max_file_size: "50MB"
  backup_count: 10
```

## 🛡️ Security

- ✅ Client certificate authentication
- ✅ Complete audit logs
- ✅ Mandatory dry-run mode in production
- ✅ Exclusion lists for critical users
- ✅ Permission validation before execution

## 🐛 Troubleshooting

### Connection Error

```
❌ Failed to connect to QRS API
```

**Solutions:**
- Verify server URL and port
- Validate authentication certificates
- Confirm network connectivity
- Test with `--test-connection`

### Permission Error

```
❌ Error 403 - Access denied
```

**Solutions:**
- Check user/certificate permissions
- Confirm QMC access
- Validate QlikSense security rules

### No Users Found

```
⚠️ No inactive users found
```

**Checks:**
- Confirm configured inactivity period
- Verify allocated licenses exist
- Review exclusion filters

## 📈 Monitoring

### Important Metrics

- Number of licenses checked
- Inactive users identified
- Successfully deallocated licenses
- Execution error rate

### Recommended Alerts

- QRS API connection failures
- High number of licenses to deallocate
- Recurring execution errors

## 🤝 Contributing

To contribute improvements:

1. Fork the project
2. Create feature branch (`git checkout -b feature/new-functionality`)
3. Commit changes (`git commit -am 'Add new functionality'`)
4. Push to branch (`git push origin feature/new-functionality`)
5. Open Pull Request

## 📄 License

This project is distributed under the MIT license. See `LICENSE` file for details.

## 📞 Support

For questions or issues:
- Check the troubleshooting section
- Review execution logs
- Open issue in project repository

---

**⚠️ Important:** Always test in development environment before using in production. Dry-run mode is highly recommended to validate behavior before actual execution.