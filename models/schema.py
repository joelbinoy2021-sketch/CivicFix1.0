import os
import sqlite3
from werkzeug.security import generate_password_hash
from datetime import datetime, timedelta

DATABASE_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'civicfix.db')

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    phone TEXT,
    role TEXT NOT NULL DEFAULT 'CITIZEN',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS departments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    description TEXT
);

CREATE TABLE IF NOT EXISTS complaints (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    complaint_id TEXT UNIQUE NOT NULL,
    user_id INTEGER NOT NULL,
    image TEXT,
    category TEXT NOT NULL,
    description TEXT NOT NULL,
    ai_prediction TEXT,
    ai_confidence REAL,
    severity TEXT NOT NULL,
    priority TEXT NOT NULL,
    latitude REAL,
    longitude REAL,
    address TEXT,
    department TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'REPORTED',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    complaint_id TEXT,
    message TEXT NOT NULL,
    is_read INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    complaint_id TEXT NOT NULL,
    user_id INTEGER NOT NULL,
    rating INTEGER NOT NULL,
    comment TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
"""

DEPARTMENTS_SEED = [
    ("Public Works Department", "Responsible for roads, pavements, potholes, bridges, and primary municipal transit routes."),
    ("Electrical Department", "Responsible for streetlighting, grid wiring, public illumination, and electrical safety."),
    ("Waste Management Department", "Responsible for trash collection, illegal dumping, public bins, and recycling management."),
    ("Water Supply Department", "Responsible for drinking water mains, pipeline leaks, pressure issues, and public hydrants."),
    ("Sanitation/Drainage Department", "Responsible for sewage systems, storm drains, manholes, overflow, and waterlogging."),
    ("Municipal Infrastructure Department", "Responsible for parks, public benches, guard rails, footbridges, and civic facilities."),
    ("General Civic Department", "Responsible for miscellaneous civic requests, community complaints, and inter-agency coordination.")
]

def init_db(force_recreate=False):
    """Initialize database tables and seed sample data if not already present."""
    conn = sqlite3.connect(DATABASE_PATH)
    cur = conn.cursor()
    
    if force_recreate:
        cur.execute("DROP TABLE IF EXISTS feedback;")
        cur.execute("DROP TABLE IF EXISTS notifications;")
        cur.execute("DROP TABLE IF EXISTS complaints;")
        cur.execute("DROP TABLE IF EXISTS departments;")
        cur.execute("DROP TABLE IF EXISTS users;")
        conn.commit()

    cur.executescript(SCHEMA_SQL)
    conn.commit()

    # Seed Departments
    for name, desc in DEPARTMENTS_SEED:
        cur.execute("INSERT OR IGNORE INTO departments (name, description) VALUES (?, ?);", (name, desc))
    conn.commit()

    # Seed Admin User
    admin_email = "admin@civicfix.com"
    cur.execute("SELECT id FROM users WHERE email = ?;", (admin_email,))
    admin_row = cur.fetchone()
    if not admin_row:
        admin_pass = generate_password_hash("Admin@123")
        cur.execute(
            "INSERT INTO users (name, email, password, phone, role) VALUES (?, ?, ?, ?, ?);",
            ("Municipal Administrator", admin_email, admin_pass, "+1 (555) 019-2831", "ADMIN")
        )
        conn.commit()
        admin_id = cur.lastrowid
    else:
        admin_id = admin_row[0]

    # Seed Citizen Demo User
    citizen_email = "user@civicfix.com"
    cur.execute("SELECT id FROM users WHERE email = ?;", (citizen_email,))
    citizen_row = cur.fetchone()
    if not citizen_row:
        citizen_pass = generate_password_hash("User@123")
        cur.execute(
            "INSERT INTO users (name, email, password, phone, role) VALUES (?, ?, ?, ?, ?);",
            ("Jane Citizen", citizen_email, citizen_pass, "+1 (555) 438-9921", "CITIZEN")
        )
        conn.commit()
        citizen_id = cur.lastrowid
    else:
        citizen_id = citizen_row[0]

    # Check if demo complaints exist, if not seed them
    cur.execute("SELECT COUNT(*) FROM complaints;")
    complaint_count = cur.fetchone()[0]

    if complaint_count == 0:
        now = datetime.now()
        demo_complaints = [
            (
                "CF-2026-00124",
                citizen_id,
                "demo_pothole.jpg",
                "Pothole",
                "Large deep pothole on Main Road near Ward 5 intersection causing traffic slowdown and tire damage.",
                "Pothole (Severe asphalt depression)",
                94.8,
                "HIGH",
                "HIGH",
                40.7138,
                -74.0045,
                "145 Main Road, Ward 5, Downtown",
                "Public Works Department",
                "IN PROGRESS",
                (now - timedelta(days=2, hours=4)).strftime('%Y-%m-%d %H:%M:%S'),
                (now - timedelta(hours=6)).strftime('%Y-%m-%d %H:%M:%S')
            ),
            (
                "CF-2026-00120",
                citizen_id,
                "demo_streetlight.jpg",
                "Broken Streetlight",
                "Streetlight lamp completely dark for the past 4 nights. Low visibility creating pedestrian safety risk.",
                "Broken Streetlight (Luminaire failure)",
                91.5,
                "MEDIUM",
                "MEDIUM",
                40.7165,
                -74.0080,
                "82 Elm Street, Ward 5, Westside",
                "Electrical Department",
                "RESOLVED",
                (now - timedelta(days=5)).strftime('%Y-%m-%d %H:%M:%S'),
                (now - timedelta(days=1)).strftime('%Y-%m-%d %H:%M:%S')
            ),
            (
                "CF-2026-00125",
                citizen_id,
                "demo_garbage.jpg",
                "Garbage/Waste",
                "Overflowing community dump bins spilling onto the pavement near the public school boundary.",
                "Garbage/Waste (Overflowing municipal dumpster)",
                96.2,
                "HIGH",
                "HIGH",
                40.7112,
                -74.0010,
                "310 Oak Avenue, Ward 7, Market District",
                "Waste Management Department",
                "ASSIGNED",
                (now - timedelta(days=1, hours=2)).strftime('%Y-%m-%d %H:%M:%S'),
                (now - timedelta(hours=14)).strftime('%Y-%m-%d %H:%M:%S')
            ),
            (
                "CF-2026-00126",
                citizen_id,
                "demo_waterleak.jpg",
                "Water Leakage",
                "Underground pipeline ruptured under curb, pressurized clean water continuously flooding street gutter.",
                "Water Leakage (High-pressure main line fracture)",
                93.4,
                "CRITICAL",
                "CRITICAL",
                40.7180,
                -74.0032,
                "45 Pine Road & 4th Avenue, Ward 5, Northside",
                "Water Supply Department",
                "IN PROGRESS",
                (now - timedelta(hours=18)).strftime('%Y-%m-%d %H:%M:%S'),
                (now - timedelta(hours=2)).strftime('%Y-%m-%d %H:%M:%S')
            ),
            (
                "CF-2026-00127",
                citizen_id,
                "demo_road.jpg",
                "Damaged Road",
                "Extensive road surface cracking and missing pavement tiles following recent heavy rains.",
                "Damaged Road (Severe macadam degradation)",
                89.7,
                "HIGH",
                "HIGH",
                40.7100,
                -74.0095,
                "520 Harbor Boulevard, Ward 7, South Port",
                "Public Works Department",
                "REPORTED",
                (now - timedelta(hours=5)).strftime('%Y-%m-%d %H:%M:%S'),
                (now - timedelta(hours=5)).strftime('%Y-%m-%d %H:%M:%S')
            ),
            (
                "CF-2026-00128",
                citizen_id,
                "demo_drainage.jpg",
                "Drainage Problem",
                "Stormwater drain blocked by heavy silt and debris; rainwater back-surging into sidewalk.",
                "Drainage Problem (Clogged municipal culvert)",
                92.1,
                "CRITICAL",
                "CRITICAL",
                40.7142,
                -74.0022,
                "19 Liberty Square, Ward 5, Central Plaza",
                "Sanitation/Drainage Department",
                "IN PROGRESS",
                (now - timedelta(days=1, hours=8)).strftime('%Y-%m-%d %H:%M:%S'),
                (now - timedelta(hours=4)).strftime('%Y-%m-%d %H:%M:%S')
            ),
            (
                "CF-2026-00129",
                citizen_id,
                "demo_infrastructure.jpg",
                "Broken Infrastructure",
                "Pedestrian guardrail bent and broken away from concrete foundation near bus shelter.",
                "Broken Infrastructure (Compromised pedestrian barrier)",
                90.3,
                "LOW",
                "LOW",
                40.7195,
                -74.0068,
                "204 Maple Drive, Ward 2, Suburban Edge",
                "Municipal Infrastructure Department",
                "RESOLVED",
                (now - timedelta(days=7)).strftime('%Y-%m-%d %H:%M:%S'),
                (now - timedelta(days=3)).strftime('%Y-%m-%d %H:%M:%S')
            )
        ]

        for item in demo_complaints:
            cur.execute("""
                INSERT INTO complaints (
                    complaint_id, user_id, image, category, description,
                    ai_prediction, ai_confidence, severity, priority,
                    latitude, longitude, address, department, status,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, item)

        # Seed sample notifications for Jane Citizen
        notifications_data = [
            (citizen_id, "CF-2026-00124", "Your complaint CF-2026-00124 (Pothole) has been assigned to the Public Works Department.", 1, (now - timedelta(days=2)).strftime('%Y-%m-%d %H:%M:%S')),
            (citizen_id, "CF-2026-00124", "Your complaint CF-2026-00124 is now IN PROGRESS. Field crew dispatched.", 0, (now - timedelta(hours=6)).strftime('%Y-%m-%d %H:%M:%S')),
            (citizen_id, "CF-2026-00120", "Your complaint CF-2026-00120 (Broken Streetlight) has been RESOLVED. Thank you for making our city safer!", 0, (now - timedelta(days=1)).strftime('%Y-%m-%d %H:%M:%S')),
            (citizen_id, "CF-2026-00126", "Your complaint CF-2026-00126 (Water Leakage) was escalated to CRITICAL priority by AI safety heuristic.", 0, (now - timedelta(hours=2)).strftime('%Y-%m-%d %H:%M:%S'))
        ]
        for notif in notifications_data:
            cur.execute("INSERT INTO notifications (user_id, complaint_id, message, is_read, created_at) VALUES (?, ?, ?, ?, ?);", notif)

        # Seed feedback for resolved complaint CF-2026-00120
        cur.execute("""
            INSERT INTO feedback (complaint_id, user_id, rating, comment, created_at)
            VALUES (?, ?, ?, ?, ?);
        """, ("CF-2026-00120", citizen_id, 5, "Streetlight was repaired within 48 hours. Excellent speed and communication!", (now - timedelta(hours=18)).strftime('%Y-%m-%d %H:%M:%S')))

        conn.commit()

    conn.close()

if __name__ == '__main__':
    init_db()
    print("Database initialized successfully at", DATABASE_PATH)
