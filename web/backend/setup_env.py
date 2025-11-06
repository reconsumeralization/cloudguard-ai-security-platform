#!/usr/bin/env python3
"""
Environment Setup Helper
Generates secure secrets and creates .env file
"""

import secrets
import os
from pathlib import Path


def generate_flask_secret():
    """Generate cryptographically secure Flask secret key"""
    return secrets.token_urlsafe(32)


def create_env_file():
    """Create .env file with secure defaults"""
    env_path = Path(__file__).parent / '.env'

    if env_path.exists():
        print(f"⚠️  .env file already exists at: {env_path}")
        response = input("Overwrite? (yes/no): ")
        if response.lower() != 'yes':
            print("Cancelled")
            return

    flask_secret = generate_flask_secret()

    env_content = f"""# CTF Backend Environment Configuration
# Generated: {os.popen('date').read().strip()}

# SECURITY: Flask secret key (required)
# Used for session signing and CSRF protection
FLASK_SECRET={flask_secret}

# OPTIONAL: Enable authentication (default: True)
AUTH_ENABLED=true

# OPTIONAL: Token TTL in minutes (default: 60)
TOKEN_TTL=60

# OPTIONAL: Enable rate limiting (default: True)
RATE_LIMITING_ENABLED=true

# OPTIONAL: Allowed CORS origins (comma-separated)
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:5173

# OPTIONAL: Database path (default: ctf.db)
# DB_PATH=ctf.db

# OPTIONAL: Upload folder (default: uploads)
# UPLOAD_FOLDER=uploads

# OPTIONAL: Max upload size in MB (default: 16)
# MAX_UPLOAD_SIZE_MB=16

# OPTIONAL: Enable debug mode (NEVER in production!)
# FLASK_DEBUG=false
"""

    with open(env_path, 'w') as f:
        f.write(env_content)

    # Set restrictive permissions (Unix-like systems)
    try:
        os.chmod(env_path, 0o600)  # Read/write for owner only
    except:
        pass

    print(f"✅ .env file created: {env_path}")
    print(f"\n🔑 Flask Secret Key: {flask_secret}")
    print("\n⚠️  IMPORTANT:")
    print("   1. Keep this .env file secure (never commit to git)")
    print("   2. Use different secrets for dev/staging/production")
    print("   3. Rotate secrets periodically")


def check_environment():
    """Check if required environment variables are set"""
    print("\n🔍 Checking environment variables...")

    required_vars = ['FLASK_SECRET']
    optional_vars = ['AUTH_ENABLED', 'RATE_LIMITING_ENABLED', 'ALLOWED_ORIGINS']

    missing = []
    found = []

    for var in required_vars:
        if os.environ.get(var):
            found.append(var)
            print(f"   ✅ {var}: Set")
        else:
            missing.append(var)
            print(f"   ❌ {var}: Not set (REQUIRED)")

    for var in optional_vars:
        if os.environ.get(var):
            print(f"   ℹ️  {var}: {os.environ.get(var)}")

    if missing:
        print(f"\n❌ Missing required variables: {', '.join(missing)}")
        print("\nTo fix:")
        print("   1. Run: python setup_env.py create")
        print("   2. Then: source .env  # or use python-dotenv")
        return False

    print("\n✅ All required environment variables are set")
    return True


def show_usage():
    """Show usage instructions"""
    print("""
🔐 Environment Setup Helper

Usage:
    python setup_env.py create   - Create .env file with secure secrets
    python setup_env.py check    - Check if environment is configured
    python setup_env.py generate - Generate a new secret key

Examples:
    # Initial setup
    python setup_env.py create

    # Check configuration
    python setup_env.py check

    # Generate new secret (for rotation)
    python setup_env.py generate

Loading .env in Python:
    pip install python-dotenv

    # Add to app.py before importing config
    from dotenv import load_dotenv
    load_dotenv()

Loading .env in shell:
    # Linux/Mac
    export $(cat .env | xargs)

    # Or use direnv
    direnv allow
""")


def main():
    """Main entry point"""
    import sys

    if len(sys.argv) < 2:
        show_usage()
        return

    command = sys.argv[1].lower()

    if command == 'create':
        create_env_file()

    elif command == 'check':
        check_environment()

    elif command == 'generate':
        secret = generate_flask_secret()
        print(f"🔑 New Flask Secret Key:\n{secret}")
        print("\nTo use:")
        print(f"   export FLASK_SECRET='{secret}'")

    elif command == 'help':
        show_usage()

    else:
        print(f"Unknown command: {command}")
        show_usage()


if __name__ == '__main__':
    main()
