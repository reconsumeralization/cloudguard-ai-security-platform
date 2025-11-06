#!/usr/bin/env python3
"""
CloudGuard AI - Hackathon Compliance Verification
Ensures submission meets all Google Cloud AI Accelerate requirements
"""

import os
import sys
import json
import subprocess
from pathlib import Path
from typing import Dict, List, Any

class HackathonComplianceChecker:
    """Comprehensive compliance checker for hackathon submission"""

    def __init__(self):
        self.project_root = Path(__file__).parent
        self.compliance_results = {}
        self.critical_issues = []
        self.warnings = []

    def check_essential_files(self) -> bool:
        """Check for all essential submission files"""
        print("\n[CHECK] CHECKING ESSENTIAL FILES...")

        essential_files = [
            "README.md",
            "LICENSE",
            "requirements.txt",
            "web/backend/flag_finder_cli.py",
            "web/backend/flag_finders/core.py",
            "examples/wiz_ctf_tests/prompt_airlines_test.txt",
            "examples/wiz_ctf_tests/k8s_lan_party_test.yaml",
            "HACKATHON_DEMO.md",
            "READY_TO_SUBMIT.txt",
            "DEVPOST_SUBMISSIONS.md"
        ]

        missing_files = []
        for file_path in essential_files:
            full_path = self.project_root / file_path
            if full_path.exists():
                print(f"✅ {file_path}")
            else:
                missing_files.append(file_path)
                print(f"❌ {file_path}")

        if missing_files:
            self.critical_issues.append(f"Missing essential files: {', '.join(missing_files)}")
            return False

        print("✅ All essential files present")
        return True

    def check_license_compliance(self) -> bool:
        """Check license requirements"""
        print("\n🔍 CHECKING LICENSE COMPLIANCE...")

        license_file = self.project_root / "LICENSE"
        if not license_file.exists():
            self.critical_issues.append("MIT License file missing")
            return False

        content = license_file.read_text()
        if "MIT License" not in content:
            self.critical_issues.append("LICENSE file doesn't contain MIT License")
            return False

        print("✅ MIT License properly configured")
        return True

    def check_google_cloud_integration(self) -> bool:
        """Verify Google Cloud AI integration"""
        print("\n🔍 CHECKING GOOGLE CLOUD AI INTEGRATION...")

        # Check for Google Cloud dependencies
        requirements = self.project_root / "requirements.txt"
        if requirements.exists():
            content = requirements.read_text()
            google_deps = ["google-cloud-aiplatform", "google-generativeai", "google-cloud-bigquery"]

            for dep in google_deps:
                if dep in content:
                    print(f"✅ {dep} dependency found")
                else:
                    self.warnings.append(f"Google Cloud dependency {dep} not found in requirements")

        # Check for actual Google Cloud usage in code
        import os
        google_usage = False

        # Check Python files for Google Cloud imports
        for py_file in self.project_root.rglob("*.py"):
            try:
                file_content = py_file.read_text()
                if any(import_name in file_content for import_name in [
                    "google.generativeai", "google.cloud.aiplatform",
                    "google.cloud.bigquery", "vertexai"
                ]):
                    print(f"✅ Google Cloud integration found in {py_file.name}")
                    google_usage = True
                    break
            except:
                continue

        if not google_usage:
            self.critical_issues.append("No Google Cloud AI integration found in code")
            return False

        print("✅ Google Cloud AI integration verified")
        return True

    def check_elastic_integration(self) -> bool:
        """Verify Elastic integration"""
        print("\n🔍 CHECKING ELASTIC INTEGRATION...")

        elastic_usage = False

        # Check for Elastic dependencies
        requirements = self.project_root / "requirements.txt"
        if requirements.exists():
            content = requirements.read_text()
            if "elasticsearch" in content:
                print("✅ Elasticsearch dependency found")
                elastic_usage = True
            else:
                self.warnings.append("Elasticsearch dependency not found in requirements")

        # Check for Elastic usage in code
        for py_file in self.project_root.rglob("*.py"):
            try:
                file_content = py_file.read_text()
                if "elasticsearch" in file_content.lower():
                    print(f"✅ Elastic integration found in {py_file.name}")
                    elastic_usage = True
                    break
            except:
                continue

        if not elastic_usage:
            self.critical_issues.append("No Elastic integration found in code")
            return False

        print("✅ Elastic integration verified")
        return True

    def check_conversational_interface(self) -> bool:
        """Verify conversational/agent-based interface"""
        print("\n🔍 CHECKING CONVERSATIONAL INTERFACE...")

        conversational_found = False

        # Look for conversational AI implementation
        for py_file in self.project_root.rglob("*.py"):
            try:
                file_content = py_file.read_text()
                if any(term in file_content.lower() for term in [
                    "conversational", "assistant", "chat", "dialog",
                    "gemini_assistant", "ai assistant"
                ]):
                    print(f"✅ Conversational interface found in {py_file.name}")
                    conversational_found = True
                    break
            except:
                continue

        if not conversational_found:
            self.warnings.append("Conversational interface not clearly implemented")
            return False

        print("✅ Conversational interface verified")
        return True

    def check_platform_compatibility(self) -> bool:
        """Check platform requirements"""
        print("\n🔍 CHECKING PLATFORM COMPATIBILITY...")

        # Check if it's web-based (required)
        web_platform = False

        # Look for web framework usage
        for py_file in self.project_root.rglob("*.py"):
            try:
                file_content = py_file.read_text()
                if any(framework in file_content.lower() for framework in [
                    "fastapi", "flask", "django", "web", "api", "http"
                ]):
                    print(f"✅ Web platform found in {py_file.name}")
                    web_platform = True
                    break
            except:
                continue

        # Check requirements for web frameworks
        requirements = self.project_root / "requirements.txt"
        if requirements.exists():
            content = requirements.read_text()
            if "fastapi" in content:
                print("✅ FastAPI web framework confirmed")
                web_platform = True

        if not web_platform:
            self.warnings.append("Web platform not clearly implemented")
            return False

        print("✅ Web platform verified")
        return True

    def check_demo_video_requirements(self) -> bool:
        """Check demo video requirements"""
        print("\n🔍 CHECKING DEMO VIDEO REQUIREMENTS...")

        video_guide = self.project_root / "VIDEO_RECORDING_GUIDE.md"
        if video_guide.exists():
            print("✅ Video recording guide exists")

            content = video_guide.read_text()
            if "3 minutes" in content and "YouTube" in content:
                print("✅ Video requirements documented")
                return True
            else:
                self.warnings.append("Video guide doesn't mention 3-minute limit or YouTube")
                return False
        else:
            self.warnings.append("VIDEO_RECORDING_GUIDE.md missing")
            return False

    def check_submission_text(self) -> bool:
        """Check Devpost submission text"""
        print("\n🔍 CHECKING DEVPOST SUBMISSION TEXT...")

        devpost_file = self.project_root / "DEVPOST_SUBMISSIONS.md"
        if not devpost_file.exists():
            self.critical_issues.append("DEVPOST_SUBMISSIONS.md missing")
            return False

        content = devpost_file.read_text()

        # Check for required sections
        required_sections = [
            "Elastic Challenge",
            "Google Cloud",
            "Elastic",
            "Technology Stack",
            "What You Learned"
        ]

        missing_sections = []
        for section in required_sections:
            if section not in content:
                missing_sections.append(section)

        if missing_sections:
            self.critical_issues.append(f"Missing Devpost sections: {', '.join(missing_sections)}")
            return False

        print("✅ Devpost submission text complete")
        return True

    def check_no_competing_services(self) -> bool:
        """Verify no competing cloud services used"""
        print("\n🔍 CHECKING NO COMPETING SERVICES...")

        # Check requirements for competing services
        requirements = self.project_root / "requirements.txt"
        if requirements.exists():
            content = requirements.read_text()

            competing_services = [
                "boto3",  # AWS
                "azure",  # Azure
                "openai", # Direct OpenAI (not through Google Cloud)
            ]

            found_competing = []
            for service in competing_services:
                if service in content.lower():
                    found_competing.append(service)

            if found_competing:
                self.critical_issues.append(f"Competing services found: {', '.join(found_competing)}")
                return False

        # Check code for competing services
        for py_file in self.project_root.rglob("*.py"):
            try:
                file_content = py_file.read_text()
                if any(service in file_content.lower() for service in [
                    "boto3", "azure", "aws", "azure.com", "amazonaws"
                ]):
                    print(f"⚠️ Possible competing service reference in {py_file.name}")
            except:
                continue

        print("✅ No competing cloud services detected")
        return True

    def check_project_dates(self) -> bool:
        """Verify project built during contest period"""
        print("\n🔍 CHECKING PROJECT DATES...")

        # Check git history if available
        try:
            result = subprocess.run(['git', 'log', '--oneline', '--since=2025-09-16'],
                                  capture_output=True, text=True, cwd=self.project_root)

            if result.returncode == 0 and result.stdout.strip():
                commits = len(result.stdout.strip().split('\n'))
                print(f"✅ {commits} commits since contest start (Sep 16, 2025)")
                return True
            else:
                print("⚠️ No git history found - ensure project built during contest period")
                return True  # Not critical if no git
        except:
            print("⚠️ Git not available - manually verify contest period creation")
            return True

    def check_hosting_readiness(self) -> bool:
        """Check if project is ready for hosting"""
        print("\n🔍 CHECKING HOSTING READINESS...")

        # Check for Dockerfile
        dockerfile = self.project_root / "Dockerfile"
        if dockerfile.exists():
            print("✅ Dockerfile exists for deployment")
        else:
            self.warnings.append("Dockerfile missing - needed for hosted deployment")
            return False

        # Check for deployment scripts
        deployment_scripts = ["deploy_to_cloud.ps1", "deploy_to_cloud.sh"]
        found_scripts = []
        for script in deployment_scripts:
            if (self.project_root / script).exists():
                found_scripts.append(script)

        if found_scripts:
            print(f"✅ Deployment scripts available: {', '.join(found_scripts)}")
        else:
            self.warnings.append("No deployment scripts found")
            return False

        print("✅ Hosting readiness verified")
        return True

    def generate_compliance_report(self) -> Dict[str, Any]:
        """Generate comprehensive compliance report"""
        print("\n📋 COMPLIANCE REPORT")
        print("="*50)

        total_checks = 8  # Number of main checks
        passed_checks = sum(1 for result in self.compliance_results.values() if result)

        print(f"Compliance Score: {passed_checks}/{total_checks}")

        if self.critical_issues:
            print(f"\n❌ CRITICAL ISSUES ({len(self.critical_issues)}):")
            for issue in self.critical_issues:
                print(f"  • {issue}")

        if self.warnings:
            print(f"\n⚠️ WARNINGS ({len(self.warnings)}):")
            for warning in self.warnings:
                print(f"  • {warning}")

        if passed_checks == total_checks and not self.critical_issues:
            print(f"\n🎉 READY FOR HACKATHON SUBMISSION!")
            print("✅ All requirements met")
            print("✅ Ready for Devpost submission")
            print("✅ Ready for judge evaluation")
        else:
            print(f"\n❌ REQUIRES ATTENTION")
            print("Fix critical issues before submission")

        return {
            "total_checks": total_checks,
            "passed_checks": passed_checks,
            "critical_issues": self.critical_issues,
            "warnings": self.warnings,
            "ready_for_submission": len(self.critical_issues) == 0
        }

    def run_compliance_check(self) -> bool:
        """Run all compliance checks"""
        print("[COMPLIANCE] CloudGuard AI - Hackathon Compliance Verification")
        print("   Ensuring submission meets all Google Cloud AI Accelerate requirements")

        checks = [
            ("Essential Files", self.check_essential_files),
            ("License Compliance", self.check_license_compliance),
            ("Google Cloud Integration", self.check_google_cloud_integration),
            ("Elastic Integration", self.check_elastic_integration),
            ("Conversational Interface", self.check_conversational_interface),
            ("Platform Compatibility", self.check_platform_compatibility),
            ("Demo Video Requirements", self.check_demo_video_requirements),
            ("Submission Text", self.check_submission_text),
            ("No Competing Services", self.check_no_competing_services),
            ("Project Dates", self.check_project_dates),
            ("Hosting Readiness", self.check_hosting_readiness)
        ]

        for check_name, check_func in checks:
            print(f"\n🔍 {check_name}...")
            try:
                result = check_func()
                self.compliance_results[check_name] = result

                if result:
                    print(f"✅ {check_name} PASSED")
                else:
                    print(f"❌ {check_name} FAILED")

            except Exception as e:
                print(f"❌ {check_name} ERROR: {e}")
                self.compliance_results[check_name] = False

        # Generate final report
        report = self.generate_compliance_report()

        # Save report
        report_file = self.project_root / "hackathon_compliance_report.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)

        print(f"\n📄 Report saved to: {report_file}")

        return report["ready_for_submission"]

def main():
    """Main compliance check"""
    checker = HackathonComplianceChecker()
    is_compliant = checker.run_compliance_check()

    if is_compliant:
        print("\n🎉 COMPLIANCE VERIFICATION PASSED!")
        print("✅ Ready to submit to Google Cloud AI Accelerate Hackathon")
        print("✅ All requirements met for Elastic Challenge")
        print("✅ Ready for judge evaluation")
        return 0
    else:
        print("\n❌ COMPLIANCE VERIFICATION FAILED!")
        print("Fix critical issues before submission")
        return 1

if __name__ == "__main__":
    exit(main())
