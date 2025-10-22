# PDF Form Filler API

A Flask-based web service that can fill PDF forms with provided data and return the completed PDFs via HTTP endpoints.

## Features

- Upload PDF templates for form filling
- Fill PDF forms with JSON data
- Download completed PDFs
- Job tracking and status monitoring
- Cleanup completed jobs
- RESTful API with proper error handling

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. Run the application:
```bash
python app.py
```

The server will start on `http://localhost:5000`

## API Endpoints

### Health Check
- **GET** `/health` - Check if the service is running

### Template Management
- **POST** `/upload-template` - Upload a PDF template for form filling
  - Content-Type: `multipart/form-data`
  - Body: PDF file in `file` field

### PDF Filling
- **POST** `/fill-pdf` - Fill a PDF with form data
  - Content-Type: `application/json`
  - Body: `{"form_data": {"field_name": "value", ...}}`

### Download & Status
- **GET** `/download/<job_id>` - Download the filled PDF
- **GET** `/job-status/<job_id>` - Get job status
- **GET** `/list-jobs` - List all jobs
- **DELETE** `/cleanup/<job_id>` - Clean up a completed job

## Usage Examples

### 1. Upload a PDF Template

```bash
curl -X POST -F "file=@template.pdf" http://localhost:5000/upload-template
```

### 2. Fill PDF with Form Data

```bash
curl -X POST -H "Content-Type: application/json" \
  -d '{
    "form_data": {
      "name": "John Doe",
      "email": "john@example.com",
      "phone": "123-456-7890",
      "address": "123 Main St"
    }
  }' \
  http://localhost:5000/fill-pdf
```

Response:
```json
{
  "job_id": "abc123-def456-ghi789",
  "status": "completed",
  "message": "PDF filled successfully",
  "download_url": "/download/abc123-def456-ghi789"
}
```

### 3. Download the Filled PDF

```bash
curl -X GET http://localhost:5000/download/abc123-def456-ghi789 \
  --output filled_document.pdf
```

### 4. Check Job Status

```bash
curl -X GET http://localhost:5000/job-status/abc123-def456-ghi789
```

### 5. List All Jobs

```bash
curl -X GET http://localhost:5000/list-jobs
```

### 6. Clean Up a Job

```bash
curl -X DELETE http://localhost:5000/cleanup/abc123-def456-ghi789
```

## Python Client Example

```python
import requests
import json

# Base URL
base_url = "http://localhost:5000"

# 1. Upload template
with open("template.pdf", "rb") as f:
    response = requests.post(f"{base_url}/upload-template", files={"file": f})
    print("Template upload:", response.json())

# 2. Fill PDF
form_data = {
    "form_data": {
        "name": "John Doe",
        "email": "john@example.com",
        "phone": "123-456-7890",
        "address": "123 Main St"
    }
}

response = requests.post(f"{base_url}/fill-pdf", json=form_data)
result = response.json()
job_id = result["job_id"]
print("PDF fill result:", result)

# 3. Download filled PDF
download_response = requests.get(f"{base_url}/download/{job_id}")
with open("filled_document.pdf", "wb") as f:
    f.write(download_response.content)
print("PDF downloaded successfully")

# 4. Clean up
cleanup_response = requests.delete(f"{base_url}/cleanup/{job_id}")
print("Cleanup result:", cleanup_response.json())
```

## Error Handling

The API returns appropriate HTTP status codes and error messages:

- `400` - Bad Request (invalid data)
- `404` - Not Found (job/template not found)
- `500` - Internal Server Error

Example error response:
```json
{
  "error": "form_data field is required"
}
```

## File Structure

```
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── README.md             # This file
├── uploads/              # Uploaded files (auto-created)
├── outputs/              # Generated PDFs (auto-created)
└── templates/            # PDF templates (auto-created)
```

## Notes

- The service automatically creates necessary directories
- PDFs are stored temporarily and should be cleaned up after download
- Job IDs are UUIDs for uniqueness
- The service supports multiple concurrent jobs
- All endpoints return JSON responses except file downloads

## Security Considerations

- Add authentication/authorization as needed
- Implement rate limiting for production use
- Add input validation for file uploads
- Consider file size limits
- Add CORS headers if needed for web clients
