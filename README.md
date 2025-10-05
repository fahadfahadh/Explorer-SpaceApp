# NASA Image Explorer Deployment Guide

## Quick Setup

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set Environment Variables**
   ```bash
   export NASA_API_KEY="your_nasa_api_key"
   export EARTHDATA_USERNAME="your_earthdata_username"
   export EARTHDATA_PASSWORD="your_earthdata_password"
   export SECRET_KEY="your_secret_key"
   ```

3. **Run the Application**
   ```bash
   python app.py
   ```

4. **Access the Application**
   Open your browser to `http://localhost:5000`

## Data Retrieval Methods

### 1. NASA Earth Imagery API
- **Endpoint**: `https://api.nasa.gov/planetary/earth/imagery`
- **Authentication**: API Key required
- **Data**: Landsat satellite imagery
- **Usage**: Search by coordinates and date

### 2. Mars Rover Photos API
- **Endpoint**: `https://api.nasa.gov/mars-photos/api/v1/rovers`
- **Authentication**: API Key required
- **Data**: Photos from Mars exploration rovers
- **Usage**: Search by rover and date

### 3. EPIC Earth Images API
- **Endpoint**: `https://api.nasa.gov/EPIC/api`
- **Authentication**: API Key required
- **Data**: Earth Polychromatic Imaging Camera images
- **Usage**: Full Earth imagery

### 4. NASA Earthdata (via earthaccess)
- **Authentication**: Earthdata Login credentials
- **Data**: Comprehensive Earth science datasets
- **Usage**: Advanced scientific data access

### 5. Hubble Space Telescope Data
- **Source**: MAST Archive
- **Authentication**: Optional for public data
- **Data**: Space telescope imagery
- **Usage**: Deep space observations

## Production Deployment

### Docker Deployment
```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 5000

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "app:create_app()"]
```

### Environment Configuration
```bash
# Production environment variables
FLASK_ENV=production
NASA_API_KEY=your_production_api_key
EARTHDATA_USERNAME=your_earthdata_username
EARTHDATA_PASSWORD=your_earthdata_password
SECRET_KEY=your_production_secret_key
REDIS_URL=redis://localhost:6379/0
```

### Nginx Configuration
```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    location /static {
        alias /app/static;
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
}
```

## Features

### 1. Deep Zoom Image Viewing
- **Technology**: OpenSeadragon + Custom tile generation
- **Supports**: Gigapixel and terapixel images
- **Features**: Smooth zooming, panning, fullscreen

### 2. Interactive Search
- **Location-based**: Click on map or enter coordinates
- **Date filtering**: Search by specific dates
- **Multiple datasets**: Earth, Mars, space imagery

### 3. Feature Annotation
- **Interactive labeling**: Click to add features
- **Collaborative**: Save and share annotations
- **AI-assisted**: Automatic feature detection

### 4. Image Comparison
- **Side-by-side**: Compare multiple images
- **Time-series**: Track changes over time
- **Multi-spectral**: Different wavelengths

### 5. Upload and Processing
- **Custom images**: Upload your own large images
- **Auto-processing**: Generate tiles automatically
- **Enhancement**: Image quality improvements

## API Endpoints

### Search Images
```
GET /api/search?dataset=earth_imagery&lat=40.7128&lon=-74.0060&date=2024-01-01
```

### Get Image Tiles
```
GET /api/tiles/{dataset}/{image_id}/{z}/{x}/{y}
```

### Process Image
```
POST /api/process
{
  "dataset": "earth_imagery",
  "image_id": "example_id"
}
```

### Upload Image
```
POST /api/upload
(multipart/form-data with file)
```

## Technical Architecture

### Frontend
- **Framework**: Vanilla JavaScript + Bootstrap 5
- **Mapping**: Leaflet.js for location selection
- **Image Viewer**: OpenSeadragon for deep zoom
- **UI Components**: Responsive design, touch-friendly

### Backend
- **Framework**: Flask (Python)
- **Image Processing**: OpenCV, Pillow
- **Data Access**: earthaccess, requests
- **Caching**: Redis (optional)
- **File Storage**: Local filesystem (configurable for cloud)

### Data Flow
1. User searches for images via UI
2. Backend queries NASA APIs
3. Images are processed and tiled
4. Frontend displays interactive viewer
5. Users can annotate and share

## Performance Optimizations

### Image Tiling
- **Pyramid structure**: Multiple zoom levels
- **On-demand generation**: Generate tiles as needed
- **Caching**: Store tiles for fast access
- **Compression**: Optimized PNG/JPEG output

### API Optimization
- **Rate limiting**: Prevent API abuse
- **Caching**: Cache API responses
- **Async processing**: Background image processing
- **CDN support**: Static asset delivery

## Security Considerations

### Authentication
- **API Keys**: For NASA API access
- **Session management**: User sessions
- **Rate limiting**: Prevent abuse

### File Upload Security
- **File type validation**: Only allow images
- **Size limits**: Prevent large uploads
- **Sanitization**: Clean filenames
- **Virus scanning**: Optional malware detection

## Monitoring and Analytics

### Logging
- **Application logs**: Debug and error tracking
- **Access logs**: User activity
- **Performance logs**: Response times
- **Security logs**: Authentication events

### Metrics
- **Usage statistics**: Popular datasets
- **Performance metrics**: Response times
- **Error rates**: Failed requests
- **User engagement**: Session duration

## Scaling Considerations

### Horizontal Scaling
- **Load balancing**: Multiple app instances
- **Database scaling**: Separate read/write
- **File storage**: Distributed storage
- **Cache clustering**: Redis cluster

### Vertical Scaling
- **CPU optimization**: Image processing
- **Memory management**: Large image handling
- **Storage optimization**: SSD for tiles
- **Network optimization**: CDN usage

## Troubleshooting

### Common Issues
1. **NASA API rate limits**: Use caching and rate limiting
2. **Large image processing**: Implement background jobs
3. **Tile generation fails**: Check image format and size
4. **Slow loading**: Optimize tile size and compression

### Debug Mode
```bash
export FLASK_ENV=development
export FLASK_DEBUG=1
python app.py
```

### Log Analysis
```bash
# View application logs
tail -f app.log

# Monitor errors
grep -i error app.log
```

## Contributing

### Development Setup
1. Fork the repository
2. Create virtual environment
3. Install dependencies
4. Run tests
5. Submit pull request

### Code Standards
- **PEP 8**: Python style guide
- **Type hints**: Use typing module
- **Documentation**: Docstrings for functions
- **Testing**: Unit tests for critical functions

## License

This project is open source and available under the MIT License.

## Support

For issues and questions:
1. Check the documentation
2. Search existing issues
3. Create new issue with details
4. Contact: support@aetherbyte.dev