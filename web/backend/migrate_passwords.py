#!/usr/bin/env python3
"""
Password Hash Migration Script
Migrates from SHA256 to bcrypt password hashes

WARNING: This script requires users to reset their passwords.
Old SHA256 hashes cannot be converted to bcrypt (one-way hash).
"""

import sqlite3
import bcrypt
import secrets
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).parent / 'ctf.db'
BACKUP_PATH = Path(__file__).parent / f'ctf_backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}.db'


def backup_database():
    """Create database backup before migration"""
    import shutil
    print(f"📦 Creating backup: {BACKUP_PATH}")
    shutil.copy2(DB_PATH, BACKUP_PATH)
    print("✅ Backup created")


def check_existing_hashes(conn):
    """Check what type of hashes exist in the database"""
    c = conn.cursor()
    c.execute('SELECT id, name, password_hash FROM teams LIMIT 5')
    teams = c.fetchall()

    sha256_count = 0
    bcrypt_count = 0
    empty_count = 0

    c.execute('SELECT COUNT(*) FROM teams')
    total = c.fetchone()[0]

    c.execute('SELECT COUNT(*) FROM teams WHERE password_hash LIKE "$2b$%"')
    bcrypt_count = c.fetchone()[0]

    c.execute('SELECT COUNT(*) FROM teams WHERE password_hash = "" OR password_hash IS NULL')
    empty_count = c.fetchone()[0]

    sha256_count = total - bcrypt_count - empty_count

    print(f"\n📊 Current password hash status:")
    print(f"   Total teams: {total}")
    print(f"   Bcrypt hashes: {bcrypt_count}")
    print(f"   SHA256 hashes: {sha256_count}")
    print(f"   Empty/NULL: {empty_count}")

    return sha256_count, bcrypt_count, empty_count


def migrate_strategy_1_clear_passwords(conn):
    """Strategy 1: Clear all SHA256 passwords, force reset"""
    print("\n🔄 Migration Strategy 1: Clear SHA256 passwords")
    print("   This will invalidate all SHA256 password hashes.")
    print("   Users will need to reset passwords.")

    response = input("\n⚠️  Continue? (yes/no): ")
    if response.lower() != 'yes':
        print("Migration cancelled")
        return False

    c = conn.cursor()

    # Add migration tracking column if it doesn't exist
    try:
        c.execute('ALTER TABLE teams ADD COLUMN password_reset_required BOOLEAN DEFAULT FALSE')
    except sqlite3.OperationalError:
        pass  # Column already exists

    # Clear SHA256 hashes (not starting with $2b$)
    c.execute('''
        UPDATE teams
        SET password_hash = '',
            password_reset_required = TRUE
        WHERE password_hash NOT LIKE "$2b$%"
        AND password_hash != ""
        AND password_hash IS NOT NULL
    ''')

    affected = c.rowcount
    conn.commit()

    print(f"✅ Cleared {affected} SHA256 password hashes")
    print("   Users must reset passwords on next login")

    return True


def migrate_strategy_2_test_password(conn):
    """Strategy 2: Try common test passwords and migrate if match"""
    print("\n🔄 Migration Strategy 2: Test common passwords and migrate")
    print("   This attempts to migrate accounts using common test passwords.")

    # Common test passwords to try
    common_passwords = [
        'password', 'password123', 'test', 'test123', 'admin',
        'admin123', 'changeme', '123456', 'qwerty'
    ]

    response = input(f"\n⚠️  Try {len(common_passwords)} common passwords? (yes/no): ")
    if response.lower() != 'yes':
        print("Migration cancelled")
        return False

    import hashlib

    c = conn.cursor()
    c.execute('SELECT id, name, password_hash FROM teams WHERE password_hash NOT LIKE "$2b$%"')
    teams = c.fetchall()

    migrated = 0

    for team_id, team_name, old_hash in teams:
        for test_pw in common_passwords:
            test_hash = hashlib.sha256(test_pw.encode()).hexdigest()
            if test_hash == old_hash:
                # Found matching password, migrate to bcrypt
                salt = bcrypt.gensalt(rounds=12)
                new_hash = bcrypt.hashpw(test_pw.encode('utf-8'), salt).decode('utf-8')
                c.execute('UPDATE teams SET password_hash = ? WHERE id = ?', (new_hash, team_id))
                print(f"   ✅ Migrated team '{team_name}' (password: {test_pw})")
                migrated += 1
                break

    conn.commit()
    print(f"\n✅ Migrated {migrated} accounts")

    # Clear remaining SHA256 hashes
    c.execute('UPDATE teams SET password_hash = "" WHERE password_hash NOT LIKE "$2b$%"')
    remaining = c.rowcount
    conn.commit()

    if remaining > 0:
        print(f"⚠️  Cleared {remaining} remaining SHA256 hashes (password unknown)")

    return True


def create_admin_account(conn):
    """Create a new admin account with bcrypt password"""
    print("\n👤 Create admin account")

    username = input("Admin username (default: admin): ").strip() or "admin"

    # Generate secure random password
    password = secrets.token_urlsafe(16)

    salt = bcrypt.gensalt(rounds=12)
    password_hash = bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

    c = conn.cursor()

    try:
        c.execute('''
            INSERT INTO teams (name, password_hash, role)
            VALUES (?, ?, 'admin')
        ''', (username, password_hash))
        conn.commit()

        print(f"\n✅ Admin account created!")
        print(f"   Username: {username}")
        print(f"   Password: {password}")
        print("\n⚠️  SAVE THIS PASSWORD - it will not be shown again!")

        # Save to file
        creds_file = Path(__file__).parent / 'admin_credentials.txt'
        with open(creds_file, 'w') as f:
            f.write(f"Admin Credentials\n")
            f.write(f"Created: {datetime.now().isoformat()}\n")
            f.write(f"Username: {username}\n")
            f.write(f"Password: {password}\n")
        print(f"   Credentials saved to: {creds_file}")

    except sqlite3.IntegrityError:
        print(f"❌ Username '{username}' already exists")


def add_password_reset_endpoint_code():
    """Generate code for password reset endpoint"""
    code = '''
# Add this to your Flask app.py

@app.route('/api/password-reset-required', methods=['POST'])
def check_password_reset():
    """Check if user needs password reset"""
    data = request.json
    name = data.get('team_name')

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT password_reset_required FROM teams WHERE name = ?', (name,))
    result = c.fetchone()
    conn.close()

    if result and result[0]:
        return jsonify({'reset_required': True})
    return jsonify({'reset_required': False})

@app.route('/api/reset-password', methods=['POST'])
def reset_password():
    """Allow user to reset password"""
    data = request.json
    name = data.get('team_name')
    new_password = data.get('new_password')

    if not all([name, new_password]):
        return jsonify({'error': 'Missing required fields'}), 400

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Hash new password with bcrypt
    new_hash = hash_password(new_password)

    c.execute('''
        UPDATE teams
        SET password_hash = ?, password_reset_required = FALSE
        WHERE name = ?
    ''', (new_hash, name))

    conn.commit()
    conn.close()

    return jsonify({'success': True, 'message': 'Password reset successful'})
'''

    print("\n📝 Password Reset Endpoint Code:")
    print("=" * 70)
    print(code)
    print("=" * 70)


def main():
    """Main migration workflow"""
    print("=" * 70)
    print("🔐 Password Hash Migration Tool")
    print("   SHA256 → bcrypt")
    print("=" * 70)

    if not DB_PATH.exists():
        print(f"❌ Database not found: {DB_PATH}")
        return

    # Backup first
    backup_database()

    # Connect to database
    conn = sqlite3.connect(DB_PATH)

    # Check current status
    sha256_count, bcrypt_count, empty_count = check_existing_hashes(conn)

    if sha256_count == 0:
        print("\n✅ No SHA256 hashes found - migration not needed!")
        print("   All passwords are already using bcrypt or are empty.")
        conn.close()
        return

    print("\n📋 Migration Options:")
    print("   1. Clear SHA256 passwords (users must reset)")
    print("   2. Try common test passwords and migrate")
    print("   3. Create admin account")
    print("   4. Show password reset code")
    print("   5. Exit")

    choice = input("\nSelect option (1-5): ").strip()

    if choice == '1':
        migrate_strategy_1_clear_passwords(conn)
    elif choice == '2':
        migrate_strategy_2_test_password(conn)
    elif choice == '3':
        create_admin_account(conn)
    elif choice == '4':
        add_password_reset_endpoint_code()
    elif choice == '5':
        print("Exiting without changes")
    else:
        print("Invalid option")

    conn.close()

    print("\n✅ Migration complete")
    print(f"   Database: {DB_PATH}")
    print(f"   Backup: {BACKUP_PATH}")


if __name__ == '__main__':
    main()
