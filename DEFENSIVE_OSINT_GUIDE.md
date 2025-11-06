# Defensive OSINT & Google Dorking Guide

## ⚖️ Legal Framework

### ✅ **LEGAL Uses:**
1. **Auditing YOUR OWN infrastructure** - Find exposed assets on domains you own
2. **With explicit written permission** - Pentesting contracts, bug bounty programs
3. **Defensive security** - Protecting your organization
4. **Educational research** - Learning on authorized lab environments

### ❌ **ILLEGAL Uses:**
1. Unauthorized access to systems (Computer Fraud and Abuse Act - CFAA)
2. Exploiting discovered vulnerabilities without permission
3. Accessing or downloading confidential information
4. Scanning third-party domains without authorization

**Penalty:** Up to 10 years in prison + fines under CFAA

---

## 🎯 Purpose: Defensive Discovery

Google Dorking (GHDB) for **defensive purposes** means finding YOUR OWN exposed assets before attackers do.

### Common Exposures to Find:

| Exposure Type | Risk Level | Example Dork |
|---------------|------------|--------------|
| Exposed directories | MEDIUM | `site:yourdomain.com intitle:"index of"` |
| Config files (.env) | CRITICAL | `site:yourdomain.com filetype:env` |
| Backup files | HIGH | `site:yourdomain.com filetype:bak` |
| Database dumps | CRITICAL | `site:yourdomain.com filetype:sql` |
| API keys | CRITICAL | `site:yourdomain.com "api_key"` |
| Git repositories | CRITICAL | `site:yourdomain.com inurl:.git` |
| Log files | MEDIUM | `site:yourdomain.com filetype:log` |
| Error pages | LOW | `site:yourdomain.com intitle:"error"` |

---

## 🛠️ Using the Defensive OSINT Module

### Step 1: Configure Authorized Domains

```python
from security.defensive_osint import DefensiveOSINT

# Only add domains YOU OWN or have written permission to audit
authorized_domains = [
    'your-ctf-site.com',
    'your-company.org'
]

osint = DefensiveOSINT(authorized_domains)
```

### Step 2: Generate Audit Checklist

```python
# Generate checklist for your domain
checklist = osint.generate_audit_checklist('your-ctf-site.com')

# Export as Markdown report
report = osint.export_audit_report('your-ctf-site.com', 'markdown')

# Save to file
with open('audit_report.md', 'w') as f:
    f.write(report)
```

### Step 3: Manual Execution (REQUIRED)

**DO NOT automate Google queries** - This violates Google's Terms of Service.

1. Copy each dork query from the report
2. Paste into Google Search manually
3. Review results for exposed assets
4. Document findings
5. Remediate immediately

---

## 🔒 Immediate Remediation Steps

### If You Find Exposed Config Files (.env, .config):

**Severity:** CRITICAL

**Immediate Actions:**
1. Remove files from web root immediately
2. Rotate ALL exposed credentials (database, API keys, etc.)
3. Add to `.gitignore` if using Git
4. Block in web server config:
   ```apache
   # Apache
   <FilesMatch "\\.(env|config|bak|old)$">
       Require all denied
   </FilesMatch>
   ```
   ```nginx
   # Nginx
   location ~ \\.(env|config|bak|old)$ {
       deny all;
   }
   ```

**Long-term:**
- Use environment variables instead of files
- Implement secrets management (HashiCorp Vault, AWS Secrets Manager)
- Add pre-commit hooks to prevent secret commits

### If You Find Exposed Directories:

**Severity:** MEDIUM

**Immediate Actions:**
1. Disable directory listing:
   ```apache
   # Apache
   Options -Indexes
   ```
   ```nginx
   # Nginx
   autoindex off;
   ```
2. Add `index.html` to all directories
3. Verify no sensitive files in listed directories

### If You Find Exposed .git Directory:

**Severity:** CRITICAL

**Immediate Actions:**
1. Remove `.git` directory from web root
2. Add redirect in web server:
   ```apache
   # Apache
   RedirectMatch 404 /\\.git
   ```
3. Review commit history for secrets
4. Rotate any credentials found in history
5. Consider using tools like `git-secrets` to scan history

**Long-term:**
- Deploy from clean builds, not git checkouts
- Use CI/CD pipelines
- Implement `git-secrets` pre-commit hooks

### If You Find Exposed Database Dumps:

**Severity:** CRITICAL

**Immediate Actions:**
1. Remove SQL dumps immediately
2. Rotate all database credentials
3. Review data for PII/sensitive information
4. Notify affected users if required (GDPR, state laws)
5. File internal security incident report

**Long-term:**
- Never store dumps in web-accessible locations
- Use private cloud storage (S3 with proper ACLs)
- Encrypt backups at rest
- Implement database access logging

---

## 📚 Educational Resources

### Recommended Reading:
1. **"Google Hacking for Penetration Testers"** - Johnny Long
2. **Exploit-DB GHDB:** https://www.exploit-db.com/google-hacking-database
3. **OWASP Testing Guide:** https://owasp.org/www-project-web-security-testing-guide/

### Practice Environments (Legal):
1. **DVWA** (Damn Vulnerable Web Application)
2. **WebGoat** (OWASP training app)
3. **HackTheBox** (Authorized pen-testing platform)
4. **TryHackMe** (Legal security training)

### Automated Tools (Use Responsibly):
- **Google Hacking Tool (GHT)** - Automates dorks (use only on authorized domains)
- **DorkScanner** - Python-based scanner (authorized use only)
- **Recon-ng** - OSINT framework
- **theHarvester** - Email/subdomain gathering

---

## 🎓 CTF Integration

### Option 1: Defensive Challenge (Recommended)

Create a CTF challenge where participants:
1. Receive a "company domain" (lab environment you own)
2. Use Google Dorks to find intentionally planted exposures
3. Document findings
4. Provide remediation recommendations

**Grading Criteria:**
- Completeness of findings (40 pts)
- Quality of dork queries used (30 pts)
- Remediation recommendations (30 pts)

### Option 2: Admin Tool

Add OSINT audit to admin dashboard:
1. Admin enters their CTF domain
2. Tool generates audit checklist
3. Exports report with remediation steps

---

## 🚨 Red Flags to Watch For

Signs someone may be using Google Dorking **maliciously**:

1. **Unauthorized scanning** - Running dorks on domains they don't own
2. **Exploitation attempts** - Accessing exposed files/systems
3. **Automation at scale** - Bulk scanning without permission
4. **No disclosure** - Finding vulnerabilities but not reporting them
5. **Data theft** - Downloading exposed databases/files

**If you witness this:**
- Report to organization's security team
- Document evidence
- Do not participate or assist

---

## ✅ Responsible Disclosure Process

If you find a vulnerability on someone else's site **accidentally**:

1. **Do NOT exploit it**
2. **Do NOT download data**
3. **Do NOT share publicly**
4. **DO contact the organization:**
   - security@domain.com
   - Through bug bounty platform (HackerOne, Bugcrowd)
   - CERT coordination
5. **Provide:**
   - Description of issue
   - Steps to reproduce
   - Potential impact
   - Recommendation for fix
6. **Wait for response** (give them time to fix)
7. **Follow coordinated disclosure timeline**

---

## 📊 Defensive OSINT Workflow

```
┌─────────────────────────────────────────┐
│  1. Identify Authorized Domains         │
│     (Domains you own/have permission)   │
└─────────────────┬───────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────┐
│  2. Generate Dork Queries               │
│     (Using defensive_osint.py)          │
└─────────────────┬───────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────┐
│  3. Manual Execution                    │
│     (Copy/paste queries into Google)    │
└─────────────────┬───────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────┐
│  4. Document Findings                   │
│     (Screenshot, record URLs)           │
└─────────────────┬───────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────┐
│  5. Immediate Remediation               │
│     (Remove exposures, rotate creds)    │
└─────────────────┬───────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────┐
│  6. Long-term Hardening                 │
│     (Process changes, tooling)          │
└─────────────────────────────────────────┘
```

---

## 🔐 Prevention Best Practices

### Web Server Hardening:
1. **Disable directory listing**
2. **Block sensitive file extensions** (.env, .bak, .git, .sql)
3. **Use robots.txt** (but don't rely on it for security!)
4. **Implement proper access controls**
5. **Regular security audits**

### Development Practices:
1. **Never commit secrets to Git**
2. **Use .gitignore properly**
3. **Implement pre-commit hooks** (git-secrets, trufflehog)
4. **Use environment variables**
5. **Secrets management solutions**

### Deployment Practices:
1. **Deploy from clean builds**
2. **Use CI/CD pipelines**
3. **Separate production from source**
4. **Regular vulnerability scanning**
5. **Monitor for exposures**

---

## 📝 Sample Audit Report Template

```markdown
# Defensive OSINT Audit Report

**Domain:** your-domain.com
**Date:** 2025-10-21
**Auditor:** Security Team
**Authorization:** Domain owner audit

## Findings

### 1. Exposed Directory Listings
**Severity:** MEDIUM
**Query:** site:your-domain.com intitle:"index of"
**Findings:**
- /backup/ directory exposed
- /uploads/ directory exposed
**Remediation:**
- [ ] Disable directory listing
- [ ] Add index.html to directories
- [ ] Move sensitive files

### 2. Exposed Configuration Files
**Severity:** CRITICAL
**Query:** site:your-domain.com filetype:env
**Findings:**
- .env file found at /api/.env
**Remediation:**
- [x] Removed .env file
- [x] Rotated database credentials
- [x] Rotated API keys
- [ ] Add blocking rule to web server

## Summary
- Total findings: 2
- Critical: 1
- High: 0
- Medium: 1
- Remediated: 1
- Pending: 1
```

---

**Remember:** The goal is to find YOUR OWN exposures before attackers do. Always operate within legal and ethical boundaries.

**Questions?** Contact your security team or consult legal counsel before performing any security testing.
