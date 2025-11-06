# Google Dorks OSINT System

## 🕵️ Overview

The Google Dorks OSINT (Open Source Intelligence) system provides a curated database of 31 Google Dork patterns for security reconnaissance and CTF challenges. This system applies dork-inspired search patterns to local files for flag discovery.

## ⚠️ Legal & Ethical Guidelines

### ✅ LEGAL USE
- Scanning **YOUR OWN** systems
- Authorized penetration testing
- CTF competitions
- Educational purposes with permission
- Security research on owned infrastructure

### ❌ ILLEGAL USE
- Unauthorized system access
- Exploiting found vulnerabilities
- Downloading confidential data
- Accessing systems without permission

**Remember**: The Computer Fraud and Abuse Act (CFAA) criminalizes unauthorized access. Always obtain explicit permission!

## 🎯 31 Google Dork Categories

### **Authentication & Access (6 dorks)**
1. Login pages
2. Admin panels
3. Authentication files
4. Password files
5. Configuration with credentials
6. Database credentials

### **Sensitive Files (7 dorks)**
7. Configuration files
8. Backup files
9. Log files
10. Environment variables
11. Database dumps
12. Private keys
13. Source code

### **Exposed Infrastructure (6 dorks)**
14. Directory listings
15. Webcams
16. Network devices
17. IoT devices
18. Cloud storage buckets
19. Jenkins/CI servers

### **Vulnerabilities (6 dorks)**
20. SQL error messages
21. PHP errors
22. Stack traces
23. Debug information
24. Version disclosure
25. Default installations

### **Documents & Data (6 dorks)**
26. Excel spreadsheets
27. PDF documents
28. Word documents
29. CVS files
30. Email addresses
31. Phone numbers

## 🚀 Quick Start

### Installation

```bash
pip install -r requirements_flag_finders.txt
```

### Command-Line Interface

```bash
# List all dorks
python osint_tools/dork_cli.py list

# Search by category
python osint_tools/dork_cli.py list --category authentication

# Generate search query
python osint_tools/dork_cli.py generate login_pages --domain example.com

# Export dorks
python osint_tools/dork_cli.py export dorks_database.json

# Show ethical guidelines
python osint_tools/dork_cli.py ethics
```

### Programmatic Usage

```python
from osint_tools.google_dorks import GoogleDorkDatabase, DorkScanner

# Load database
db = GoogleDorkDatabase()

# Get specific dork
dork = db.get_dork("login_pages")
print(f"Query: {dork.query}")
print(f"Description: {dork.description}")

# Search by category
auth_dorks = db.get_by_category(DorkCategory.AUTHENTICATION)

# Generate scanner
scanner = DorkScanner(db)
query = scanner.generate_query("admin_panels", domain="example.com")
```

## 📚 Google Dork Database

### Authentication & Access

#### 1. Login Pages
```
inurl:login OR intitle:"login page"
```
**Use case**: Find authentication endpoints

#### 2. Admin Panels
```
inurl:admin OR intitle:"admin panel" OR inurl:administrator
```
**Use case**: Discover administrative interfaces

#### 3. Authentication Files
```
filetype:htpasswd OR filetype:htaccess intext:AuthType
```
**Use case**: Apache authentication files

#### 4. Password Files
```
filetype:txt inurl:password OR filetype:xls password
```
**Use case**: Exposed password files

#### 5. Configuration with Credentials
```
filetype:conf intext:password OR filetype:cfg username
```
**Use case**: Configuration files with credentials

#### 6. Database Credentials
```
filetype:env DB_PASSWORD OR intext:"mysql_connect"
```
**Use case**: Database connection strings

### Sensitive Files

#### 7. Configuration Files
```
filetype:conf OR filetype:config OR filetype:cfg
```
**Use case**: Application configurations

#### 8. Backup Files
```
filetype:bak OR filetype:backup OR filetype:old OR filetype:~
```
**Use case**: Backup files with sensitive data

#### 9. Log Files
```
filetype:log OR inurl:"/logs/" OR ext:log
```
**Use case**: System and application logs

#### 10. Environment Variables
```
filetype:env OR ".env" OR "env.example"
```
**Use case**: Environment configuration files

#### 11. Database Dumps
```
filetype:sql OR "database dump" OR intext:"INSERT INTO"
```
**Use case**: SQL database exports

#### 12. Private Keys
```
filetype:pem OR filetype:key OR "PRIVATE KEY"
```
**Use case**: SSH keys, certificates

#### 13. Source Code
```
site:github.com OR site:gitlab.com password OR api_key
```
**Use case**: Code repositories with secrets

### Exposed Infrastructure

#### 14. Directory Listings
```
intitle:"index of /" OR "parent directory"
```
**Use case**: Open directory browsing

#### 15. Webcams
```
inurl:"view/view.shtml" OR intitle:"Live View / - AXIS"
```
**Use case**: Exposed security cameras

#### 16. Network Devices
```
intitle:"Router" OR intitle:"Switch" login
```
**Use case**: Network equipment interfaces

#### 17. IoT Devices
```
inurl:"/cgi-bin/" OR "IoT" device
```
**Use case**: Internet of Things devices

#### 18. Cloud Storage Buckets
```
site:s3.amazonaws.com OR site:blob.core.windows.net
```
**Use case**: Public cloud storage

#### 19. Jenkins/CI Servers
```
intitle:"Dashboard [Jenkins]" OR inurl:"/jenkins/"
```
**Use case**: Continuous integration servers

### Vulnerabilities

#### 20. SQL Error Messages
```
"SQL syntax" OR "mysql_fetch" OR "ORA-" OR "PostgreSQL"
```
**Use case**: SQL injection indicators

#### 21. PHP Errors
```
"Warning: mysql" OR "Fatal error" OR "PHP Parse error"
```
**Use case**: PHP misconfigurations

#### 22. Stack Traces
```
"Stack Trace" OR "Call Stack" OR "Exception"
```
**Use case**: Application errors

#### 23. Debug Information
```
"DEBUG" OR "VERBOSE" OR "TRACE" log
```
**Use case**: Verbose logging output

#### 24. Version Disclosure
```
"Powered by" OR "version" OR "running"
```
**Use case**: Software version information

#### 25. Default Installations
```
intitle:"Welcome to" OR "default installation" OR "test page"
```
**Use case**: Unfinished deployments

### Documents & Data

#### 26-31. File Types
```
filetype:xls OR filetype:xlsx    # Excel
filetype:pdf                     # PDFs
filetype:doc OR filetype:docx    # Word docs
filetype:csv                     # CSV files
intext:"@" email                 # Email addresses
intext:"+1" OR intext:"(555)"   # Phone numbers
```

## 🔍 Flag Finder Integration

The Google Dork Patterns finder (Finder 21) applies these patterns locally:

```python
from flag_finders.finder_21_google_dork_patterns import GoogleDorkPatternsFinder

finder = GoogleDorkPatternsFinder()
results = finder.scan("challenge.txt", file_content)

for result in results:
    print(f"Flag: {result.flag}")
    print(f"Pattern: {result.metadata['dork_pattern']}")
    print(f"Context: {result.context}")
```

### Local Pattern Matching

Instead of querying Google, we apply dork-inspired patterns to local files:

1. **Extract keywords** from dork queries
2. **Build regex patterns** for each dork
3. **Search file content** for matching contexts
4. **Extract flags** from matched regions

## 🛠️ DorkScanner API

### Generate Queries

```python
scanner = DorkScanner(db)

# Basic query
query = scanner.generate_query("login_pages")

# With domain filter
query = scanner.generate_query("admin_panels", domain="example.com")

# With file type
query = scanner.generate_query("password_files", filetype="txt")

# Exclude terms
query = scanner.generate_query(
    "config_files",
    exclude_terms=["example", "test"]
)
```

### Batch Queries

```python
# Get all authentication dorks
auth_dorks = db.get_by_category(DorkCategory.AUTHENTICATION)

for dork in auth_dorks:
    query = scanner.generate_query(dork.dork_id, domain="target.com")
    print(f"{dork.name}: {query}")
```

## 📊 Categories

```python
from osint_tools.google_dorks import DorkCategory

# Available categories
DorkCategory.AUTHENTICATION      # Login & access
DorkCategory.SENSITIVE_FILES     # Configs, backups
DorkCategory.EXPOSED_INFRASTRUCTURE  # Devices, servers
DorkCategory.VULNERABILITIES     # Errors, misconfigs
DorkCategory.DOCUMENTS           # Files & data
```

## 🔐 Security Best Practices

### Responsible Disclosure

If you find vulnerabilities using these dorks:

1. **Document** the vulnerability
2. **Notify** the affected organization
3. **Wait** for their response (typically 90 days)
4. **Do NOT exploit** the vulnerability
5. **Do NOT publish** until resolved

### Rate Limiting

When using dorks (if ever querying search engines):

```python
import time

for dork in dorks:
    query = scanner.generate_query(dork.dork_id)
    # Add delays between requests
    time.sleep(5)  # 5 second delay
    # Make request...
```

### Legal Compliance

- **Check** local laws and regulations
- **Obtain** written authorization
- **Document** your scope and methodology
- **Respect** robots.txt and terms of service
- **Report** findings responsibly

## 🧪 Testing & Validation

```bash
# Test dork database
pytest test_google_dorks.py -v

# Validate all dorks
python osint_tools/dork_cli.py validate

# Check for duplicates
python osint_tools/dork_cli.py check-duplicates
```

## 📚 Examples

### CTF Challenge Reconnaissance

```python
# Local file analysis (safe for CTF)
finder = GoogleDorkPatternsFinder()

# Scan challenge files
for file_path in challenge_files:
    results = finder.scan_file(file_path)
    for result in results:
        if result.confidence > 0.7:
            print(f"Potential flag: {result.flag}")
```

### Security Audit (Authorized)

```python
# Generate audit queries (use with permission!)
db = GoogleDorkDatabase()
scanner = DorkScanner(db)

# Generate report
with open("audit_queries.txt", "w") as f:
    for category in DorkCategory:
        dorks = db.get_by_category(category)
        f.write(f"\n## {category.value}\n\n")
        for dork in dorks:
            query = scanner.generate_query(
                dork.dork_id,
                domain="authorized-target.com"
            )
            f.write(f"- {dork.name}: `{query}`\n")
```

## 🔗 Resources

### Learning
- [Google Hacking Database](https://www.exploit-db.com/google-hacking-database)
- [OSINT Framework](https://osintframework.com/)
- [Google Search Operators](https://support.google.com/websearch/answer/2466433)

### Tools
- **Metagoofil**: Metadata extraction
- **theHarvester**: Email/domain gathering
- **Recon-ng**: OSINT framework
- **SpiderFoot**: Automated OSINT

### Legal References
- [Computer Fraud and Abuse Act (CFAA)](https://www.law.cornell.edu/uscode/text/18/1030)
- [GDPR](https://gdpr.eu/)
- [Responsible Disclosure Guidelines](https://www.bugcrowd.com/resources/responsible-disclosure/)

## 🎓 Educational Use

This system is designed for:
- **Learning** OSINT techniques
- **Understanding** information exposure
- **Practicing** reconnaissance skills
- **Competing** in CTF events

## 🤝 Contributing

Add new dorks:

```python
# In google_dorks.py
dorks.append(GoogleDork(
    dork_id="new_dork",
    name="New Dork Name",
    query="your dork query here",
    description="What this dork finds",
    category=DorkCategory.YOUR_CATEGORY,
    risk_level="medium",
    example_use_case="When to use it"
))
```

## 📞 Support

- Documentation: This file
- Examples: See `examples/osint/`
- Issues: Report responsibly
- Community: CTF Discord servers

---

**Use OSINT Responsibly! 🕵️‍♀️**

*"With great power comes great responsibility"*
