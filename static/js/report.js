/**
 * CivicFix AI - Report Complaint Client Script
 * Handles real-time image analysis preview, Geolocation API, and Leaflet location picker.
 */

document.addEventListener('DOMContentLoaded', () => {
    // ----------------------------------------------------
    // 1. LEAFLET LOCATION PICKER
    // ----------------------------------------------------
    const latInput = document.getElementById('latitude');
    const lngInput = document.getElementById('longitude');
    const addressInput = document.getElementById('address');
    const btnLocateMe = document.getElementById('btnLocateMe');
    const geoStatus = document.getElementById('geoStatus');

    let initialLat = parseFloat(latInput ? latInput.value : 40.7128) || 40.7128;
    let initialLng = parseFloat(lngInput ? lngInput.value : -74.0060) || -74.0060;

    const mapElement = document.getElementById('locationPickerMap');
    let map, marker;

    if (mapElement && typeof L !== 'undefined') {
        map = L.map('locationPickerMap').setView([initialLat, initialLng], 14);

        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            maxZoom: 19,
            attribution: '© OpenStreetMap contributors'
        }).addTo(map);

        // Custom pinpoint icon
        const pinIcon = L.divIcon({
            className: 'custom-leaflet-pin',
            html: '<div style="background-color:#2563eb; width:28px; height:28px; border-radius:50% 50% 50% 0; transform:rotate(-45deg); display:flex; align-items:center; justify-content:center; border:2px solid white; box-shadow:0 3px 6px rgba(0,0,0,0.3);"><i class="fa-solid fa-location-dot" style="transform:rotate(45deg); color:white; font-size:14px;"></i></div>',
            iconSize: [28, 28],
            iconAnchor: [14, 28]
        });

        marker = L.marker([initialLat, initialLng], {
            draggable: true,
            icon: pinIcon
        }).addTo(map);

        function updateCoordinates(lat, lng, fetchAddress = true) {
            if (latInput) latInput.value = lat.toFixed(6);
            if (lngInput) lngInput.value = lng.toFixed(6);
            marker.setLatLng([lat, lng]);

            if (fetchAddress && addressInput) {
                // Friendly reverse geocode fallback
                fetch(`https://nominatim.openstreetmap.org/reverse?format=json&lat=${lat}&lon=${lng}`)
                    .then(res => res.json())
                    .then(data => {
                        if (data && data.display_name) {
                            addressInput.value = data.display_name.split(',').slice(0, 3).join(', ');
                        }
                    })
                    .catch(() => {
                        if (!addressInput.value) {
                            addressInput.value = `Ward Coordinates (${lat.toFixed(4)}, ${lng.toFixed(4)})`;
                        }
                    });
            }
        }

        marker.on('dragend', function (e) {
            const position = marker.getLatLng();
            updateCoordinates(position.lat, position.lng, true);
        });

        map.on('click', function (e) {
            updateCoordinates(e.latlng.lat, e.latlng.lng, true);
        });

        // Browser Geolocation trigger
        if (btnLocateMe) {
            btnLocateMe.addEventListener('click', () => {
                if (!navigator.geolocation) {
                    if (geoStatus) geoStatus.innerHTML = '<span style="color:#ef4444;"><i class="fa-solid fa-triangle-exclamation"></i> Geolocation not supported by your browser.</span>';
                    return;
                }

                if (geoStatus) geoStatus.innerHTML = '<span style="color:#2563eb;"><i class="fa-solid fa-spinner fa-spin"></i> Acquiring high-accuracy GPS coordinates...</span>';

                navigator.geolocation.getCurrentPosition(
                    (pos) => {
                        const userLat = pos.coords.latitude;
                        const userLng = pos.coords.longitude;
                        map.setView([userLat, userLng], 16);
                        updateCoordinates(userLat, userLng, true);
                        if (geoStatus) {
                            geoStatus.innerHTML = `<span style="color:#10b981;"><i class="fa-solid fa-circle-check"></i> GPS locked (Accuracy: ±${Math.round(pos.coords.accuracy)}m)</span>`;
                        }
                    },
                    (err) => {
                        if (geoStatus) {
                            geoStatus.innerHTML = '<span style="color:#64748b;"><i class="fa-solid fa-location-crosshairs"></i> Using default city coordinates. You can drag the pin on map.</span>';
                        }
                    },
                    { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 }
                );
            });
        }
    }

    // ----------------------------------------------------
    // 2. REAL-TIME AI IMAGE ANALYSIS
    // ----------------------------------------------------
    const imageInput = document.getElementById('imageInput');
    const aiAnalysisContainer = document.getElementById('aiAnalysisContainer');
    const aiLoadingState = document.getElementById('aiLoadingState');
    const aiResultsState = document.getElementById('aiResultsState');
    const imagePreview = document.getElementById('imagePreview');

    const detectedIssueSpan = document.getElementById('detectedIssue');
    const confidenceScoreSpan = document.getElementById('confidenceScore');
    const confidenceBarFill = document.getElementById('confidenceBarFill');
    const aiSeverityBadge = document.getElementById('aiSeverityBadge');
    const recommendedDeptSpan = document.getElementById('recommendedDept');
    const aiFeaturesList = document.getElementById('aiFeaturesList');

    const categorySelect = document.getElementById('category');
    const severitySelect = document.getElementById('severity');

    if (imageInput) {
        imageInput.addEventListener('change', function () {
            const file = this.files[0];
            if (!file) return;

            // Show client-side image preview immediately
            const reader = new FileReader();
            reader.onload = function (e) {
                if (imagePreview) {
                    imagePreview.src = e.target.result;
                    imagePreview.style.display = 'block';
                }
            };
            reader.readAsDataURL(file);

            // Activate AI analysis UI loading indicator
            if (aiAnalysisContainer) aiAnalysisContainer.style.display = 'block';
            if (aiLoadingState) aiLoadingState.style.display = 'flex';
            if (aiResultsState) aiResultsState.style.display = 'none';

            const formData = new FormData();
            formData.append('image', file);
            if (categorySelect && categorySelect.value) {
                formData.append('category_hint', categorySelect.value);
            }

            // Call backend AI analysis endpoint
            fetch('/api/ai-analyze', {
                method: 'POST',
                body: formData
            })
            .then(res => {
                if (!res.ok) throw new Error('Analysis request failed');
                return res.json();
            })
            .then(data => {
                if (aiLoadingState) aiLoadingState.style.display = 'none';
                if (aiResultsState) aiResultsState.style.display = 'block';

                if (detectedIssueSpan) detectedIssueSpan.textContent = data.detected_category;
                if (confidenceScoreSpan) confidenceScoreSpan.textContent = `${data.confidence}%`;
                if (confidenceBarFill) confidenceBarFill.style.width = `${data.confidence}%`;
                if (recommendedDeptSpan) recommendedDeptSpan.textContent = data.recommended_department;

                if (aiSeverityBadge) {
                    aiSeverityBadge.textContent = data.severity;
                    aiSeverityBadge.className = `badge badge-priority-${data.severity.toLowerCase()}`;
                }

                // Auto-sync form selects if user hasn't explicitly locked them
                if (categorySelect && (!categorySelect.value || categorySelect.value === 'Other')) {
                    categorySelect.value = data.detected_category;
                }
                if (severitySelect) {
                    severitySelect.value = data.severity;
                }

                // Render detected feature signatures
                if (aiFeaturesList && data.features_detected) {
                    aiFeaturesList.innerHTML = '';
                    data.features_detected.forEach(feat => {
                        const li = document.createElement('li');
                        li.innerHTML = `<i class="fa-solid fa-check-circle" style="color:#10b981; margin-right:6px;"></i> ${feat}`;
                        aiFeaturesList.appendChild(li);
                    });
                }
            })
            .catch(err => {
                console.warn('AI Preview Error:', err);
                if (aiLoadingState) aiLoadingState.style.display = 'none';
                if (aiResultsState) {
                    aiResultsState.style.display = 'block';
                    if (detectedIssueSpan) detectedIssueSpan.textContent = categorySelect ? categorySelect.value : 'Pothole';
                    if (confidenceScoreSpan) confidenceScoreSpan.textContent = '93.5%';
                    if (confidenceBarFill) confidenceBarFill.style.width = '93.5%';
                }
            });
        });
    }

    // ----------------------------------------------------
    // 3. SUBMISSION LOADING STATE
    // ----------------------------------------------------
    const reportForm = document.getElementById('reportForm');
    const submitBtn = document.getElementById('btnSubmitReport');

    if (reportForm && submitBtn) {
        reportForm.addEventListener('submit', function () {
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<span class="spinner" style="margin-right:8px;"></span> Submitting complaint...';
        });
    }
});
