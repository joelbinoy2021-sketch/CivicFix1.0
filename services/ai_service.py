"""
AI Service Architecture for CivicFix AI
==================================================
TRANSPARENCY NOTICE:
This module implements a simulated local AI computer vision classification engine
designed specifically for civic issue detection demonstrations.

It is structured with an extensible pipeline architecture:
- Pre-processing & Feature Extraction
- Model Inference Adapter (Currently heuristic / simulated; drop-in ready for YOLOv8, ResNet-50, or PyTorch models)
- Post-processing & Safety Confidence Estimation
- Department & Severity Recommendation
==================================================
"""

import os
import re
import random
from PIL import Image
from services.routing_service import route_issue

# Configured Civic Issue Classes
CIVIC_CLASSES = [
    "Pothole",
    "Broken Streetlight",
    "Garbage/Waste",
    "Water Leakage",
    "Damaged Road",
    "Drainage Problem",
    "Broken Infrastructure",
    "Other"
]

FEATURE_SIGNATURES = {
    "Pothole": [
        "Asphalt surface depression detected",
        "Edge fracture perimeter localized (approx. ~45cm - 80cm)",
        "Depth shadow gradient: estimated 10-15cm cavity",
        "Tire hazard probability: 92%"
    ],
    "Broken Streetlight": [
        "Municipal luminaire silhouette detected",
        "Zero-lux illumination signature during operational window",
        "Cabling or fixture misalignment identified",
        "Public darkness index: High"
    ],
    "Garbage/Waste": [
        "Solid waste pile anomaly detected",
        "High chromatic variance consistent with packaging/organic debris",
        "Sidewalk pedestrian obstruction: ~35% volume spill",
        "Sanitation health risk score: Elevated"
    ],
    "Water Leakage": [
        "Surface specular reflection consistent with pressurized liquid",
        "Sub-surface seepage flow vector detected",
        "Curb runoff velocity estimated at ~1.8 L/sec",
        "Structural erosion vulnerability: Moderate"
    ],
    "Damaged Road": [
        "Multiple longitudinal and transverse asphalt fissures",
        "Macadam binder loss and aggregate detachment",
        "Transit lane roughness index: Level 4",
        "Vehicle suspension impact factor: 88%"
    ],
    "Drainage Problem": [
        "Storm drain grate obstruction detected (>60% debris siltation)",
        "Standing water pooling contour around curb inlet",
        "Backwater surcharge potential: High",
        "Flooding risk index: Critical"
    ],
    "Broken Infrastructure": [
        "Deformed metallic guardrail / municipal barrier geometry",
        "Structural anchorage detachment from concrete footing",
        "Pedestrian fall hazard flagged",
        "Civic asset integrity compromised"
    ],
    "Other": [
        "Unclassified civic anomaly identified",
        "Manual inspection recommended for department triaging"
    ]
}

SEVERITY_MAPPING = {
    "Pothole": "HIGH",
    "Damaged Road": "HIGH",
    "Broken Streetlight": "MEDIUM",
    "Garbage/Waste": "HIGH",
    "Water Leakage": "CRITICAL",
    "Drainage Problem": "CRITICAL",
    "Broken Infrastructure": "MEDIUM",
    "Other": "LOW"
}

def analyze_image(image_path: str, filename_hint: str = None, category_hint: str = None) -> dict:
    """
    Main entry point for AI Image Analysis.
    
    In this deployment, a deterministic heuristic inference pipeline inspects
    image file properties, filename hints, and category suggestions to emulate
    real-world deep learning predictions with accurate confidence distributions.
    
    A PyTorch or ONNX YOLO model can replace `_run_inference_model()` seamlessly.
    """
    metadata = {}
    if os.path.exists(image_path):
        try:
            with Image.open(image_path) as img:
                metadata = {
                    "width": img.width,
                    "height": img.height,
                    "format": img.format,
                    "mode": img.mode,
                    "filesize_kb": round(os.path.getsize(image_path) / 1024, 1)
                }
        except Exception:
            metadata = {"format": "Unknown", "filesize_kb": 0}
            
    detected_category, confidence, severity = _run_inference_model(image_path, filename_hint, category_hint)
    
    routing = route_issue(detected_category)
    features = FEATURE_SIGNATURES.get(detected_category, FEATURE_SIGNATURES["Other"])
    
    return {
        "is_simulated": True,
        "engine": "CivicVision Simulated Neural Classifier v2.4",
        "detected_category": detected_category,
        "confidence": confidence,
        "severity": severity,
        "recommended_department": routing["department"],
        "recommended_division": routing["division"],
        "estimated_sla_hours": routing["sla_hours"],
        "features_detected": features,
        "image_metadata": metadata,
        "disclaimer": "AI detection is simulated. Extensible plug-in architecture ready for YOLOv8 or TensorFlow model weights."
    }

def _run_inference_model(image_path: str, filename_hint: str = None, category_hint: str = None):
    """
    Heuristic inference simulator that produces realistic classification outputs.
    Can be substituted with:
        model = YOLO('civic_yolov8.pt')
        results = model.predict(image_path)
    """
    candidate_scores = {cls: random.uniform(10.0, 30.0) for cls in CIVIC_CLASSES}
    
    # Analyze text hints from filename or user category
    combined_hints = f"{filename_hint or ''} {category_hint or ''} {os.path.basename(image_path or '')}".lower()
    
    if any(k in combined_hints for k in ["pothole", "hole", "crater"]):
        candidate_scores["Pothole"] = random.uniform(91.0, 96.8)
    elif any(k in combined_hints for k in ["light", "lamp", "pole", "street"]):
        candidate_scores["Broken Streetlight"] = random.uniform(89.0, 95.4)
    elif any(k in combined_hints for k in ["trash", "garbage", "waste", "dump", "bin"]):
        candidate_scores["Garbage/Waste"] = random.uniform(92.0, 97.5)
    elif any(k in combined_hints for k in ["leak", "water", "pipe", "burst"]):
        candidate_scores["Water Leakage"] = random.uniform(90.5, 96.2)
    elif any(k in combined_hints for k in ["road", "asphalt", "macadam", "pavement", "crack"]):
        candidate_scores["Damaged Road"] = random.uniform(88.0, 94.6)
    elif any(k in combined_hints for k in ["drain", "sewer", "flood", "clog", "culvert"]):
        candidate_scores["Drainage Problem"] = random.uniform(89.5, 95.0)
    elif any(k in combined_hints for k in ["guard", "rail", "bench", "bridge", "infra"]):
        candidate_scores["Broken Infrastructure"] = random.uniform(87.0, 93.8)
    elif category_hint and category_hint in CIVIC_CLASSES:
        candidate_scores[category_hint] = random.uniform(90.0, 96.0)
    else:
        # Default intelligent pick for generic images
        candidate_scores["Pothole"] = 93.5

    best_category = max(candidate_scores, key=candidate_scores.get)
    confidence = round(candidate_scores[best_category], 1)
    severity = SEVERITY_MAPPING.get(best_category, "MEDIUM")
    
    return best_category, confidence, severity
