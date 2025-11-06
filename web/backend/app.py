#!/usr/bin/env python3
"""
OT-DefRec CTF - Web Application Backend
Flask API with submission handling, grading, and scoreboard
"""

from flask import Flask, request, jsonify, render_template, send_file
from flask_cors import CORS
from flask_socketio import SocketIO, emit
from werkzeug.utils import secure_filename
from datetime import datetime
import yaml
import json
import sqlite3
import os
import sys
from pathlib import Path
import hashlib
import bcrypt

# Add schema validators to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "schemas" / "validators"))
from validate_dr import DefinitiveRecordValidator

# Add graders to path
sys.path.insert(0, str(Path(__file__).parent / "graders"))
from graders import get_graders, get_grader

# Import async tasks
try:
    from tasks import enqueue_grading, get_job_status, is_queue_available
    ASYNC_GRADING_AVAILABLE = True
except ImportError:
    ASYNC_GRADING_AVAILABLE = False
    print("Warning: Async grading not available (install redis and rq)")

# Import ERA calculator
try:
    from era_calculator import calculate_era_for_submission
    ERA_AVAILABLE = True
except ImportError:
    ERA_AVAILABLE = False
    print("Warning: ERA calculator not available")

# Add security modules
sys.path.insert(0, str(Path(__file__).parent / "security"))
try:
    from file_validator import validate_upload
    FILE_VALIDATION_ENABLED = True
except ImportError:
    FILE_VALIDATION_ENABLED = False
    print("Warning: File validation module not available (install python-magic for full security)")

try:
    from similarity_analyzer import generate_similarity_report, SimilarityAnalyzer
    SIMILARITY_ENABLED = True
except ImportError:
    SIMILARITY_ENABLED = False
    print("Warning: Similarity analyzer not available")

try:
    from enhanced_validator import validate_upload_enhanced
    ENHANCED_VALIDATION_ENABLED = True
except ImportError:
    ENHANCED_VALIDATION_ENABLED = False
    print("Warning: Enhanced validation not available")

# Import auth and rate limiting
try:
    from auth import AuthManager, require_role, ROLE_ADMIN, ROLE_JUDGE, ROLE_PLAYER
    AUTH_ENABLED = True
except ImportError:
    AUTH_ENABLED = False
    print("Warning: JWT auth not available (install PyJWT)")

try:
    from rate_limiter import rate_limit_submit, rate_limit_api, rate_limit_login, rate_limit_download
    RATE_LIMITING_ENABLED = True
except ImportError:
    RATE_LIMITING_ENABLED = False
    print("Warning: Rate limiting not available")

app = Flask(__name__,
            template_folder='../frontend/templates',
            static_folder='../frontend/static')

# SECURITY: Require secret from environment (no defaults for secrets!)
FLASK_SECRET = os.environ.get('FLASK_SECRET')
if not FLASK_SECRET:
    raise RuntimeError("FLASK_SECRET environment variable must be set! Generate with: python -c 'import secrets; print(secrets.token_urlsafe(32))'")
app.config['SECRET_KEY'] = FLASK_SECRET
app.config['UPLOAD_FOLDER'] = Path(__file__).parent / 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max

# SECURITY: Configure CORS with specific allowed origins
allowed_origins = os.environ.get('ALLOWED_ORIGINS', 'http://localhost:3000,http://localhost:5173').split(',')
CORS(app, origins=allowed_origins, supports_credentials=True)
socketio = SocketIO(app, cors_allowed_origins=allowed_origins)

# Initialize auth manager if available
if AUTH_ENABLED:
    auth_manager = AuthManager(FLASK_SECRET)
else:
    auth_manager = None

# Ensure upload directory exists
app.config['UPLOAD_FOLDER'].mkdir(exist_ok=True)

# Database setup
DB_PATH = Path(__file__).parent / 'ctf.db'

def init_db():
    """Initialize SQLite database"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Teams table
    c.execute('''CREATE TABLE IF NOT EXISTS teams (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        email TEXT,
        password_hash TEXT NOT NULL,
        role TEXT DEFAULT 'player',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    # Add role column if it doesn't exist (migration)
    try:
        c.execute('ALTER TABLE teams ADD COLUMN role TEXT DEFAULT "player"')
    except sqlite3.OperationalError:
        pass  # Column already exists

    # Submissions table
    c.execute('''CREATE TABLE IF NOT EXISTS submissions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        team_id INTEGER NOT NULL,
        challenge TEXT NOT NULL,
        filename TEXT NOT NULL,
        file_hash TEXT NOT NULL,
        score INTEGER DEFAULT 0,
        max_score INTEGER NOT NULL,
        details TEXT,
        submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        graded BOOLEAN DEFAULT FALSE,
        manual_score INTEGER,
        judge_notes TEXT,
        needs_review BOOLEAN DEFAULT FALSE,
        FOREIGN KEY (team_id) REFERENCES teams(id)
    )''')

    # Scoreboard cache
    c.execute('''CREATE TABLE IF NOT EXISTS scores (
        team_id INTEGER PRIMARY KEY,
        p1_score INTEGER DEFAULT 0,
        p2_score INTEGER DEFAULT 0,
        p3_score INTEGER DEFAULT 0,
        p4_score INTEGER DEFAULT 0,
        p5_score INTEGER DEFAULT 0,
        bonus_score INTEGER DEFAULT 0,
        total_score INTEGER DEFAULT 0,
        last_submission TIMESTAMP,
        FOREIGN KEY (team_id) REFERENCES teams(id)
    )''')

    # Events log
    c.execute('''CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_type TEXT NOT NULL,
        team_id INTEGER,
        challenge TEXT,
        message TEXT,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    conn.commit()
    conn.close()

init_db()

# =============================================================================
# Authentication
# =============================================================================

def hash_password(password: str) -> str:
    """Secure password hashing using bcrypt with salt"""
    salt = bcrypt.gensalt(rounds=12)
    password_hash = bcrypt.hashpw(password.encode('utf-8'), salt)
    return password_hash.decode('utf-8')

def verify_password(password: str, password_hash: str) -> bool:
    """Verify password against bcrypt hash"""
    try:
        return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))
    except Exception:
        return False

@app.route('/api/register', methods=['POST'])
def register():
    """Register a new team"""
    data = request.json
    name = data.get('team_name')
    email = data.get('email')
    password = data.get('password')

    if not all([name, password]):
        return jsonify({'error': 'Team name and password required'}), 400

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    try:
        c.execute('INSERT INTO teams (name, email, password_hash, role) VALUES (?, ?, ?, ?)',
                 (name, email, hash_password(password), 'player'))
        team_id = c.lastrowid

        # Initialize scores
        c.execute('INSERT INTO scores (team_id) VALUES (?)', (team_id,))

        # Log event
        c.execute('INSERT INTO events (event_type, team_id, message) VALUES (?, ?, ?)',
                 ('registration', team_id, f'Team {name} registered'))

        conn.commit()

        socketio.emit('team_registered', {'team': name}, broadcast=True)

        # Generate JWT if auth enabled
        response = {
            'success': True,
            'team_id': team_id,
            'team_name': name
        }

        if AUTH_ENABLED and auth_manager:
            tokens = auth_manager.generate_token(team_id, 'player', name)
            response.update(tokens)

        return jsonify(response)
    except sqlite3.IntegrityError:
        return jsonify({'error': 'Team name already exists'}), 409
    finally:
        conn.close()

@app.route('/api/login', methods=['POST'])
def login():
    """Team login"""
    # Apply rate limiting if enabled
    if RATE_LIMITING_ENABLED:
        login_with_limit = rate_limit_login(lambda: _do_login())
        return login_with_limit()
    else:
        return _do_login()

def _do_login():
    """Internal login logic"""
    data = request.json
    name = data.get('team_name')
    password = data.get('password')

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute('SELECT id, name, password_hash, role FROM teams WHERE name = ?', (name,))
    team = c.fetchone()
    conn.close()

    # Use secure password verification (timing-safe comparison)
    if team and verify_password(password, team[2]):
        response = {
            'success': True,
            'team_id': team[0],
            'team_name': team[1]
        }

        # Generate JWT if auth enabled
        if AUTH_ENABLED and auth_manager:
            tokens = auth_manager.generate_token(team[0], team[3], team[1])
            response.update(tokens)

        return jsonify(response)
    else:
        return jsonify({'error': 'Invalid credentials'}), 401

# =============================================================================
# Submissions
# =============================================================================

ALLOWED_EXTENSIONS = {'yaml', 'yml', 'csv', 'xlsx', 'md', 'txt', 'acl', 'json'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/api/submit/<challenge>', methods=['POST'])
def submit_challenge(challenge):
    """Submit a challenge solution"""
    # Apply rate limiting if enabled
    if RATE_LIMITING_ENABLED:
        submit_with_limit = rate_limit_submit(lambda: _do_submit(challenge))
        return submit_with_limit()
    else:
        return _do_submit(challenge)

def _do_submit(challenge):
    """Internal submission logic"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400

    file = request.files['file']
    team_id = request.form.get('team_id')

    if not team_id or file.filename == '':
        return jsonify({'error': 'Missing team_id or file'}), 400

    # SECURITY: Validate team_id is a positive integer
    try:
        team_id = int(team_id)
        if team_id <= 0:
            raise ValueError("team_id must be positive")
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid team_id (must be positive integer)'}), 400

    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type'}), 400

    # SECURITY: Sanitize filename and validate path
    filename = secure_filename(file.filename)
    if not filename:
        return jsonify({'error': 'Invalid filename'}), 400

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    save_filename = f"{team_id}_{challenge}_{timestamp}_{filename}"
    filepath = app.config['UPLOAD_FOLDER'] / save_filename

    # Ensure the final path is within the upload folder (prevent path traversal)
    upload_folder = app.config['UPLOAD_FOLDER'].resolve()
    final_path = filepath.resolve()
    if not str(final_path).startswith(str(upload_folder)):
        return jsonify({'error': 'Invalid file path'}), 400

    file.save(final_path)

    # Get file extension
    extension = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''

    # Enhanced validation (preferred if available)
    if ENHANCED_VALIDATION_ENABLED:
        validation = validate_upload_enhanced(filepath, extension)

        if not validation['valid']:
            # Delete the file
            filepath.unlink()

            return jsonify({
                'error': 'File validation failed',
                'details': {
                    'errors': validation['errors']
                }
            }), 400

        file_hash = validation['file_hash']

    # Fallback to basic validation
    elif FILE_VALIDATION_ENABLED:
        validation = validate_upload(filepath, extension, enable_virus_scan=True)

        if not validation['valid']:
            # Delete the file
            filepath.unlink()

            return jsonify({
                'error': 'File validation failed',
                'details': {
                    'errors': validation['errors'],
                    'warnings': validation['warnings']
                }
            }), 400

        file_hash = validation['file_hash']

    # No validation available
    else:
        # Just calculate hash
        with open(filepath, 'rb') as f:
            file_hash = hashlib.sha256(f.read()).hexdigest()

    # Check if async grading is enabled
    enable_async = os.environ.get('ENABLE_ASYNC_GRADING', '0') == '1'
    use_async = enable_async and ASYNC_GRADING_AVAILABLE and is_queue_available()

    if use_async:
        # Async grading: Create submission record, enqueue job
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()

        # Insert submission without score (will be updated by worker)
        c.execute('''INSERT INTO submissions
                     (team_id, challenge, filename, file_hash, score, max_score, details, graded)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                 (team_id, challenge, save_filename, file_hash,
                  0, 200, json.dumps({'status': 'queued'}), False))

        submission_id = c.lastrowid

        # Log event
        c.execute('INSERT INTO events (event_type, team_id, challenge, message) VALUES (?, ?, ?, ?)',
                 ('submission', team_id, challenge, 'Submission queued for grading'))

        conn.commit()
        conn.close()

        # Enqueue grading job
        job_info = enqueue_grading(submission_id, str(filepath), challenge, team_id)

        return jsonify({
            'success': True,
            'submission_id': submission_id,
            'status': 'queued',
            'job_id': job_info.get('job_id'),
            'message': 'Submission received. Grading in progress...'
        })

    else:
        # Synchronous grading (default)
        score_data = grade_submission(challenge, filepath)

        # Store in database
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()

        c.execute('''INSERT INTO submissions
                     (team_id, challenge, filename, file_hash, score, max_score, details, graded)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                 (team_id, challenge, save_filename, file_hash,
                  score_data['score'], score_data['max_score'],
                  json.dumps(score_data['details']), True))

        submission_id = c.lastrowid

        # Update team scores
        challenge_col = f"{challenge}_score"
        c.execute(f'UPDATE scores SET {challenge_col} = ?, last_submission = CURRENT_TIMESTAMP WHERE team_id = ?',
                 (score_data['score'], team_id))

        # Recalculate total
        c.execute('''UPDATE scores SET total_score =
                     p1_score + p2_score + p3_score + p4_score + p5_score + bonus_score
                     WHERE team_id = ?''', (team_id,))

        # Log event
        c.execute('INSERT INTO events (event_type, team_id, challenge, message) VALUES (?, ?, ?, ?)',
                 ('submission', team_id, challenge, f'Scored {score_data["score"]}/{score_data["max_score"]}'))

        conn.commit()
        conn.close()

        # Broadcast score update
        socketio.emit('score_update', {
            'team_id': team_id,
            'challenge': challenge,
            'score': score_data['score']
        }, broadcast=True)

        return jsonify({
            'success': True,
            'submission_id': submission_id,
            'score': score_data['score'],
            'max_score': score_data['max_score'],
            'details': score_data['details']
        })

def grade_submission(challenge: str, filepath: Path) -> dict:
    """Grade a submission using auto-discovered grader plugins"""

    # Get grader function for this challenge
    grader_func = get_grader(challenge)

    if grader_func:
        try:
            return grader_func(str(filepath))
        except Exception as e:
            return {
                'score': 0,
                'max_score': 200,
                'details': {
                    'error': f'Grading error: {str(e)}',
                    'breakdown': {},
                    'errors': [str(e)],
                    'warnings': []
                }
            }
    else:
        # No grader found for this challenge
        available_graders = list(get_graders().keys())
        return {
            'score': 0,
            'max_score': 0,
            'details': {
                'error': f'Unknown challenge: {challenge}',
                'available_challenges': available_graders
            }
        }

# =============================================================================
# Scoreboard
# =============================================================================

@app.route('/api/scoreboard')
def get_scoreboard():
    """Get current scoreboard"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute('''SELECT t.name, s.p1_score, s.p2_score, s.p3_score,
                        s.p4_score, s.p5_score, s.bonus_score, s.total_score,
                        s.last_submission
                 FROM scores s
                 JOIN teams t ON s.team_id = t.id
                 ORDER BY s.total_score DESC, s.last_submission ASC''')

    rows = c.fetchall()
    conn.close()

    scoreboard = []
    for i, row in enumerate(rows, 1):
        scoreboard.append({
            'rank': i,
            'team': row[0],
            'p1': row[1],
            'p2': row[2],
            'p3': row[3],
            'p4': row[4],
            'p5': row[5],
            'bonus': row[6],
            'total': row[7],
            'last_submission': row[8]
        })

    return jsonify(scoreboard)

@app.route('/api/team/<int:team_id>/submissions')
def get_team_submissions(team_id):
    """Get submission history for a team"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute('''SELECT challenge, score, max_score, submitted_at, details
                 FROM submissions
                 WHERE team_id = ?
                 ORDER BY submitted_at DESC''',
             (team_id,))

    rows = c.fetchall()
    conn.close()

    submissions = []
    for row in rows:
        submissions.append({
            'challenge': row[0],
            'score': row[1],
            'max_score': row[2],
            'timestamp': row[3],
            'details': json.loads(row[4]) if row[4] else {}
        })

    return jsonify(submissions)

# =============================================================================
# Admin
# =============================================================================

@app.route('/api/admin/events')
def get_events():
    """Get recent events (for admin)"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute('''SELECT e.event_type, t.name, e.challenge, e.message, e.timestamp
                 FROM events e
                 LEFT JOIN teams t ON e.team_id = t.id
                 ORDER BY e.timestamp DESC
                 LIMIT 100''')

    rows = c.fetchall()
    conn.close()

    events = []
    for row in rows:
        events.append({
            'type': row[0],
            'team': row[1],
            'challenge': row[2],
            'message': row[3],
            'timestamp': row[4]
        })

    return jsonify(events)

@app.route('/api/admin/stats')
def get_stats():
    """Get CTF statistics"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute('SELECT COUNT(*) FROM teams')
    team_count = c.fetchone()[0]

    c.execute('SELECT COUNT(*) FROM submissions WHERE graded = TRUE')
    submission_count = c.fetchone()[0]

    c.execute('SELECT COUNT(*) FROM submissions WHERE needs_review = TRUE OR graded = FALSE')
    pending_count = c.fetchone()[0]

    c.execute('SELECT AVG(total_score) FROM scores WHERE total_score > 0')
    avg_score = c.fetchone()[0] or 0

    conn.close()

    return jsonify({
        'total_teams': team_count,
        'total_submissions': submission_count,
        'pending_submissions': pending_count,
        'average_score': round(avg_score, 1)
    })

@app.route('/api/admin/submissions')
def get_all_submissions():
    """Get all submissions for admin review"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    limit = request.args.get('limit', 100, type=int)

    c.execute('''SELECT s.*, t.name as team_name
                 FROM submissions s
                 JOIN teams t ON s.team_id = t.id
                 ORDER BY s.submitted_at DESC
                 LIMIT ?''', (limit,))

    rows = c.fetchall()
    conn.close()

    submissions = []
    for row in rows:
        submissions.append({
            'id': row['id'],
            'team_id': row['team_id'],
            'team_name': row['team_name'],
            'challenge': row['challenge'],
            'filename': row['filename'],
            'file_hash': row['file_hash'],
            'score': row['score'],
            'max_score': row['max_score'],
            'details': json.loads(row['details']) if row['details'] else {},
            'submitted_at': row['submitted_at'],
            'graded': bool(row['graded']),
            'manual_score': row['manual_score'],
            'judge_notes': row['judge_notes'],
            'needs_review': bool(row['needs_review'])
        })

    return jsonify(submissions)

@app.route('/api/admin/submissions/<int:submission_id>/download')
def download_submission(submission_id):
    """Download a submission file"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute('SELECT filename FROM submissions WHERE id = ?', (submission_id,))
    row = c.fetchone()
    conn.close()

    if not row:
        return jsonify({'error': 'Submission not found'}), 404

    filepath = app.config['UPLOAD_FOLDER'] / row[0]
    if not filepath.exists():
        return jsonify({'error': 'File not found'}), 404

    return send_file(filepath, as_attachment=True)

@app.route('/api/admin/submissions/<int:submission_id>/preview')
def preview_submission(submission_id):
    """Get preview of submission file"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute('SELECT filename FROM submissions WHERE id = ?', (submission_id,))
    row = c.fetchone()
    conn.close()

    if not row:
        return jsonify({'error': 'Submission not found'}), 404

    filepath = app.config['UPLOAD_FOLDER'] / row[0]
    if not filepath.exists():
        return jsonify({'error': 'File not found'}), 404

    try:
        # Read first 1000 lines
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            lines = []
            for i, line in enumerate(f):
                if i >= 1000:
                    break
                lines.append(line)
            content = ''.join(lines)

        return jsonify({'content': content})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/submissions/<int:submission_id>/grade', methods=['POST'])
def manual_grade(submission_id):
    """Manually grade or adjust a submission"""
    data = request.json
    final_score = data.get('score')
    manual_score = data.get('manual_score')
    notes = data.get('notes', '')

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Update submission
    c.execute('''UPDATE submissions
                 SET score = ?, manual_score = ?, judge_notes = ?, needs_review = FALSE
                 WHERE id = ?''',
             (final_score, manual_score, notes, submission_id))

    # Get submission details to update team scores
    c.execute('SELECT team_id, challenge FROM submissions WHERE id = ?', (submission_id,))
    row = c.fetchone()

    if row:
        team_id, challenge = row
        challenge_col = f"{challenge}_score"

        # Update team scores
        c.execute(f'UPDATE scores SET {challenge_col} = ?, last_submission = CURRENT_TIMESTAMP WHERE team_id = ?',
                 (final_score, team_id))

        # Recalculate total
        c.execute('''UPDATE scores SET total_score =
                     p1_score + p2_score + p3_score + p4_score + p5_score + bonus_score
                     WHERE team_id = ?''', (team_id,))

        # Log event
        c.execute('INSERT INTO events (event_type, team_id, challenge, message) VALUES (?, ?, ?, ?)',
                 ('manual_grade', team_id, challenge, f'Manually graded: {final_score}'))

    conn.commit()
    conn.close()

    # Broadcast update
    socketio.emit('score_update', {
        'submission_id': submission_id,
        'score': final_score
    }, broadcast=True)

    return jsonify({'success': True})

@app.route('/api/admin/submissions/<int:submission_id>/regrade', methods=['POST'])
def regrade_submission(submission_id):
    """Re-run auto-grader on a submission"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute('SELECT team_id, challenge, filename FROM submissions WHERE id = ?', (submission_id,))
    row = c.fetchone()

    if not row:
        conn.close()
        return jsonify({'error': 'Submission not found'}), 404

    team_id, challenge, filename = row
    filepath = app.config['UPLOAD_FOLDER'] / filename

    if not filepath.exists():
        conn.close()
        return jsonify({'error': 'File not found'}), 404

    # Re-grade
    score_data = grade_submission(challenge, filepath)

    # Update database
    c.execute('''UPDATE submissions
                 SET score = ?, max_score = ?, details = ?
                 WHERE id = ?''',
             (score_data['score'], score_data['max_score'], json.dumps(score_data['details']), submission_id))

    # Update team scores
    challenge_col = f"{challenge}_score"
    c.execute(f'UPDATE scores SET {challenge_col} = ? WHERE team_id = ?',
             (score_data['score'], team_id))

    # Recalculate total
    c.execute('''UPDATE scores SET total_score =
                 p1_score + p2_score + p3_score + p4_score + p5_score + bonus_score
                 WHERE team_id = ?''', (team_id,))

    conn.commit()
    conn.close()

    return jsonify({
        'success': True,
        'score': score_data['score'],
        'max_score': score_data['max_score'],
        'details': score_data['details']
    })

@app.route('/api/admin/similarity/<challenge>')
def check_similarity(challenge):
    """Check for similar submissions in a challenge"""
    if not SIMILARITY_ENABLED:
        return jsonify({'error': 'Similarity analysis not available'}), 503

    threshold = request.args.get('threshold', 0.85, type=float)

    try:
        analyzer = SimilarityAnalyzer(str(DB_PATH))
        similar_pairs = analyzer.detect_similar_submissions(
            challenge, threshold, app.config['UPLOAD_FOLDER']
        )

        return jsonify({
            'challenge': challenge,
            'threshold': threshold,
            'similar_count': len(similar_pairs),
            'similar_pairs': similar_pairs
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/similarity/<challenge>/report')
def generate_similarity_html(challenge):
    """Generate HTML similarity cluster map"""
    if not SIMILARITY_ENABLED:
        return jsonify({'error': 'Similarity analysis not available'}), 503

    try:
        similar_pairs, html_report = generate_similarity_report(
            str(DB_PATH), challenge, app.config['UPLOAD_FOLDER']
        )

        # Save report
        report_path = app.config['UPLOAD_FOLDER'] / f'similarity_{challenge}.html'
        with open(report_path, 'w') as f:
            f.write(html_report)

        return send_file(report_path, mimetype='text/html')

    except Exception as e:
        return jsonify({'error': str(e)}), 500

# =============================================================================
# Frontend Routes
# =============================================================================

@app.route('/')
def index():
    """Main page"""
    return render_template('index.html')

@app.route('/scoreboard')
def scoreboard_page():
    """Scoreboard page"""
    return render_template('scoreboard.html')

@app.route('/submit')
def submit_page():
    """Submission page"""
    return render_template('submit.html')

@app.route('/admin')
def admin_page():
    """Admin dashboard"""
    return render_template('judge/admin.html')

@app.route('/era')
def era_page():
    """ERA visualization page"""
    return render_template('era.html')

# =============================================================================
# ERA (Enhanced Risk Assessment) API
# =============================================================================

@app.route('/api/era/<int:team_id>')
def get_era(team_id):
    """Get ERA analysis for a team's latest P1 submission"""
    if not ERA_AVAILABLE:
        return jsonify({
            'error': 'ERA calculator not available'
        }), 503

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Get latest P1 submission for team
    c.execute('''SELECT filename, submitted_at
                 FROM submissions
                 WHERE team_id = ? AND challenge = 'p1' AND graded = TRUE
                 ORDER BY submitted_at DESC LIMIT 1''',
             (team_id,))

    submission = c.fetchone()
    conn.close()

    if not submission:
        return jsonify({
            'error': 'No graded P1 submission found for this team',
            'assets': [],
            'summary': {}
        })

    # Calculate ERA from the file
    filepath = app.config['UPLOAD_FOLDER'] / submission[0]

    if not filepath.exists():
        return jsonify({
            'error': 'Submission file not found',
            'assets': [],
            'summary': {}
        })

    era_data = calculate_era_for_submission(str(filepath))

    return jsonify(era_data)

# =============================================================================
# WebSocket Events
# =============================================================================

@socketio.on('connect')
def handle_connect():
    emit('connected', {'message': 'Connected to CTF server'})

@socketio.on('request_scoreboard')
def handle_scoreboard_request():
    emit('scoreboard_update', get_scoreboard().json)

# =============================================================================
# Run Server
# =============================================================================

if __name__ == '__main__':
    print("=" * 80)
    print("OT-DefRec CTF Server")
    print("=" * 80)
    print(f"Database: {DB_PATH}")
    print(f"Uploads: {app.config['UPLOAD_FOLDER']}")
    print()
    print("Starting server on http://0.0.0.0:5000")
    print("Scoreboard: http://localhost:5000/scoreboard")
    print("Submit: http://localhost:5000/submit")
    print("Admin: http://localhost:5000/admin")
    print("=" * 80)

    socketio.run(app, host='0.0.0.0', port=5000, debug=True)
