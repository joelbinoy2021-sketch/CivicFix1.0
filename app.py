import os
import re
from datetime import datetime
from functools import wraps
from flask import (
    Flask, render_template, request, redirect, url_for,
    flash, session, jsonify, g, abort
)
from werkzeug.utils import secure_filename
from werkzeug.security import check_password_hash, generate_password_hash

from models.database import get_db, close_db, query_db, execute_db
from models.schema import init_db
from services.ai_service import analyze_image, CIVIC_CLASSES
from services.routing_service import route_issue, get_all_departments
from services.priority_service import calculate_priority

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'civicfix-smart-city-innovative-key-2026')
app.teardown_appcontext(close_db)

# File upload configuration
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB max

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Generate Next Complaint ID (CF-2026-00001 format)
def generate_complaint_id():
    cur = get_db().execute("SELECT complaint_id FROM complaints ORDER BY id DESC LIMIT 1;")
    row = cur.fetchone()
    current_year = datetime.now().year
    if not row or not row['complaint_id']:
        return f"CF-{current_year}-00001"
    
    last_id = row['complaint_id']
    match = re.search(r'CF-\d{4}-(\d+)', last_id)
    if match:
        next_seq = int(match.group(1)) + 1
        return f"CF-{current_year}-{next_seq:05d}"
    return f"CF-{current_year}-00001"

# Context Processor for Global Template Variables (Notifications Count & Current User)
@app.context_processor
def inject_global_data():
    user = None
    unread_count = 0
    if 'user_id' in session:
        user = query_db("SELECT id, name, email, phone, role FROM users WHERE id = ?;", (session['user_id'],), one=True)
        unread = query_db("SELECT COUNT(*) as cnt FROM notifications WHERE user_id = ? AND is_read = 0;", (session['user_id'],), one=True)
        if unread:
            unread_count = unread['cnt']
    return dict(current_user=user, unread_notifications_count=unread_count, current_year=datetime.now().year)

@app.template_filter('date_only')
def date_only_filter(val):
    if not val:
        return ""
    return str(val)[:10]

@app.template_filter('date_time')
def date_time_filter(val):
    if not val:
        return ""
    return str(val)[:19]

# Authentication Decorators
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash("Please sign in to access this page.", "warning")
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash("Admin authentication required.", "danger")
            return redirect(url_for('login', next=request.url))
        if session.get('role') != 'ADMIN':
            flash("Access denied: Administrator privileges required.", "danger")
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

# ==========================================
# PUBLIC / AUTH ROUTES
# ==========================================

@app.route('/')
def index():
    """Landing page showcasing how CivicFix works, AI routing, and public impact."""
    stats = {
        'total': query_db("SELECT COUNT(*) as c FROM complaints;", one=True)['c'],
        'resolved': query_db("SELECT COUNT(*) as c FROM complaints WHERE status = 'RESOLVED';", one=True)['c'],
        'in_progress': query_db("SELECT COUNT(*) as c FROM complaints WHERE status = 'IN PROGRESS';", one=True)['c'],
        'citizens': query_db("SELECT COUNT(*) as c FROM users WHERE role = 'CITIZEN';", one=True)['c'],
    }
    recent_issues = query_db("SELECT * FROM complaints ORDER BY id DESC LIMIT 4;")
    return render_template('index.html', stats=stats, recent_issues=recent_issues)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        if session.get('role') == 'ADMIN':
            return redirect(url_for('admin_dashboard'))
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        if not email or not password:
            flash("Please enter both email and password.", "danger")
            return render_template('login.html', email=email)

        user = query_db("SELECT * FROM users WHERE email = ?;", (email,), one=True)
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['name'] = user['name']
            session['email'] = user['email']
            session['role'] = user['role']
            flash(f"Welcome back, {user['name']}!", "success")
            
            next_page = request.args.get('next')
            if next_page and next_page.startswith('/'):
                return redirect(next_page)
            if user['role'] == 'ADMIN':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid email or password. Check demo credentials below.", "danger")
            return render_template('login.html', email=email)

    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        phone = request.form.get('phone', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        if not name or not email or not password:
            flash("Name, email, and password are required fields.", "danger")
            return render_template('register.html')

        if len(password) < 6:
            flash("Password must be at least 6 characters long.", "danger")
            return render_template('register.html')

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template('register.html')

        existing = query_db("SELECT id FROM users WHERE email = ?;", (email,), one=True)
        if existing:
            flash("An account with this email already exists. Please log in.", "warning")
            return redirect(url_for('login'))

        hashed_pw = generate_password_hash(password)
        user_id = execute_db(
            "INSERT INTO users (name, email, password, phone, role) VALUES (?, ?, ?, ?, 'CITIZEN');",
            (name, email, hashed_pw, phone)
        )

        session['user_id'] = user_id
        session['name'] = name
        session['email'] = email
        session['role'] = 'CITIZEN'

        flash("Account created successfully! Welcome to CivicFix AI.", "success")
        return redirect(url_for('dashboard'))

    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    flash("You have been signed out successfully.", "info")
    return redirect(url_for('login'))

# ==========================================
# CITIZEN ROUTES
# ==========================================

@app.route('/dashboard')
@login_required
def dashboard():
    """Citizen dashboard showing summary counters, quick actions, and recent reports."""
    user_id = session['user_id']
    total = query_db("SELECT COUNT(*) as c FROM complaints WHERE user_id = ?;", (user_id,), one=True)['c']
    pending = query_db("SELECT COUNT(*) as c FROM complaints WHERE user_id = ? AND status IN ('REPORTED', 'ASSIGNED');", (user_id,), one=True)['c']
    in_progress = query_db("SELECT COUNT(*) as c FROM complaints WHERE user_id = ? AND status = 'IN PROGRESS';", (user_id,), one=True)['c']
    resolved = query_db("SELECT COUNT(*) as c FROM complaints WHERE user_id = ? AND status = 'RESOLVED';", (user_id,), one=True)['c']

    recent_complaints = query_db(
        "SELECT * FROM complaints WHERE user_id = ? ORDER BY id DESC LIMIT 5;",
        (user_id,)
    )
    return render_template(
        'dashboard.html',
        total=total,
        pending=pending,
        in_progress=in_progress,
        resolved=resolved,
        recent_complaints=recent_complaints
    )

@app.route('/report', methods=['GET', 'POST'])
@login_required
def report_issue():
    """Report a new civic issue with image upload, GPS capture, and AI processing."""
    if request.method == 'POST':
        category = request.form.get('category', '').strip()
        description = request.form.get('description', '').strip()
        address = request.form.get('address', '').strip()
        user_severity = request.form.get('severity', '').strip().upper()
        
        try:
            latitude = float(request.form.get('latitude', 40.7128))
            longitude = float(request.form.get('longitude', -74.0060))
        except (ValueError, TypeError):
            latitude = 40.7128
            longitude = -74.0060

        if not category or not description:
            flash("Please provide both an issue category and description.", "danger")
            return redirect(url_for('report_issue'))

        # Handle Image Upload
        image_filename = "demo_pothole.jpg"
        file = request.files.get('image')
        ai_result = None

        if file and file.filename and allowed_file(file.filename):
            sec_filename = secure_filename(file.filename)
            unique_prefix = datetime.now().strftime("%Y%m%d_%H%M%S_")
            saved_filename = f"{unique_prefix}{sec_filename}"
            save_path = os.path.join(app.config['UPLOAD_FOLDER'], saved_filename)
            file.save(save_path)
            image_filename = saved_filename

            # Perform AI Analysis on uploaded image
            ai_result = analyze_image(save_path, filename_hint=sec_filename, category_hint=category)
        else:
            # Fallback to category-based simulated analysis
            dummy_path = os.path.join(app.config['UPLOAD_FOLDER'], image_filename)
            ai_result = analyze_image(dummy_path, category_hint=category)

        # Department Routing
        routing = route_issue(category)
        department = routing['department']

        # Severity triage: use user severity if provided, else AI recommendation
        severity = user_severity if user_severity in ['LOW', 'MEDIUM', 'HIGH', 'CRITICAL'] else ai_result['severity']

        # Fetch nearby unresolved complaints for priority calculation
        active_complaints = query_db("SELECT latitude, longitude, status FROM complaints WHERE status != 'RESOLVED';")
        priority_info = calculate_priority(
            severity=severity,
            category=category,
            address=address,
            lat=latitude,
            lon=longitude,
            nearby_complaints=active_complaints
        )
        priority = priority_info['priority']

        complaint_id = generate_complaint_id()
        now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # Insert Complaint Record
        execute_db("""
            INSERT INTO complaints (
                complaint_id, user_id, image, category, description,
                ai_prediction, ai_confidence, severity, priority,
                latitude, longitude, address, department, status,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'REPORTED', ?, ?);
        """, (
            complaint_id, session['user_id'], image_filename, category, description,
            f"{ai_result['detected_category']} (AI Detected)", ai_result['confidence'],
            severity, priority, latitude, longitude, address or "GPS Pin Location",
            department, now_str, now_str
        ))

        # Add initial notification
        execute_db("""
            INSERT INTO notifications (user_id, complaint_id, message, is_read, created_at)
            VALUES (?, ?, ?, 0, ?);
        """, (
            session['user_id'],
            complaint_id,
            f"Your complaint {complaint_id} ({category}) has been submitted and routed to {department}.",
            now_str
        ))

        flash(f"Complaint {complaint_id} submitted successfully! Routed to {department} (Priority: {priority}).", "success")
        return redirect(url_for('complaint_details', complaint_id=complaint_id))

    return render_template('report.html', categories=CIVIC_CLASSES)

@app.route('/api/ai-analyze', methods=['POST'])
@login_required
def api_ai_analyze():
    """Async endpoint for real-time image analysis preview in the reporting form."""
    file = request.files.get('image')
    category_hint = request.form.get('category_hint', '')

    if not file or not file.filename:
        return jsonify({'error': 'No image file provided'}), 400

    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type. Please upload JPG, PNG, or WEBP.'}), 400

    sec_filename = secure_filename(file.filename)
    temp_name = f"preview_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{sec_filename}"
    temp_path = os.path.join(app.config['UPLOAD_FOLDER'], temp_name)
    file.save(temp_path)

    result = analyze_image(temp_path, filename_hint=sec_filename, category_hint=category_hint)
    result['preview_url'] = url_for('static', filename=f'uploads/{temp_name}')
    return jsonify(result)

@app.route('/reports')
@login_required
def my_reports():
    """Citizen's complaint history with filtering and search."""
    user_id = session['user_id']
    status_filter = request.args.get('status', '').strip().upper()
    search_query = request.args.get('q', '').strip()

    sql = "SELECT * FROM complaints WHERE user_id = ?"
    params = [user_id]

    if status_filter:
        sql += " AND status = ?"
        params.append(status_filter)

    if search_query:
        sql += " AND (complaint_id LIKE ? OR category LIKE ? OR address LIKE ? OR description LIKE ?)"
        term = f"%{search_query}%"
        params.extend([term, term, term, term])

    sql += " ORDER BY id DESC"
    complaints = query_db(sql, params)
    return render_template('reports.html', complaints=complaints, current_filter=status_filter, search_query=search_query)

@app.route('/complaint/<complaint_id>')
@login_required
def complaint_details(complaint_id):
    """Detailed view for a specific complaint with timeline and map."""
    user_id = session['user_id']
    role = session.get('role')

    complaint = query_db("SELECT * FROM complaints WHERE complaint_id = ?;", (complaint_id,), one=True)
    if not complaint:
        abort(404)

    # Citizens can only view their own complaints; Admins can view any
    if role != 'ADMIN' and complaint['user_id'] != user_id:
        flash("You are not authorized to view this complaint.", "danger")
        return redirect(url_for('my_reports'))

    reporter = query_db("SELECT name, email, phone FROM users WHERE id = ?;", (complaint['user_id'],), one=True)
    feedback_record = query_db("SELECT * FROM feedback WHERE complaint_id = ?;", (complaint_id,), one=True)

    return render_template(
        'complaint_details.html',
        complaint=complaint,
        reporter=reporter,
        feedback=feedback_record
    )

@app.route('/map')
def civic_map():
    """Public/Citizen interactive map of all reported civic issues."""
    return render_template('map.html')

@app.route('/notifications')
@login_required
def notifications_view():
    """View notifications for the logged-in citizen."""
    user_id = session['user_id']
    notifs = query_db("SELECT * FROM notifications WHERE user_id = ? ORDER BY id DESC;", (user_id,))
    return render_template('notifications.html', notifications=notifs)

@app.route('/notifications/read/<int:id>')
@login_required
def mark_notification_read(id):
    execute_db("UPDATE notifications SET is_read = 1 WHERE id = ? AND user_id = ?;", (id, session['user_id']))
    return redirect(request.referrer or url_for('notifications_view'))

@app.route('/notifications/read-all')
@login_required
def mark_all_notifications_read():
    execute_db("UPDATE notifications SET is_read = 1 WHERE user_id = ?;", (session['user_id'],))
    flash("All notifications marked as read.", "info")
    return redirect(url_for('notifications_view'))

@app.route('/feedback/<complaint_id>', methods=['GET', 'POST'])
@login_required
def submit_feedback(complaint_id):
    """Submit citizen feedback on resolved issues."""
    complaint = query_db("SELECT * FROM complaints WHERE complaint_id = ?;", (complaint_id,), one=True)
    if not complaint:
        abort(404)

    if complaint['user_id'] != session['user_id']:
        flash("You can only submit feedback for your own complaints.", "danger")
        return redirect(url_for('dashboard'))

    existing = query_db("SELECT id FROM feedback WHERE complaint_id = ?;", (complaint_id,), one=True)

    if request.method == 'POST':
        if existing:
            flash("Feedback has already been submitted for this complaint.", "info")
            return redirect(url_for('complaint_details', complaint_id=complaint_id))

        rating = int(request.form.get('rating', 5))
        comment = request.form.get('comment', '').strip()
        resolved_success = request.form.get('resolved_success', 'yes')

        combined_comment = f"Resolved Satisfactorily: {resolved_success.upper()} | {comment}"
        execute_db("""
            INSERT INTO feedback (complaint_id, user_id, rating, comment)
            VALUES (?, ?, ?, ?);
        """, (complaint_id, session['user_id'], rating, combined_comment))

        flash("Thank you for your valuable feedback! Your response helps improve city services.", "success")
        return redirect(url_for('complaint_details', complaint_id=complaint_id))

    return render_template('feedback.html', complaint=complaint, existing_feedback=existing)

@app.route('/profile')
@login_required
def profile():
    user = query_db("SELECT * FROM users WHERE id = ?;", (session['user_id'],), one=True)
    stats = {
        'total': query_db("SELECT COUNT(*) as c FROM complaints WHERE user_id = ?;", (session['user_id'],), one=True)['c'],
        'resolved': query_db("SELECT COUNT(*) as c FROM complaints WHERE user_id = ? AND status = 'RESOLVED';", (session['user_id'],), one=True)['c']
    }
    return render_template('profile.html', user=user, stats=stats)

# ==========================================
# ADMIN ROUTES
# ==========================================

@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    """Administrative dashboard with aggregated metrics, charts, and ticket feeds."""
    total = query_db("SELECT COUNT(*) as c FROM complaints;", one=True)['c']
    pending = query_db("SELECT COUNT(*) as c FROM complaints WHERE status IN ('REPORTED', 'ASSIGNED');", one=True)['c']
    in_progress = query_db("SELECT COUNT(*) as c FROM complaints WHERE status = 'IN PROGRESS';", one=True)['c']
    resolved = query_db("SELECT COUNT(*) as c FROM complaints WHERE status = 'RESOLVED';", one=True)['c']
    critical = query_db("SELECT COUNT(*) as c FROM complaints WHERE severity = 'CRITICAL' OR priority = 'CRITICAL';", one=True)['c']

    recent_complaints = query_db("SELECT * FROM complaints ORDER BY id DESC LIMIT 8;")
    departments = query_db("SELECT * FROM departments;")

    return render_template(
        'admin/dashboard.html',
        total=total,
        pending=pending,
        in_progress=in_progress,
        resolved=resolved,
        critical=critical,
        recent_complaints=recent_complaints,
        departments=departments
    )

@app.route('/admin/complaints')
@admin_required
def admin_complaints():
    """Searchable, filterable complaint management grid for city officials."""
    category = request.args.get('category', '').strip()
    status = request.args.get('status', '').strip()
    severity = request.args.get('severity', '').strip()
    priority = request.args.get('priority', '').strip()
    department = request.args.get('department', '').strip()
    search = request.args.get('q', '').strip()

    sql = "SELECT * FROM complaints WHERE 1=1"
    params = []

    if category:
        sql += " AND category = ?"
        params.append(category)
    if status:
        sql += " AND status = ?"
        params.append(status)
    if severity:
        sql += " AND severity = ?"
        params.append(severity)
    if priority:
        sql += " AND priority = ?"
        params.append(priority)
    if department:
        sql += " AND department = ?"
        params.append(department)
    if search:
        sql += " AND (complaint_id LIKE ? OR category LIKE ? OR address LIKE ? OR description LIKE ?)"
        term = f"%{search}%"
        params.extend([term, term, term, term])

    sql += " ORDER BY id DESC"
    complaints = query_db(sql, params)
    all_depts = query_db("SELECT name FROM departments;")

    return render_template(
        'admin/complaints.html',
        complaints=complaints,
        categories=CIVIC_CLASSES,
        departments=[d['name'] for d in all_depts],
        filters=dict(category=category, status=status, severity=severity, priority=priority, department=department, q=search)
    )

@app.route('/admin/complaint/<complaint_id>', methods=['GET', 'POST'])
@admin_required
def admin_complaint_details(complaint_id):
    """Admin inspects complaint, edits severity, priority, department, and status."""
    complaint = query_db("SELECT * FROM complaints WHERE complaint_id = ?;", (complaint_id,), one=True)
    if not complaint:
        abort(404)

    if request.method == 'POST':
        new_status = request.form.get('status', complaint['status']).strip().upper()
        new_department = request.form.get('department', complaint['department']).strip()
        new_severity = request.form.get('severity', complaint['severity']).strip().upper()
        new_priority = request.form.get('priority', complaint['priority']).strip().upper()
        admin_notes = request.form.get('notes', '').strip()

        now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        execute_db("""
            UPDATE complaints
            SET status = ?, department = ?, severity = ?, priority = ?, updated_at = ?
            WHERE complaint_id = ?;
        """, (new_status, new_department, new_severity, new_priority, now_str, complaint_id))

        # Notify the citizen of status update
        status_msg = f"Your complaint {complaint_id} status has been updated to: {new_status}."
        if new_status == 'RESOLVED':
            status_msg = f"Your complaint {complaint_id} has been marked RESOLVED by municipal authorities. Please provide resolution feedback."
        elif new_status == 'ASSIGNED':
            status_msg = f"Your complaint {complaint_id} has been assigned to {new_department}."
        elif new_status == 'IN PROGRESS':
            status_msg = f"Your complaint {complaint_id} is now IN PROGRESS under {new_department}."
            
        if admin_notes:
            status_msg += f" Note: {admin_notes}"

        execute_db("""
            INSERT INTO notifications (user_id, complaint_id, message, is_read, created_at)
            VALUES (?, ?, ?, 0, ?);
        """, (complaint['user_id'], complaint_id, status_msg, now_str))

        flash(f"Complaint {complaint_id} updated successfully. Citizen notification dispatched.", "success")
        return redirect(url_for('admin_complaint_details', complaint_id=complaint_id))

    reporter = query_db("SELECT name, email, phone FROM users WHERE id = ?;", (complaint['user_id'],), one=True)
    departments = query_db("SELECT name FROM departments;")
    feedback_record = query_db("SELECT * FROM feedback WHERE complaint_id = ?;", (complaint_id,), one=True)

    return render_template(
        'admin/complaint_details.html',
        complaint=complaint,
        reporter=reporter,
        departments=[d['name'] for d in departments],
        feedback=feedback_record
    )

@app.route('/admin/map')
@admin_required
def admin_map():
    """Admin map with municipal hotspot clusters and density metrics."""
    return render_template('admin/map.html')

@app.route('/admin/departments')
@admin_required
def admin_departments():
    """Department workload distribution and ticket metrics."""
    departments = query_db("""
        SELECT d.id, d.name, d.description,
               COUNT(c.id) as total_tickets,
               SUM(CASE WHEN c.status IN ('REPORTED', 'ASSIGNED', 'IN PROGRESS') THEN 1 ELSE 0 END) as active_tickets,
               SUM(CASE WHEN c.status = 'RESOLVED' THEN 1 ELSE 0 END) as resolved_tickets
        FROM departments d
        LEFT JOIN complaints c ON d.name = c.department
        GROUP BY d.id, d.name, d.description
        ORDER BY total_tickets DESC;
    """)
    return render_template('admin/departments.html', departments=departments)

@app.route('/admin/analytics')
@admin_required
def admin_analytics():
    """Deep-dive analytics dashboard with full Chart.js breakdown."""
    return render_template('admin/analytics.html')

# ==========================================
# REST / JSON API ENDPOINTS
# ==========================================

@app.route('/api/complaints')
def api_complaints():
    """GeoJSON / JSON endpoint for Leaflet maps with dynamic filters."""
    status = request.args.get('status', '').strip().upper()
    category = request.args.get('category', '').strip()
    severity = request.args.get('severity', '').strip().upper()

    sql = "SELECT id, complaint_id, category, description, severity, priority, latitude, longitude, address, department, status, image, created_at FROM complaints WHERE 1=1"
    params = []

    if status and status != 'ALL':
        sql += " AND status = ?"
        params.append(status)
    if category and category != 'ALL':
        sql += " AND category = ?"
        params.append(category)
    if severity and severity != 'ALL':
        sql += " AND severity = ?"
        params.append(severity)

    rows = query_db(sql, params)
    data = []
    for r in rows:
        data.append({
            'id': r['id'],
            'complaint_id': r['complaint_id'],
            'category': r['category'],
            'description': r['description'],
            'severity': r['severity'],
            'priority': r['priority'],
            'latitude': r['latitude'],
            'longitude': r['longitude'],
            'address': r['address'],
            'department': r['department'],
            'status': r['status'],
            'image': r['image'],
            'created_at': str(r['created_at'])
        })
    return jsonify({'complaints': data, 'count': len(data)})

@app.route('/api/stats')
def api_stats():
    """Chart.js aggregated statistics endpoint."""
    # 1. By Category
    cat_rows = query_db("SELECT category, COUNT(*) as cnt FROM complaints GROUP BY category ORDER BY cnt DESC;")
    categories = {r['category']: r['cnt'] for r in cat_rows}

    # 2. By Status
    status_rows = query_db("SELECT status, COUNT(*) as cnt FROM complaints GROUP BY status;")
    statuses = {r['status']: r['cnt'] for r in status_rows}

    # 3. By Department
    dept_rows = query_db("SELECT department, COUNT(*) as cnt FROM complaints GROUP BY department ORDER BY cnt DESC;")
    departments = {r['department']: r['cnt'] for r in dept_rows}

    # 4. Severity Distribution
    sev_rows = query_db("SELECT severity, COUNT(*) as cnt FROM complaints GROUP BY severity;")
    severities = {r['severity']: r['cnt'] for r in sev_rows}

    # 5. Timeline (last 7 days or sample dates)
    timeline_rows = query_db("SELECT SUBSTR(created_at, 1, 10) as report_date, COUNT(*) as cnt FROM complaints GROUP BY report_date ORDER BY report_date ASC LIMIT 7;")
    timeline = [{'date': r['report_date'], 'count': r['cnt']} for r in timeline_rows]

    return jsonify({
        'categories': categories,
        'statuses': statuses,
        'departments': departments,
        'severities': severities,
        'timeline': timeline
    })

@app.route('/api/hotspots')
def api_hotspots():
    """Hotspot clusters calculation for Admin Map."""
    # Cluster complaints by ward keyword or proximity
    complaints = query_db("SELECT id, complaint_id, address, latitude, longitude, status, severity, category FROM complaints WHERE status != 'RESOLVED';")
    
    wards = {}
    for c in complaints:
        addr = c['address'] or ""
        # Search for Ward X
        match = re.search(r'Ward\s*(\d+)', addr, re.IGNORECASE)
        ward_name = f"Ward {match.group(1)}" if match else "Downtown Sector"
        if ward_name not in wards:
            wards[ward_name] = {'count': 0, 'critical': 0, 'items': [], 'lat': c['latitude'], 'lng': c['longitude']}
        wards[ward_name]['count'] += 1
        if c['severity'] == 'CRITICAL':
            wards[ward_name]['critical'] += 1
        wards[ward_name]['items'].append(c['complaint_id'])

    hotspot_list = []
    for k, v in wards.items():
        hotspot_list.append({
            'ward': k,
            'count': v['count'],
            'critical_count': v['critical'],
            'lat': v['lat'],
            'lng': v['lng'],
            'density_level': 'High' if v['count'] >= 3 else 'Medium'
        })

    hotspot_list.sort(key=lambda x: x['count'], reverse=True)
    return jsonify({'hotspots': hotspot_list})

# ==========================================
# ERROR HANDLERS
# ==========================================

@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_server_error(e):
    return render_template('500.html'), 500

# Initialize SQLite database with seed data if not present
init_db()

# ==========================================
# APPLICATION STARTUP
# ==========================================

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    print("=" * 60)
    print("CivicFix AI - Smart Civic Reporting Platform")
    print("AI Simulation Engine: Active (Extensible for PyTorch/YOLO)")
    print("Demo Admin:   admin@civicfix.com  / Admin@123")
    print("Demo Citizen: user@civicfix.com   / User@123")
    print(f"Server running at: http://127.0.0.1:{port}/")
    print("=" * 60)
    app.run(host='0.0.0.0', port=port, debug=False)
