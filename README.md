# CivicFix AI
**Report. Resolve. Improve.**  
*AI-powered civic issue reporting for smarter and safer communities.*

---

## 1. Project Overview

**CivicFix AI** is an end-to-end civic issue reporting, automated triage, and municipal resolution platform. It bridges the gap between citizens experiencing public infrastructure failures (potholes, dark streetlights, overflowing waste, water pipe bursts, drainage overflows) and the municipal administrative teams responsible for fixing them.

By integrating computer vision inference architectures, browser-based GPS telemetry, automated departmental dispatch matrices, and geospatial hotspot clustering, CivicFix AI transforms raw citizen evidence into actionable municipal work orders with full transparency and lifecycle tracking.

---

## 2. Problem Statement & Solution

### The Civic Problem
* **Fragmented Reporting:** Citizens struggle to navigate complex bureaucratic structures to find which department handles what problem.
* **Delayed Response & Safety Hazards:** Critical hazards (e.g., exposed live wiring or deep potholes on highways) sit unaddressed alongside minor cosmetic issues without intelligent risk prioritization.
* **Lack of Visibility:** Citizens submit complaints into opaque portals with no real-time status feedback, leading to duplicate complaints and civic disillusionment.

### The CivicFix AI Solution
* **Instant Photographic Capture & AI Classification:** Citizens take a photo; the system classifies the defect and assesses severity.
* **Automated Municipal Routing:** The platform routes issues directly to the specific division (e.g., *Public Works*, *Electrical*, *Sanitation/Drainage*).
* **Objective Safety Prioritization:** An algorithm calculates a priority tier (**LOW**, **MEDIUM**, **HIGH**, **CRITICAL**) based on hazard category, severity, road proximity, and local complaint density.
* **Geospatial Hotspots & Citizen Loop:** City authorities identify problem areas on an interactive GIS map, while citizens receive notifications and rate repairs upon resolution.

---

## 3. Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | HTML5, CSS3 (Modern Smart-City Design System), JavaScript (ES6+), Font Awesome 6 |
| **Mapping & GIS** | Leaflet.js, OpenStreetMap Tiles, Browser Geolocation API |
| **Data Visualizations** | Chart.js 4 (Doughnut, Bar, Horizontal Bar, Line, Polar Area) |
| **Backend & APIs** | Python 3.14 / 3.x, Flask 3.1, Werkzeug (Security & File Uploads) |
| **Database** | SQLite3 with Foreign Key Enforcement & Parameterized Queries |
| **AI / Machine Learning** | Modular Simulated Local Vision Engine (`services/ai_service.py`), ready for PyTorch, YOLOv8, or TensorFlow |

---

## 4. System Architecture & Workflow

```
 Citizen
   │
   ├─► 1. Capture Field Photo
   │
   ├─► 2. AI Computer Vision Pipeline (Classification & Severity Suggestion)
   │
   ├─► 3. GPS Coordinate Logging (Geolocation API & Draggable Leaflet Pin)
   │
   ▼
CivicFix Routing & Prioritization Service
   │
   ├─► Department Dispatch (Public Works, Electrical, Waste, Water, Drainage)
   ├─► Dynamic Priority Scoring (Severity + Road Safety Hazard + Nearby Clusters)
   ▼
Relational Database (SQLite)
   │
   ├─► Unique Complaint ID Generated (e.g. CF-2026-00024)
   ├─► Real-Time Notification Logged for Citizen
   ▼
Municipal Admin & Department Console
   │
   ├─► Triage & Work Order Status Update (Reported ➔ Assigned ➔ In Progress ➔ Resolved)
   ├─► Hotspot Cluster Density Visualizer (Ward Hazard Concentration)
   ├─► Dispatch Notes Dispatched to Citizen Notification Feed
   ▼
Citizen Resolution Feedback (Star Rating & Satisfaction Review)
```

---

## 5. Simulated vs. Real Components Disclosure

In accordance with transparent engineering principles:
* **AI Computer Vision Pipeline:** Currently runs an extensible, heuristic-based local simulation (`services/ai_service.py`) that returns realistic feature signatures, bounding contours, and confidence intervals (90–97%). It does **not** falsely claim to run multi-gigabyte neural weights out of the box, but is architected with standard tensor-ready function signatures for drop-in integration with **YOLOv8** (`.pt`), **PyTorch**, or **TensorFlow/ONNX** models.
* **Geocoding:** Uses browser HTML5 `navigator.geolocation` with Nominatim OpenStreetMap reverse geocoding fallback.
* **Database & File Storage:** Fully real, persistent SQLite database (`civicfix.db`) and local filesystem image storage (`static/uploads/`).

---

## 6. Database Schema (`civicfix.db`)

* **`users`**: User identity, role (`CITIZEN` or `ADMIN`), hashed passwords, phone number.
* **`complaints`**: Complaint ID (`CF-YYYY-NNNNN`), citizen foreign key, image filename, category, description, AI prediction label, confidence score, severity, priority, GPS latitude/longitude, human-readable address, target department, status (`REPORTED`, `ASSIGNED`, `IN PROGRESS`, `RESOLVED`, `REJECTED`), timestamps.
* **`departments`**: Municipal authorities (Public Works, Electrical, Waste Management, Water Supply, Sanitation/Drainage, Municipal Infrastructure, General Civic).
* **`notifications`**: Citizen notification ledger with read/unread tracking and direct complaint links.
* **`feedback`**: Post-resolution audit records including 1–5 star rating and citizen comments.

---

## 7. Demo Accounts & Credentials

The application automatically seeds demonstration accounts and realistic civic complaints on first run:

| Role | Email | Password | Access Privileges |
|---|---|---|---|
| **Municipal Administrator** | `admin@civicfix.com` | `Admin@123` | Full Admin Dashboard, Ticket Triage, Status Modifications, Hotspot Map, Analytics |
| **Citizen Reporter** | `user@civicfix.com` | `User@123` | Report Issues, Live AI Preview, My Complaints, Notifications, Feedback Rating |

*(Quick-fill buttons are provided on the Login page for convenience during evaluation).*

---

## 8. Installation & Setup Instructions

### Prerequisites
* Python 3.8+ (Python 3.10–3.14 supported)
* Web browser (Chrome, Firefox, Safari, Edge)

### Step 1: Navigate to Project Directory
```powershell
cd C:\Users\user\.gemini\antigravity\scratch\CivicFix
```

### Step 2: Install Dependencies
```powershell
python -m pip install -r requirements.txt
```

### Step 3: Run the Application
```powershell
python app.py
```

### Step 4: Access in Browser
Open your browser and navigate to:
```
http://127.0.0.1:5000/
```

---

## 9. Key Features Implemented

1. **Responsive Smart-City Interface:** Clean, modern CSS styling responsive across mobile phones, tablets, laptops, and desktop screens.
2. **Citizen Issue Reporting:** Image upload with camera access, live client-side thumbnail preview, and automated form synchronization.
3. **Real-Time AI Preview:** Instant classification with animated confidence gauge and extracted feature signatures.
4. **Interactive Leaflet GPS Picker:** Draggable pin on Leaflet.js with live coordinate synchronization and "Use My GPS" geolocation button.
5. **Dynamic Priority & Routing Engine:** Multi-factor scoring assessing intrinsic category danger, arterial road keywords, and nearby active complaint density.
6. **Unique Complaint Tracking:** Unique sequential IDs (e.g. `CF-2026-00124`) with a visual 4-step progress timeline.
7. **Comprehensive Citizen Portal:** My Reports dashboard with status filter tabs (Reported, Assigned, In Progress, Resolved) and keyword search.
8. **Notification System:** Real-time bell counter in navigation, event dispatches on status changes, and mark-as-read controls.
9. **Citizen Feedback Loop:** 5-star interactive rating and comment submission upon resolution.
10. **Administrative Command Center:**
    * 5 Key Performance Stat Cards.
    * 5 Interactive Chart.js Visualizations (Issues by Category, Status, Department, Reports Over Time, and Severity Risk).
    * Searchable, multi-filter complaint management table.
    * Complaint triage modal to alter status, reassign departments, adjust priority, and append field notes.
11. **Geospatial Hotspots & Maps:**
    * Color-coded map pins: **Red** (Critical), **Orange** (High), **Yellow** (Medium), **Green** (Resolved).
    * Hotspot cluster visualization with ward density alerts (e.g., "Ward 5: High Issue Concentration").
12. **Role-Based Security:** Password hashing via Werkzeug, session protection, input validation, and role-based route guards.

---

## 10. Future AI & Roadmap Enhancements

* **YOLOv8 Edge Inference:** Direct integration of pretrained weights on municipal road damage datasets.
* **Duplicate Complaint Detection:** Embedding comparisons via sentence transformers and image hashing (pHash) to detect identical incident reports.
* **Predictive Maintenance:** Machine learning forecasting to predict water main fractures or road degradation prior to structural failure.
* **Mobile Android/iOS App:** Native mobile client with background push notifications and camera EXIF extraction.
* **Civic AI Assistant:** Voice-enabled multilingual chatbot for citizen grievance filing.
* **Municipal IoT Integration:** Telemetry ingest from smart streetlights and water pressure sensors.
