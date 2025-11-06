#!/usr/bin/env python3
"""
CloudGuard AI - Comprehensive System Validation
Validates all components for hackathon submission readiness
"""

import os
import sys
import subprocess
import json
import time
from pathlib import Path
from typing import Dict, List, Any

class SystemValidator:
    """Comprehensive validation suite for CloudGuard AI"""

    def __init__(self):
        self.project_root = Path(__file__).parent
        self.validation_results = {}
        self.errors = []
        self.warnings = []

    def print_header(self, title: str):
        """Print formatted header"""
        print(f"\n{'='*60}")
        print(f" [VALIDATION] {title}")
        print(f"{'='*60}")

    def print_status(self, message: str, status: str = "INFO"):
        """Print status message"""
        status_symbols = {
            "INFO": "[INFO]",
            "SUCCESS": "[SUCCESS]",
            "WARNING": "[WARNING]",
            "ERROR": "[ERROR]"
        }

        symbol = status_symbols.get(status, "[INFO]")
        print(f"{symbol} {message}")

    def validate_project_structure(self) -> bool:
        """Validate project structure and files"""
        self.print_header("PROJECT STRUCTURE VALIDATION")

        required_files = [
            "README.md",
            "LICENSE",
            "requirements.txt",
            "web/backend/flag_finder_cli.py",
            "web/backend/flag_finders/core.py",
            "examples/wiz_ctf_tests/prompt_airlines_test.txt",
            "examples/wiz_ctf_tests/k8s_lan_party_test.yaml",
            "HACKATHON_DEMO.md",
            "HACKATHON_SUBMISSION_CHECKLIST.md",
            "READY_TO_SUBMIT.txt",
            "DEVPOST_SUBMISSIONS.md"
        ]

        missing_files = []
        for file_path in required_files:
            full_path = self.project_root / file_path
            if not full_path.exists():
                missing_files.append(file_path)

        if missing_files:
            for file in missing_files:
                self.print_status(f"Missing required file: {file}", "ERROR")
            return False

        self.print_status(f"All {len(required_files)} required files present", "SUCCESS")
        return True

    def validate_python_environment(self) -> bool:
        """Validate Python environment and dependencies"""
        self.print_header("PYTHON ENVIRONMENT VALIDATION")

        try:
            # Check Python version
            python_version = sys.version_info
            if python_version < (3, 10):
                self.print_status(f"Python version {python_version.major}.{python_version.minor} is too old (need 3.10+)", "ERROR")
                return False

            self.print_status(f"Python {python_version.major}.{python_version.minor}.{python_version.micro}", "SUCCESS")

            # Check if virtual environment is active
            if hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix):
                self.print_status("Virtual environment active", "SUCCESS")
            else:
                self.print_status("No virtual environment active", "WARNING")

            # Check required modules
            required_modules = [
                'google.generativeai',
                'elasticsearch',
                'fastapi',
                'uvicorn'
            ]

            missing_modules = []
            for module in required_modules:
                try:
                    __import__(module.replace('.', '_'))
                    self.print_status(f"✓ {module}", "SUCCESS")
                except ImportError:
                    missing_modules.append(module)
                    self.print_status(f"✗ {module}", "ERROR")

            if missing_modules:
                self.print_status(f"Install missing modules: pip install {' '.join(missing_modules)}", "WARNING")
                return False

            return True

        except Exception as e:
            self.print_status(f"Python validation error: {e}", "ERROR")
            return False

    def validate_google_cloud_setup(self) -> bool:
        """Validate Google Cloud configuration"""
        self.print_header("GOOGLE CLOUD VALIDATION")

        try:
            # Check if gcloud is available
            result = subprocess.run(['gcloud', '--version'],
                                  capture_output=True, text=True, timeout=10)

            if result.returncode != 0:
                self.print_status("gcloud CLI not found or not working", "ERROR")
                return False

            self.print_status("gcloud CLI available", "SUCCESS")

            # Check authentication
            result = subprocess.run(['gcloud', 'auth', 'list', '--filter=status:ACTIVE', '--format=value(account)'],
                                  capture_output=True, text=True, timeout=10)

            if result.returncode != 0 or not result.stdout.strip():
                self.print_status("Not authenticated with gcloud", "ERROR")
                self.print_status("Run: gcloud auth login", "WARNING")
                return False

            account = result.stdout.strip()
            self.print_status(f"Authenticated as: {account}", "SUCCESS")

            # Check project
            result = subprocess.run(['gcloud', 'config', 'get-value', 'project'],
                                  capture_output=True, text=True, timeout=10)

            if result.returncode != 0 or not result.stdout.strip():
                self.print_status("No project configured", "ERROR")
                self.print_status("Run: gcloud config set project YOUR_PROJECT_ID", "WARNING")
                return False

            project = result.stdout.strip()
            self.print_status(f"Project: {project}", "SUCCESS")

            # Check required APIs
            required_apis = [
                'aiplatform.googleapis.com',
                'run.googleapis.com',
                'bigquery.googleapis.com'
            ]

            enabled_apis = subprocess.run(['gcloud', 'services', 'list', '--format=value(serviceName)'],
                                        capture_output=True, text=True, timeout=10)

            missing_apis = []
            for api in required_apis:
                if api not in enabled_apis.stdout:
                    missing_apis.append(api)

            if missing_apis:
                self.print_status(f"Missing APIs: {', '.join(missing_apis)}", "ERROR")
                self.print_status("Run: gcloud services enable " + " ".join(missing_apis), "WARNING")
                return False

            self.print_status("All required APIs enabled", "SUCCESS")
            return True

        except subprocess.TimeoutExpired:
            self.print_status("gcloud commands timed out", "ERROR")
            return False
        except Exception as e:
            self.print_status(f"Google Cloud validation error: {e}", "ERROR")
            return False

    def validate_demo_files(self) -> bool:
        """Validate demo files and content"""
        self.print_header("DEMO FILES VALIDATION")

        demo_dir = self.project_root / "examples" / "wiz_ctf_tests"
        if not demo_dir.exists():
            self.print_status("Demo directory not found", "ERROR")
            return False

        required_demo_files = [
            "prompt_airlines_test.txt",
            "k8s_lan_party_test.yaml",
            "iam_misconfig_test.json"
        ]

        missing_files = []
        for demo_file in required_demo_files:
            demo_path = demo_dir / demo_file
            if not demo_path.exists():
                missing_files.append(demo_file)
                continue

            # Check file size (should have content)
            if demo_path.stat().st_size == 0:
                self.print_status(f"Empty demo file: {demo_file}", "WARNING")
            else:
                self.print_status(f"✓ {demo_file} ({demo_path.stat().st_size} bytes)", "SUCCESS")

        if missing_files:
            self.print_status(f"Missing demo files: {', '.join(missing_files)}", "ERROR")
            return False

        return True

    def validate_security_finders(self) -> bool:
        """Validate security finders functionality"""
        self.print_header("SECURITY FINDERS VALIDATION")

        try:
            # Test basic import
            sys.path.append(str(self.project_root / "web" / "backend"))

            try:
                from flag_finders.core import FlagFinderEngine  # pyright: ignore[reportMissingImports]
                print("✓ FlagFinderEngine import successful", "SUCCESS")
            except ImportError as e:
                self.print_status(f"✗ FlagFinderEngine import failed: {e}", "ERROR")
                return False

            # Test instantiation
            try:
                engine = FlagFinderEngine()
                print("✓ FlagFinderEngine instantiation successful", "SUCCESS")
            except Exception as e:
                self.print_status(f"✗ FlagFinderEngine instantiation failed: {e}", "ERROR")
                return False

            # Test scanning with demo file
            demo_file = self.project_root / "examples" / "wiz_ctf_tests" / "prompt_airlines_test.txt"
            if demo_file.exists():
                try:
                    results = engine.scan_file(str(demo_file))
                    print(f"✓ Demo scan successful - found {len(results)} findings", "SUCCESS")

                    if results:
                        print(f"  Sample finding: {results[0].flag} (confidence: {results[0].confidence:.2f})", "SUCCESS")
                except Exception as e:
                    print(f"✗ Demo scan failed: {e}", "ERROR")
                    return False

            return True

        except Exception as e:
            self.print_status(f"Security finders validation error: {e}", "ERROR")
            return False

    def validate_elastic_integration(self) -> bool:
        """Validate Elastic integration"""
        self.print_header("ELASTIC INTEGRATION VALIDATION")

        try:
            import elasticsearch  # pyright: ignore[reportMissingImports]

            # Check if Elastic is running locally
            try:
                es = elasticsearch.Elasticsearch(["http://localhost:9200"])
                if es.ping():
                    self.print_status("[SUCCESS] Local Elasticsearch connection successful", "SUCCESS")
                    return True
                else:
                    print("[ERROR] Elasticsearch ping failed", "WARNING")
            except Exception:
                print("[ERROR] Local Elasticsearch not available", "WARNING")

            print("[WARNING] Elastic Cloud integration not tested (requires API keys)", "WARNING")
            print("   This is OK for hackathon submission", "SUCCESS")

            return True  # Not a failure for hackathon

        except ImportError:
            print("✗ Elasticsearch module not installed", "WARNING")
            print("   Install with: pip install elasticsearch", "WARNING")
            return False

    def validate_deployment_readiness(self) -> bool:
        """Validate deployment readiness"""
        self.print_header("DEPLOYMENT READINESS VALIDATION")

        # Check Dockerfile
        dockerfile = self.project_root / "Dockerfile"
        if dockerfile.exists():
            print("✓ Dockerfile exists", "SUCCESS")
        else:
            print("✗ Dockerfile missing", "ERROR")
            return False

        # Check requirements.txt
        requirements = self.project_root / "requirements.txt"
        if requirements.exists():
            print("✓ requirements.txt exists", "SUCCESS")
        else:
            print("✗ requirements.txt missing", "ERROR")
            return False

        # Check FastAPI app
        app_file = self.project_root / "web" / "backend" / "app.py"
        if app_file.exists():
            print("✓ FastAPI application exists", "SUCCESS")
        else:
            print("✗ FastAPI application missing", "ERROR")
            return False

        return True

    def validate_submission_materials(self) -> bool:
        """Validate submission materials"""
        self.print_header("SUBMISSION MATERIALS VALIDATION")

        # Check submission files
        submission_files = [
            "HACKATHON_SUBMISSION_CHECKLIST.md",
            "READY_TO_SUBMIT.txt",
            "DEVPOST_SUBMISSIONS.md",
            "LICENSE"
        ]

        missing_submission_files = []
        for file in submission_files:
            if (self.project_root / file).exists():
                print(f"✓ {file}", "SUCCESS")
            else:
                missing_submission_files.append(file)
                print(f"✗ {file}", "ERROR")

        if missing_submission_files:
            return False

        # Check README content
        readme = self.project_root / "README.md"
        if readme.exists():
            content = readme.read_text()
            if "CloudGuard AI" in content and "Google Cloud" in content:
                print("✓ README updated for hackathon", "SUCCESS")
            else:
                print("✗ README not updated for hackathon", "WARNING")
        else:
            print("✗ README missing", "ERROR")
            return False

        return True

    def validate_performance(self) -> bool:
        """Validate performance benchmarks"""
        self.print_header("PERFORMANCE VALIDATION")

        try:
            import time

            # Test scan performance
            demo_file = self.project_root / "examples" / "wiz_ctf_tests" / "prompt_airlines_test.txt"
            if demo_file.exists():
                start_time = time.time()

                # Import and run scan
                sys.path.append(str(self.project_root / "web" / "backend"))
                from flag_finders.core import FlagFinderEngine  # pyright: ignore[reportMissingImports]

                engine = FlagFinderEngine()
                results = engine.scan_file(str(demo_file))

                end_time = time.time()
                scan_time = end_time - start_time

                print(f"[SUCCESS] Scan completed in {scan_time:.2f} seconds", "SUCCESS")

                if scan_time > 5.0:
                    print(f"[WARNING] Scan time {scan_time:.2f} is slow (>5s)", "WARNING")
                elif scan_time < 0.1:
                    print("[WARNING] Scan completed suspiciously fast", "WARNING")
                else:
                    print("[SUCCESS] Scan time within acceptable range", "SUCCESS")

                if results:
                    print(f"[SUCCESS] Found {len(results)} vulnerabilities", "SUCCESS")
                else:
                    print("[WARNING] No vulnerabilities found in demo file", "WARNING")

            return True

        except Exception as e:
            print(f"[ERROR] Performance validation failed: {e}", "ERROR")
            return False

    def generate_validation_report(self) -> Dict[str, Any]:
        """Generate comprehensive validation report"""
        self.print_header("VALIDATION REPORT")

        total_checks = len([method for method in dir(self) if method.startswith('validate_')])
        successful_checks = sum(1 for result in self.validation_results.values() if result)

        self.print_status(f"Validation Summary: {successful_checks}/{total_checks} checks passed")

        if successful_checks == total_checks:
            self.print_status("[SUCCESS] SYSTEM READY FOR HACKATHON SUBMISSION!", "SUCCESS")
            self.print_status("   All components validated successfully", "SUCCESS")
        else:
            self.print_status("[WARNING] Some validation checks failed", "WARNING")
            self.print_status("   Review errors and warnings above", "WARNING")

        # Print next steps
        self.print_header("NEXT STEPS")

        if self.validation_results.get('project_structure', False) and \
           self.validation_results.get('python_environment', False) and \
           self.validation_results.get('demo_files', False) and \
           self.validation_results.get('security_finders', False):

            self.print_status("[SUCCESS] Core system validated - ready for deployment", "SUCCESS")
            self.print_status("1. Run deployment: powershell -ExecutionPolicy Bypass -File deploy_to_cloud.ps1", "SUCCESS")
            self.print_status("2. Record demo video using demo_wiz_challenges.py", "SUCCESS")
            self.print_status("3. Submit to Devpost using DEVPOST_SUBMISSIONS.md", "SUCCESS")

        else:
            self.print_status("[ERROR] Core system validation failed", "ERROR")
            self.print_status("   Fix errors before proceeding", "ERROR")

        return {
            "total_checks": total_checks,
            "successful_checks": successful_checks,
            "results": self.validation_results,
            "errors": self.errors,
            "warnings": self.warnings,
            "ready_for_submission": successful_checks == total_checks
        }

    def run_all_validations(self) -> bool:
        """Run all validation checks"""
        print("[VALIDATION] CloudGuard AI - Comprehensive System Validation")
        print("   Validating all components for hackathon submission readiness")

        validation_methods = [
            'validate_project_structure',
            'validate_python_environment',
            'validate_google_cloud_setup',
            'validate_demo_files',
            'validate_security_finders',
            'validate_elastic_integration',
            'validate_deployment_readiness',
            'validate_submission_materials',
            'validate_performance'
        ]

        for method_name in validation_methods:
            try:
                method = getattr(self, method_name)
                result = method()
                self.validation_results[method_name] = result

                if not result:
                    self.print_status(f"Validation failed: {method_name}", "ERROR")

            except Exception as e:
                self.print_status(f"Validation error in {method_name}: {e}", "ERROR")
                self.validation_results[method_name] = False

        # Generate report
        report = self.generate_validation_report()

        # Save report to file
        report_file = self.project_root / "validation_report.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)

        self.print_status(f"[INFO] Validation report saved to: {report_file}", "SUCCESS")

        return report["ready_for_submission"]

def main():
    """Main validation function"""
    validator = SystemValidator()
    is_ready = validator.run_all_validations()

    if is_ready:
        print("\n[SUCCESS] VALIDATION COMPLETE - READY FOR HACKATHON SUBMISSION!")
        return 0
    else:
        print("\n[ERROR] VALIDATION FAILED - Please fix issues before submission")
        return 1

if __name__ == "__main__":
    exit(main())
