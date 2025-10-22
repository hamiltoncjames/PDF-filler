#!/usr/bin/env python3
"""
Test client for the PDF Form Filler API
This script demonstrates how to use the API endpoints
"""

import requests
import json
import os
import time

class PDFFillerClient:
    def __init__(self, base_url="http://localhost:5000"):
        self.base_url = base_url
    
    def health_check(self):
        """Check if the service is running"""
        try:
            response = requests.get(f"{self.base_url}/health")
            return response.json()
        except requests.exceptions.ConnectionError:
            return {"error": "Service not running"}
    
    def upload_template(self, template_path):
        """Upload a PDF template"""
        if not os.path.exists(template_path):
            raise FileNotFoundError(f"Template file not found: {template_path}")
        
        with open(template_path, "rb") as f:
            files = {"file": f}
            response = requests.post(f"{self.base_url}/upload-template", files=files)
            return response.json()
    
    def fill_pdf(self, form_data):
        """Fill PDF with form data"""
        data = {"form_data": form_data}
        response = requests.post(f"{self.base_url}/fill-pdf", json=data)
        return response.json()
    
    def download_pdf(self, job_id, output_path=None):
        """Download filled PDF"""
        if not output_path:
            output_path = f"downloaded_{job_id[:8]}.pdf"
        
        response = requests.get(f"{self.base_url}/download/{job_id}")
        
        if response.status_code == 200:
            with open(output_path, "wb") as f:
                f.write(response.content)
            return {"success": True, "file": output_path}
        else:
            return response.json()
    
    def get_job_status(self, job_id):
        """Get job status"""
        response = requests.get(f"{self.base_url}/job-status/{job_id}")
        return response.json()
    
    def list_jobs(self):
        """List all jobs"""
        response = requests.get(f"{self.base_url}/list-jobs")
        return response.json()
    
    def cleanup_job(self, job_id):
        """Clean up job"""
        response = requests.delete(f"{self.base_url}/cleanup/{job_id}")
        return response.json()

def main():
    """Test the PDF Filler API"""
    client = PDFFillerClient()
    
    print("=== PDF Form Filler API Test ===")
    
    # 1. Health check
    print("\n1. Health Check:")
    health = client.health_check()
    print(json.dumps(health, indent=2))
    
    if "error" in health:
        print("ERROR: Service not running. Please start the server with: python app.py")
        return
    
    # 2. Upload template (if available)
    print("\n2. Upload Template:")
    template_path = "sample_template.pdf"
    if os.path.exists(template_path):
        try:
            upload_result = client.upload_template(template_path)
            print(json.dumps(upload_result, indent=2))
        except Exception as e:
            print(f"ERROR: Error uploading template: {e}")
    else:
        print(f"WARNING: Template file '{template_path}' not found. Skipping template upload.")
        print("   You can create a sample PDF form and save it as 'sample_template.pdf'")
    
    # 3. Fill PDF with sample data
    print("\n3. Fill PDF:")
    sample_form_data = {
        "name": "John Doe",
        "email": "john.doe@example.com",
        "phone": "555-123-4567",
        "address": "123 Main Street, Anytown, USA",
        "date": "2024-01-15",
        "signature": "John Doe"
    }
    
    try:
        fill_result = client.fill_pdf(sample_form_data)
        print(json.dumps(fill_result, indent=2))
        
        if "job_id" in fill_result:
            job_id = fill_result["job_id"]
            
            # 4. Check job status
            print("\n4. Job Status:")
            status = client.get_job_status(job_id)
            print(json.dumps(status, indent=2))
            
            # 5. Download PDF
            print("\n5. Download PDF:")
            download_result = client.download_pdf(job_id, "test_output.pdf")
            print(json.dumps(download_result, indent=2))
            
            if download_result.get("success"):
                print(f"SUCCESS: PDF downloaded as: {download_result['file']}")
            else:
                print("ERROR: Failed to download PDF")
            
            # 6. List all jobs
            print("\n6. List Jobs:")
            jobs = client.list_jobs()
            print(json.dumps(jobs, indent=2))
            
            # 7. Cleanup (optional)
            print("\n7. Cleanup Job:")
            cleanup_result = client.cleanup_job(job_id)
            print(json.dumps(cleanup_result, indent=2))
            
        else:
            print("ERROR: Failed to fill PDF")
    
    except Exception as e:
        print(f"ERROR: Error during PDF filling: {e}")
    
    print("\n=== Test Complete ===")

if __name__ == "__main__":
    main()
