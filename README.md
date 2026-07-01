# VCF Variant Viewer

A simple Flask web application for uploading a VCF file and viewing its variants in a table.

## Features
- Upload `.vcf` or `.vcf.gz` files
- Parse variant records from VCF files
- Display chromosome, position, reference, and alternate alleles
- Supports gzip-compressed VCF files

## Requirements
- Python 3.11+
- Flask

## Local Setup
1. Create and activate a virtual environment
   ```bash
   python -m venv venv
   source venv/bin/activate
   ```
2. Install dependencies
   ```bash
   pip install -r requirements.txt
   ```
3. Run the app
   ```bash
   python app.py
   ```
4. Open your browser at:
   ```bash
   http://127.0.0.1:5000
   ```

## Docker Setup
### Build the image
```bash
docker build -t fsd-app:latest .
```

### Run the container
```bash
docker run --rm -p 5000:5000 fsd-app:latest
```

### Push to Docker Hub
```bash
docker tag fsd-app:latest <your-dockerhub-username>/fsd-app:latest
docker push <your-dockerhub-username>/fsd-app:latest
```

## Project Structure
- `app.py` - Flask application
- `templates/` - HTML templates
- `static/` - CSS files
