/**
 * CivicFix AI - Interactive Civic Issue Map Engine
 * Handles Leaflet map rendering, color-coded pin markers, filters, and hotspot overlays.
 */

document.addEventListener('DOMContentLoaded', () => {
    const isCitizenMap = document.getElementById('civicMap');
    const isAdminMap = document.getElementById('adminMap');
    const targetMapElement = isCitizenMap || isAdminMap;

    if (!targetMapElement || typeof L === 'undefined') return;

    const mapId = targetMapElement.id;
    const map = L.map(mapId).setView([40.7145, -74.0045], 14);

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
        attribution: '© OpenStreetMap contributors | CivicFix AI'
    }).addTo(map);

    let markersLayer = L.layerGroup().addTo(map);
    let hotspotLayer = L.layerGroup().addTo(map);

    // Marker Color Map
    function getMarkerColor(severity, status) {
        if (status === 'RESOLVED') return '#10b981'; // Green
        const sev = (severity || '').toUpperCase();
        if (sev === 'CRITICAL') return '#ef4444';     // Red
        if (sev === 'HIGH') return '#f97316';         // Orange
        if (sev === 'MEDIUM') return '#eab308';       // Yellow
        return '#64748b';                             // Slate/Low
    }

    function createCustomPin(color, category) {
        let iconClass = 'fa-triangle-exclamation';
        if (category === 'Pothole' || category === 'Damaged Road') iconClass = 'fa-road';
        else if (category === 'Broken Streetlight') iconClass = 'fa-lightbulb';
        else if (category === 'Garbage/Waste') iconClass = 'fa-trash-can';
        else if (category === 'Water Leakage') iconClass = 'fa-faucet-drip';
        else if (category === 'Drainage Problem') iconClass = 'fa-water';
        else if (category === 'Broken Infrastructure') iconClass = 'fa-bridge';

        return L.divIcon({
            className: 'civic-marker-pin',
            html: `
                <div style="background-color:${color}; width:32px; height:32px; border-radius:50% 50% 50% 0; transform:rotate(-45deg); display:flex; align-items:center; justify-content:center; border:2px solid white; box-shadow:0 3px 8px rgba(0,0,0,0.35);">
                    <i class="fa-solid ${iconClass}" style="transform:rotate(45deg); color:white; font-size:14px;"></i>
                </div>
            `,
            iconSize: [32, 32],
            iconAnchor: [16, 32],
            popupAnchor: [0, -32]
        });
    }

    function loadComplaints() {
        const statusFilter = document.getElementById('filterStatus') ? document.getElementById('filterStatus').value : '';
        const categoryFilter = document.getElementById('filterCategory') ? document.getElementById('filterCategory').value : '';
        const severityFilter = document.getElementById('filterSeverity') ? document.getElementById('filterSeverity').value : '';

        const params = new URLSearchParams();
        if (statusFilter && statusFilter !== 'ALL') params.append('status', statusFilter);
        if (categoryFilter && categoryFilter !== 'ALL') params.append('category', categoryFilter);
        if (severityFilter && severityFilter !== 'ALL') params.append('severity', severityFilter);

        markersLayer.clearLayers();

        fetch(`/api/complaints?${params.toString()}`)
            .then(res => res.json())
            .then(data => {
                const countBadge = document.getElementById('visibleIssuesCount');
                if (countBadge) countBadge.textContent = `${data.count} issues`;

                if (!data.complaints || data.complaints.length === 0) return;

                const bounds = [];

                data.complaints.forEach(item => {
                    if (item.latitude && item.longitude) {
                        const color = getMarkerColor(item.severity, item.status);
                        const pinIcon = createCustomPin(color, item.category);

                        const marker = L.marker([item.latitude, item.longitude], { icon: pinIcon });

                        // Status badge style
                        let statusClass = 'badge-reported';
                        if (item.status === 'ASSIGNED') statusClass = 'badge-assigned';
                        if (item.status === 'IN PROGRESS') statusClass = 'badge-in-progress';
                        if (item.status === 'RESOLVED') statusClass = 'badge-resolved';
                        if (item.status === 'REJECTED') statusClass = 'badge-rejected';

                        const detailUrl = isAdminMap ? `/admin/complaint/${item.complaint_id}` : `/complaint/${item.complaint_id}`;

                        const popupHtml = `
                            <div style="min-width:220px; font-family:var(--font-sans); padding:4px;">
                                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
                                    <strong style="color:#0f172a; font-size:14px;">${item.complaint_id}</strong>
                                    <span class="badge ${statusClass}">${item.status}</span>
                                </div>
                                ${item.image ? `<img src="/static/uploads/${item.image}" style="width:100%; height:110px; object-fit:cover; border-radius:6px; margin-bottom:8px; border:1px solid #e2e8f0;">` : ''}
                                <div style="font-weight:700; color:#1e293b; font-size:13px; margin-bottom:4px;">${item.category}</div>
                                <div style="font-size:12px; color:#64748b; margin-bottom:6px;"><i class="fa-solid fa-location-dot"></i> ${item.address || 'Reported Location'}</div>
                                <div style="font-size:11px; color:#475569; margin-bottom:8px;">
                                    <div><strong>Dept:</strong> ${item.department}</div>
                                    <div><strong>Severity:</strong> <span style="color:${color}; font-weight:700;">${item.severity}</span> | <strong>Priority:</strong> ${item.priority}</div>
                                </div>
                                <a href="${detailUrl}" class="btn btn-primary btn-sm btn-block" style="color:white; display:block; text-align:center; padding:5px 10px; font-size:12px;">
                                    <i class="fa-solid fa-arrow-up-right-from-square"></i> View Full Details
                                </a>
                            </div>
                        `;

                        marker.bindPopup(popupHtml);
                        markersLayer.addLayer(marker);
                        bounds.push([item.latitude, item.longitude]);
                    }
                });

                if (bounds.length > 0 && !window.mapAlreadyFit) {
                    map.fitBounds(bounds, { padding: [50, 50], maxZoom: 15 });
                    window.mapAlreadyFit = true;
                }
            })
            .catch(err => console.error('Map loading error:', err));
    }

    // Hotspot visualization for Admin Map
    function loadAdminHotspots() {
        if (!isAdminMap) return;

        fetch('/api/hotspots')
            .then(res => res.json())
            .then(data => {
                hotspotLayer.clearLayers();
                const container = document.getElementById('hotspotsListContainer');
                if (container) container.innerHTML = '';

                if (!data.hotspots) return;

                data.hotspots.forEach(spot => {
                    if (spot.lat && spot.lng) {
                        const radius = Math.max(spot.count * 120, 200);
                        const circle = L.circle([spot.lat, spot.lng], {
                            color: '#ef4444',
                            fillColor: '#ef4444',
                            fillOpacity: 0.18,
                            weight: 2,
                            radius: radius
                        }).bindPopup(`<strong>${spot.ward}</strong><br>${spot.count} active complaints<br>(${spot.critical_count} Critical)`);

                        hotspotLayer.addLayer(circle);
                    }

                    if (container) {
                        const card = document.createElement('div');
                        card.style.cssText = 'background:#ffffff; border:1px solid #e2e8f0; border-radius:8px; padding:10px 14px; margin-bottom:10px; display:flex; justify-content:space-between; align-items:center;';
                        card.innerHTML = `
                            <div>
                                <strong style="color:#0f172a; font-size:14px;">${spot.ward}</strong>
                                <div style="font-size:12px; color:#64748b;">${spot.critical_count} critical safety hazards</div>
                            </div>
                            <span class="badge ${spot.density_level === 'High' ? 'badge-priority-critical' : 'badge-priority-high'}">
                                ${spot.count} Reports
                            </span>
                        `;
                        container.appendChild(card);
                    }
                });
            })
            .catch(err => console.error('Hotspot loading error:', err));
    }

    // Attach Filter Listeners
    ['filterStatus', 'filterCategory', 'filterSeverity'].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.addEventListener('change', loadComplaints);
    });

    const btnResetFilters = document.getElementById('btnResetFilters');
    if (btnResetFilters) {
        btnResetFilters.addEventListener('click', () => {
            ['filterStatus', 'filterCategory', 'filterSeverity'].forEach(id => {
                const el = document.getElementById(id);
                if (el) el.value = 'ALL';
            });
            loadComplaints();
        });
    }

    // Initial Load
    loadComplaints();
    loadAdminHotspots();
});
