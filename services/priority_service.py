"""
Priority Calculation Service for CivicFix AI
Evaluates complaint priority using multi-factor heuristics:
- Severity level
- Category intrinsic safety risk
- Location hazard (e.g. major arterial or pedestrian zone)
- Complaint clustering / nearby density
"""

import math

def calculate_distance_km(lat1, lon1, lat2, lon2):
    """Haversine formula to compute distance in km between two GPS coordinates."""
    if None in (lat1, lon1, lat2, lon2):
        return 9999.0
    r = 6371.0 # Earth radius in km
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return r * c

# Category base safety risk weights (1-10)
CATEGORY_RISK_WEIGHTS = {
    "Water Leakage": 9.0,        # Electrical hazard, road collapse, resource loss
    "Drainage Problem": 8.5,     # Flooding, contamination, disease vector
    "Pothole": 8.0,              # Vehicle collisions, two-wheeler fatal accidents
    "Damaged Road": 7.5,         # Transit disruption, vehicle damage
    "Broken Streetlight": 6.5,   # Night crime vulnerability, pedestrian collisions
    "Garbage/Waste": 6.0,        # Public health, pest proliferation, odor
    "Broken Infrastructure": 5.5,# Tripping hazards, property damage
    "Other": 4.0
}

SEVERITY_WEIGHTS = {
    "CRITICAL": 10.0,
    "HIGH": 7.5,
    "MEDIUM": 5.0,
    "LOW": 2.5
}

def calculate_priority(severity: str, category: str, address: str = "", lat: float = None, lon: float = None, nearby_complaints: list = None) -> dict:
    """
    Computes an objective priority score (0 - 100) and classifies into:
    CRITICAL, HIGH, MEDIUM, LOW.
    """
    sev_upper = (severity or "MEDIUM").upper()
    cat_norm = category or "Other"
    
    # 1. Base Severity Score (Max 40 points)
    sev_score = SEVERITY_WEIGHTS.get(sev_upper, 5.0) * 4.0
    
    # 2. Category Hazard Weight (Max 30 points)
    cat_risk = CATEGORY_RISK_WEIGHTS.get(cat_norm, 4.0)
    cat_score = cat_risk * 3.0
    
    # 3. Location / Infrastructure Keyword Hazard (Max 15 points)
    loc_score = 0.0
    addr_lower = (address or "").lower()
    high_impact_keywords = ["highway", "avenue", "hospital", "school", "main road", "crossing", "metro", "station", "bridge", "intersection"]
    for kw in high_impact_keywords:
        if kw in addr_lower:
            loc_score = 15.0
            break
    if loc_score == 0 and ("street" in addr_lower or "road" in addr_lower):
        loc_score = 7.5
        
    # 4. Nearby Cluster Density Penalty (Max 15 points)
    cluster_score = 0.0
    nearby_count = 0
    if nearby_complaints and lat is not None and lon is not None:
        for c in nearby_complaints:
            # Skip checking same complaint if ID exists
            clat = c.get('latitude') if isinstance(c, dict) else c['latitude']
            clon = c.get('longitude') if isinstance(c, dict) else c['longitude']
            cstatus = c.get('status') if isinstance(c, dict) else c['status']
            
            if clat is not None and clon is not None and cstatus != 'RESOLVED':
                dist = calculate_distance_km(lat, lon, float(clat), float(clon))
                if dist <= 0.5: # within 500 meters
                    nearby_count += 1
                    
        # Every nearby active issue adds 3 points up to 15
        cluster_score = min(nearby_count * 3.0, 15.0)

    total_score = sev_score + cat_score + loc_score + cluster_score

    # Determine priority tier
    if total_score >= 80 or sev_upper == "CRITICAL":
        priority = "CRITICAL"
    elif total_score >= 60 or (sev_upper == "HIGH" and total_score >= 50):
        priority = "HIGH"
    elif total_score >= 35:
        priority = "MEDIUM"
    else:
        priority = "LOW"

    return {
        "priority": priority,
        "score": round(total_score, 1),
        "breakdown": {
            "severity_score": sev_score,
            "category_risk_score": cat_score,
            "location_safety_score": loc_score,
            "cluster_density_score": cluster_score,
            "nearby_active_count": nearby_count
        },
        "reasoning": f"Calculated score {round(total_score, 1)}/100 based on {sev_upper} severity ({sev_score}pts), {cat_norm} public safety impact ({cat_score}pts), location proximity ({loc_score}pts), and {nearby_count} adjacent active reports ({cluster_score}pts)."
    }
