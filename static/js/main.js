// NASA Image Explorer - Main JavaScript

class NASAImageExplorer {
    constructor() {
        this.currentDataset = 'earth_imagery';
        this.searchResults = [];
        this.map = null;
        this.currentMarker = null;
        
        this.init();
    }
    
    init() {
        this.initializeMap();
        this.bindEvents();
        this.loadDefaultLocation();
    }
    
    initializeMap() {
        // Initialize Leaflet map
        this.map = L.map('location-map').setView([40.7128, -74.0060], 4);
        
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            attribution: '© OpenStreetMap contributors'
        }).addTo(this.map);
        
        // Add click handler for map
        this.map.on('click', (e) => {
            this.updateLocation(e.latlng.lat, e.latlng.lng);
        });
    }
    
    bindEvents() {
        // Search button
        document.getElementById('search-btn').addEventListener('click', () => {
            this.performSearch();
        });
        
        // Dataset selection
        document.getElementById('dataset-select').addEventListener('change', (e) => {
            this.currentDataset = e.target.value;
        });
        
        // Enter key in search fields
        ['latitude', 'longitude', 'date-picker', 'dimension'].forEach(id => {
            document.getElementById(id).addEventListener('keypress', (e) => {
                if (e.key === 'Enter') {
                    this.performSearch();
                }
            });
        });
        
        // Smooth scrolling for navigation
        document.querySelectorAll('a[href^="#"]').forEach(anchor => {
            anchor.addEventListener('click', function (e) {
                e.preventDefault();
                const target = document.querySelector(this.getAttribute('href'));
                if (target) {
                    target.scrollIntoView({
                        behavior: 'smooth',
                        block: 'start'
                    });
                }
            });
        });
    }
    
    loadDefaultLocation() {
        // Set default date to a week ago
        const defaultDate = new Date();
        defaultDate.setDate(defaultDate.getDate() - 7);
        document.getElementById('date-picker').value = defaultDate.toISOString().split('T')[0];
    }
    
    updateLocation(lat, lng) {
        // Update form fields
        document.getElementById('latitude').value = lat.toFixed(4);
        document.getElementById('longitude').value = lng.toFixed(4);
        
        // Update marker
        if (this.currentMarker) {
            this.map.removeLayer(this.currentMarker);
        }
        
        this.currentMarker = L.marker([lat, lng])
            .addTo(this.map)
            .bindPopup(`Location: ${lat.toFixed(4)}, ${lng.toFixed(4)}`)
            .openPopup();
    }
    
    async performSearch() {
        const searchBtn = document.getElementById('search-btn');
        const originalText = searchBtn.innerHTML;
        
        // Show loading state
        searchBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';
        searchBtn.disabled = true;
        
        try {
            const params = this.getSearchParameters();
            const response = await fetch(`/api/search?${new URLSearchParams(params)}`);
            const data = await response.json();
            
            if (data.success) {
                this.searchResults = data.data;
                this.displaySearchResults(data.data);
            } else {
                this.showError(data.message || 'Search failed');
            }
        } catch (error) {
            console.error('Search error:', error);
            this.showError('Network error occurred during search');
        } finally {
            // Restore button state
            searchBtn.innerHTML = originalText;
            searchBtn.disabled = false;
        }
    }
    
    getSearchParameters() {
        return {
            dataset: this.currentDataset,
            lat: document.getElementById('latitude').value,
            lon: document.getElementById('longitude').value,
            date: document.getElementById('date-picker').value,
            dim: document.getElementById('dimension').value
        };
    }
    
    displaySearchResults(results) {
        const container = document.getElementById('search-results');
        console.log(results);
        if (!results || results.length === 0) {
            container.innerHTML = `
                <div class="text-center" style="color:white">
                    <i class="fas fa-search fa-3x mb-3"></i>
                    <p>No images found for the specified criteria</p>
                    <small>Try adjusting your search parameters</small>
                </div>
            `;
            return;
        }
        
        container.innerHTML = results.map(result => this.createResultCard(result)).join('');
    }
    
    createResultCard(result) {
        return `
            <div class="card search-result-item" onclick="explorer.openImageViewer('${result.dataset}', '${result.id}')">
                <div class="row g-0">
                    <div class="col-md-4">
                        <img src="${result.thumbnail || result.url || '/static/images/placeholder.jpg'}" 
                             class="img-fluid" alt="${result.title}">
                    </div>
                    <div class="col-md-8">
                        <div class="card-body">
                            <h6 class="card-title">${result.title}</h6>
                            <p class="card-text small text-muted">${result.description || 'No description available'}</p>
                            <div class="d-flex justify-content-between align-items-center">
                                <small class="text-muted">
                                    <i class="fas fa-calendar"></i> ${result.date || 'Unknown date'}
                                </small>
                                <div class="btn-group btn-group-sm">
                                    <button class="btn btn-outline-primary" onclick="event.stopPropagation(); explorer.previewImage('${result.id}')">
                                        <i class="fas fa-eye"></i>
                                    </button>
                                    <button class="btn btn-outline-success" onclick="event.stopPropagation(); explorer.processImage('${result.dataset}', '${result.id}')">
                                        <i class="fas fa-cog"></i>
                                    </button>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }
    
    openImageViewer(dataset, imageId) {
        // Open image in viewer page
        window.open(`/viewer/${dataset}/${imageId}`, '_blank');
    }
    
    previewImage(imageId) {
        // Show image preview in modal
        console.log('Preview image:', imageId);
        // Implementation would show a modal with image preview
    }
    
    async processImage(dataset, imageId) {
        try {
            const response = await fetch('/api/process', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    dataset: dataset,
                    image_id: imageId
                })
            });
            
            const data = await response.json();
            
            if (data.success) {
                this.showSuccess('Image processing started! This may take a few minutes.');
            } else {
                this.showError(data.message || 'Processing failed');
            }
        } catch (error) {
            console.error('Processing error:', error);
            this.showError('Network error occurred during processing');
        }
    }
    
    showError(message) {
        this.showToast(message, 'error');
    }
    
    showSuccess(message) {
        this.showToast(message, 'success');
    }
    
    showToast(message, type = 'info') {
        // Create toast notification
        const toastContainer = this.getOrCreateToastContainer();
        
        const toast = document.createElement('div');
        toast.className = `toast align-items-center text-white bg-${type === 'error' ? 'danger' : type === 'success' ? 'success' : 'primary'} border-0`;
        toast.setAttribute('role', 'alert');
        
        toast.innerHTML = `
            <div class="d-flex">
                <div class="toast-body">
                    <i class="fas fa-${type === 'error' ? 'exclamation-triangle' : type === 'success' ? 'check-circle' : 'info-circle'} me-2"></i>
                    ${message}
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        `;
        
        toastContainer.appendChild(toast);
        
        const bsToast = new bootstrap.Toast(toast);
        bsToast.show();
        
        // Remove from DOM after hiding
        toast.addEventListener('hidden.bs.toast', () => {
            toast.remove();
        });
    }
    
    getOrCreateToastContainer() {
        let container = document.getElementById('toast-container');
        if (!container) {
            container = document.createElement('div');
            container.id = 'toast-container';
            container.className = 'toast-container position-fixed top-0 end-0 p-3';
            container.style.zIndex = '9999';
            document.body.appendChild(container);
        }
        return container;
    }
}

// File upload handling
function dropHandler(ev) {
    ev.preventDefault();
    const uploadArea = ev.currentTarget;
    uploadArea.classList.remove('dragover');
    
    if (ev.dataTransfer.items) {
        for (let i = 0; i < ev.dataTransfer.items.length; i++) {
            if (ev.dataTransfer.items[i].kind === 'file') {
                const file = ev.dataTransfer.items[i].getAsFile();
                uploadFile(file);
            }
        }
    }
}

function dragOverHandler(ev) {
    ev.preventDefault();
}

function dragEnterHandler(ev) {
    ev.preventDefault();
    ev.currentTarget.classList.add('dragover');
}

function dragLeaveHandler(ev) {
    ev.preventDefault();
    ev.currentTarget.classList.remove('dragover');
}

function handleFileSelect(ev) {
    const files = ev.target.files;
    for (let i = 0; i < files.length; i++) {
        uploadFile(files[i]);
    }
}

async function uploadFile(file) {
    const formData = new FormData();
    formData.append('file', file);
    
    const progressContainer = document.getElementById('upload-progress');
    const progressBar = progressContainer.querySelector('.progress-bar');
    
    progressContainer.style.display = 'block';
    progressBar.style.width = '0%';
    
    try {
        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        if (data.success) {
            progressBar.style.width = '100%';
            explorer.showSuccess(`File uploaded successfully: ${data.data.filename}`);
            
            // Redirect to viewer after upload
            setTimeout(() => {
                window.open(`/viewer/upload/${data.data.image_id}`, '_blank');
            }, 1000);
        } else {
            explorer.showError(data.message || 'Upload failed');
        }
    } catch (error) {
        console.error('Upload error:', error);
        explorer.showError('Network error occurred during upload');
    } finally {
        setTimeout(() => {
            progressContainer.style.display = 'none';
        }, 2000);
    }
}

// Dataset selection
function selectDataset(datasetKey) {
    document.getElementById('dataset-select').value = datasetKey;
    explorer.currentDataset = datasetKey;
    
    // Scroll to explore section
    document.getElementById('explore').scrollIntoView({
        behavior: 'smooth'
    });
}

// Initialize the application
let explorer;
document.addEventListener('DOMContentLoaded', function() {
    explorer = new NASAImageExplorer();
    
    // Add loading states to buttons
    document.addEventListener('click', function(e) {
        if (e.target.matches('.btn[data-loading]')) {
            const btn = e.target;
            const originalText = btn.innerHTML;
            btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';
            btn.disabled = true;
            
            setTimeout(() => {
                btn.innerHTML = originalText;
                btn.disabled = false;
            }, 2000);
        }
    });
});