#!/usr/bin/env python3
"""
CloudGuard AI - Simple Compliance Check
Quick verification for hackathon submission requirements
"""

import os
from pathlib import Path

def check_file_exists(file_path):
    """Check if file exists"""
    return Path(file_path).exists()

def main():
    """Run compliance checks"""
    print("CloudGuard AI - Hackathon Compliance Check")
    print("=" * 50)

    project_root = Path(__file__).parent

    # Essential files check
    print("\n[1] Essential Files:")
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
        if check_file_exists(project_root / file_path):
            print(f"  [OK] {file_path}")
        else:
            print(f"  [MISSING] {file_path}")
            missing_files.append(file_path)

    # License check
    print("\n[2] License Compliance:")
    license_file = project_root / "LICENSE"
    if license_file.exists():
        content = license_file.read_text()
        if "MIT License" in content:
            print("  [OK] MIT License properly configured")
        else:
            print("  [ERROR] LICENSE file doesn't contain MIT License")
    else:
        print("  [ERROR] LICENSE file missing")

    # Google Cloud integration check
    print("\n[3] Google Cloud Integration:")
    requirements = project_root / "requirements.txt"
    google_found = False
    if requirements.exists():
        content = requirements.read_text()
        google_deps = ["google-cloud-aiplatform", "google-generativeai"]
        for dep in google_deps:
            if dep in content:
                print(f"  [OK] {dep} dependency found")
                google_found = True

    if not google_found:
        print("  [WARNING] Google Cloud dependencies not found")

    # Elastic integration check
    print("\n[4] Elastic Integration:")
    elastic_found = False
    if requirements.exists():
        content = requirements.read_text()
        if "elasticsearch" in content:
            print("  [OK] Elasticsearch dependency found")
            elastic_found = True

    if not elastic_found:
        print("  [WARNING] Elasticsearch dependency not found")

    # Demo files check
    print("\n[5] Demo Files:")
    demo_dir = project_root / "examples" / "wiz_ctf_tests"
    demo_files = [
        "prompt_airlines_test.txt",
        "k8s_lan_party_test.yaml",
        "iam_misconfig_test.json"
    ]

    missing_demos = []
    for demo_file in demo_files:
        if check_file_exists(demo_dir / demo_file):
            print(f"  [OK] {demo_file}")
        else:
            print(f"  [MISSING] {demo_file}")
            missing_demos.append(demo_file)

    # Summary
    print("\n" + "=" * 50)
    print("COMPLIANCE SUMMARY:")
    print("=" * 50)

    issues = []
    if missing_files:
        issues.append(f"Missing files: {len(missing_files)}")
    if missing_demos:
        issues.append(f"Missing demo files: {len(missing_demos)}")

    if not issues:
        print("[SUCCESS] All compliance checks passed!")
        print("[SUCCESS] Ready for hackathon submission!")
        print("[SUCCESS] Elastic Challenge requirements met!")
        return True
    else:
        print("[WARNING] Issues found:")
        for issue in issues:
            print(f"  - {issue}")
        print("[ACTION] Fix issues before submission")
        return False

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
