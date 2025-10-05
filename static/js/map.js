// map.js - Leaflet Map Initialization & Interaction

(function() {
    // Check if the map is already initialized
    if (window.explorerMap) {
        return; // Already initialized
    }

    document.addEventListener('DOMContentLoaded', () => {
        // Initialize the map
        window.explorerMap = L.map('location-map').setView([40.7128, -74.0060], 4);

        // Add OpenStreetMap tile layer
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            attribution: '&copy; OpenStreetMap contributors'
        }).addTo(window.explorerMap);

        let currentMarker = null;

        // Map click event: set marker and update form inputs
        window.explorerMap.on('click', (e) => {
            const lat = e.latlng.lat.toFixed(4);
            const lon = e.latlng.lng.toFixed(4);

            // Update inputs
            document.getElementById('latitude').value = lat;
            document.getElementById('longitude').value = lon;

            // Remove previous marker if exists
            if (currentMarker) {
                window.explorerMap.removeLayer(currentMarker);
            }

            // Add new marker
            currentMarker = L.marker([lat, lon])
                .addTo(window.explorerMap)
                .bindPopup(`Selected Location: ${lat}, ${lon}`)
                .openPopup();
        });

        // Load existing coords if present
        const latVal = parseFloat(document.getElementById('latitude').value);
        const lonVal = parseFloat(document.getElementById('longitude').value);
        if (!isNaN(latVal) && !isNaN(lonVal)) {
            currentMarker = L.marker([latVal, lonVal])
                .addTo(window.explorerMap)
                .bindPopup(`Selected Location: ${latVal}, ${lonVal}`)
                .openPopup();

            window.explorerMap.setView([latVal, lonVal], 6);
        }
    });
})();
