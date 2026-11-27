"""
Routing Service for CivicFix AI
Maps detected civic issue categories to responsible municipal departments and divisions.
"""

CATEGORY_DEPARTMENT_MAPPING = {
    "Pothole": {
        "department": "Public Works Department",
        "division": "Road Maintenance & Asphalt Engineering",
        "sla_hours": 48
    },
    "Damaged Road": {
        "department": "Public Works Department",
        "division": "Civil Infrastructure & Pavement Division",
        "sla_hours": 72
    },
    "Broken Streetlight": {
        "department": "Electrical Department",
        "division": "Municipal Lighting & Power Safety",
        "sla_hours": 24
    },
    "Garbage/Waste": {
        "department": "Waste Management Department",
        "division": "Solid Waste Collection & Public Sanitation",
        "sla_hours": 18
    },
    "Water Leakage": {
        "department": "Water Supply Department",
        "division": "Pipeline Rapid Response & Hydro-Operations",
        "sla_hours": 12
    },
    "Drainage Problem": {
        "department": "Sanitation/Drainage Department",
        "division": "Stormwater & Sewer Drainage Division",
        "sla_hours": 24
    },
    "Broken Infrastructure": {
        "department": "Municipal Infrastructure Department",
        "division": "Public Assets, Bridges & Parks Division",
        "sla_hours": 96
    },
    "Other": {
        "department": "General Civic Department",
        "division": "Citizen Affairs & Community Services",
        "sla_hours": 72
    }
}

def route_issue(category_name: str) -> dict:
    """
    Given an issue category, return the target municipal department,
    internal division, and SLA resolution guideline.
    """
    normalized = category_name.strip() if category_name else "Other"
    
    # Direct match or substring fallback
    if normalized in CATEGORY_DEPARTMENT_MAPPING:
        return CATEGORY_DEPARTMENT_MAPPING[normalized]
    
    for key, value in CATEGORY_DEPARTMENT_MAPPING.items():
        if key.lower() in normalized.lower() or normalized.lower() in key.lower():
            return value
            
    return CATEGORY_DEPARTMENT_MAPPING["Other"]

def get_all_departments():
    """List distinct department names configured in the routing matrix."""
    return sorted(list({v["department"] for v in CATEGORY_DEPARTMENT_MAPPING.values()}))
