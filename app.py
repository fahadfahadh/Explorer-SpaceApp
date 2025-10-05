from flask import Flask, render_template, request, jsonify, send_file, abort
from flask_cors import CORS
import os
import json
import threading
from datetime import datetime
import logging
from config import config
from data_sources.nasa_api import NASADataManager
from data_sources.image_processor import ImageProcessor
from data_sources.tile_generator import TileGenerator
from utils.helpers import validate_coordinates, format_response, cache_manager
from utils.auth import AuthManager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_app(config_name='default'):
    """Application factory pattern"""
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # Enable CORS for all routes
    CORS(app)
    
    # Initialize components
    nasa_data = NASADataManager(app.config)
    image_processor = ImageProcessor(app.config)
    tile_generator = TileGenerator(app.config)
    auth_manager = AuthManager(app.config)
    
    # Create necessary directories
    for directory in [app.config['DATA_DIR'], app.config['TILES_DIR'], 
                     app.config['CACHE_DIR'], app.config['UPLOAD_FOLDER']]:
        os.makedirs(directory, exist_ok=True)
    
    @app.route('/')
    def index():
        """Main application page"""
        return render_template('index.html', datasets=app.config['SUPPORTED_DATASETS'])
    
    @app.route('/search')
    def search_page():
        """Search interface page"""
        return render_template('search.html')
    
    @app.route('/viewer/<dataset>/<image_id>')
    def viewer(dataset, image_id):
        """Image viewer page"""
        return render_template('viewer.html', dataset=dataset, image_id=image_id)
    
    # API Routes
    @app.route('/api/datasets')
    def get_datasets():
        """Get available datasets"""
        return jsonify(format_response(app.config['SUPPORTED_DATASETS']))
    
    @app.route('/api/search')
    def search_images():
        """Search for images based on criteria"""
        try:
            # Get search parameters
            dataset = request.args.get('dataset', 'earth_imagery')
            lat = request.args.get('lat', type=float)
            lon = request.args.get('lon', type=float)
            date = request.args.get('date')
            dim = request.args.get('dim', 0.1, type=float)
            
            # Validate coordinates
            if not validate_coordinates(lat, lon):
                return jsonify(format_response(None, False, "Invalid coordinates")), 400
            
            # Search for images
            results = nasa_data.search_images(dataset, lat, lon, date, dim)
            
            return jsonify(format_response(results))
            
        except Exception as e:
            logger.error(f"Search error: {str(e)}")
            return jsonify(format_response(None, False, str(e))), 500
    
    @app.route('/api/image/<dataset>/<image_id>')
    def get_image_info(dataset, image_id):
        """Get detailed information about a specific image"""
        try:
            image_info = nasa_data.get_image_details(dataset, image_id)
            return jsonify(format_response(image_info))
        except Exception as e:
            logger.error(f"Image info error: {str(e)}")
            return jsonify(format_response(None, False, str(e))), 500
    
    @app.route('/api/tiles/<dataset>/<image_id>/<int:z>/<int:x>/<int:y>')
    def get_tile(dataset, image_id, z, x, y):
        """Get image tile for deep zoom functionality"""
        try:
            tile_path = tile_generator.get_tile(dataset, image_id, z, x, y)
            if tile_path and os.path.exists(tile_path):
                return send_file(tile_path, mimetype='image/png')
            else:
                abort(404)
        except Exception as e:
            logger.error(f"Tile error: {str(e)}")
            abort(404)
    
    @app.route('/api/process', methods=['POST'])
    def process_image():
        """Process and prepare image for deep zoom"""
        try:
            data = request.get_json()
            dataset = data.get('dataset')
            image_id = data.get('image_id')
            
            # Start processing in background
            def process_async():
                tile_generator.process_image(dataset, image_id)
            
            thread = threading.Thread(target=process_async)
            thread.start()
            
            return jsonify(format_response({"status": "processing_started"}))
            
        except Exception as e:
            logger.error(f"Processing error: {str(e)}")
            return jsonify(format_response(None, False, str(e))), 500
    
    @app.route('/api/download/<dataset>/<image_id>')
    def download_image(dataset, image_id):
        """Download original image"""
        try:
            file_path = nasa_data.download_image(dataset, image_id)
            if file_path and os.path.exists(file_path):
                return send_file(file_path, as_attachment=True)
            else:
                abort(404)
        except Exception as e:
            logger.error(f"Download error: {str(e)}")
            abort(404)
    
    @app.route('/api/upload', methods=['POST'])
    def upload_image():
        """Upload and process custom image"""
        try:
            if 'file' not in request.files:
                return jsonify(format_response(None, False, "No file provided")), 400
            
            file = request.files['file']
            if file.filename == '':
                return jsonify(format_response(None, False, "No file selected")), 400
            
            # Save and process uploaded file
            filename = image_processor.save_uploaded_file(file)
            image_id = image_processor.process_uploaded_image(filename)
            
            return jsonify(format_response({"image_id": image_id, "filename": filename}))
            
        except Exception as e:
            logger.error(f"Upload error: {str(e)}")
            return jsonify(format_response(None, False, str(e))), 500
    
    @app.route('/api/features/<dataset>/<image_id>')
    def get_features(dataset, image_id):
        """Get labeled features for an image"""
        try:
            features = nasa_data.get_image_features(dataset, image_id)
            return jsonify(format_response(features))
        except Exception as e:
            logger.error(f"Features error: {str(e)}")
            return jsonify(format_response(None, False, str(e))), 500
    
    @app.route('/api/compare')
    def compare_images():
        """Compare multiple images"""
        try:
            image_ids = request.args.getlist('image_ids')
            comparison_data = nasa_data.compare_images(image_ids)
            return jsonify(format_response(comparison_data))
        except Exception as e:
            logger.error(f"Comparison error: {str(e)}")
            return jsonify(format_response(None, False, str(e))), 500
    
    # Health check endpoint
    @app.route('/health')
    def health_check():
        """Health check endpoint"""
        return jsonify({
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "version": "1.0.0"
        })
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return jsonify(format_response(None, False, "Resource not found")), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        return jsonify(format_response(None, False, "Internal server error")), 500
    
    

    @app.route('/solarsystem')
    def solarsystem():
        return render_template('solarsystem.html')
    
    return app

if __name__ == '__main__':
    app = create_app('development')
    app.run(host='0.0.0.0', port=5000, debug=True)