from flask import Flask, request, jsonify, send_file, abort
import os
import tempfile
import uuid
from datetime import datetime
import PyPDF2
from fillpdf import fillpdfs
import json
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Configuration
UPLOAD_FOLDER = 'uploads'
OUTPUT_FOLDER = 'outputs'
TEMPLATE_FOLDER = 'templates'

# Create necessary directories
for folder in [UPLOAD_FOLDER, OUTPUT_FOLDER, TEMPLATE_FOLDER]:
    os.makedirs(folder, exist_ok=True)

# Store for tracking PDF processing jobs
pdf_jobs = {}

class PDFFiller:
    def __init__(self):
        self.template_path = None
        self.output_path = None
    
    def set_template(self, template_path):
        """Set the PDF template to use for filling"""
        if not os.path.exists(template_path):
            raise FileNotFoundError(f"Template PDF not found: {template_path}")
        self.template_path = template_path
        logger.info(f"Template set to: {template_path}")
    
    def fill_pdf(self, form_data, output_filename=None):
        """Fill the PDF with provided form data"""
        if not self.template_path:
            raise ValueError("No template PDF set")
        
        if not output_filename:
            output_filename = f"filled_{uuid.uuid4().hex[:8]}.pdf"
        
        output_path = os.path.join(OUTPUT_FOLDER, output_filename)
        
        try:
            # Use fillpdf to fill the form
            fillpdfs.write_fillable_pdf(self.template_path, output_path, form_data)
            logger.info(f"PDF filled successfully: {output_path}")
            return output_path
        except Exception as e:
            logger.error(f"Error filling PDF: {str(e)}")
            raise Exception(f"Failed to fill PDF: {str(e)}")

# Initialize PDF filler
pdf_filler = PDFFiller()

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'service': 'PDF Form Filler'
    })

@app.route('/upload-template', methods=['POST'])
def upload_template():
    """Upload a PDF template for form filling"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not file.filename.lower().endswith('.pdf'):
            return jsonify({'error': 'File must be a PDF'}), 400
        
        # Save template
        template_filename = f"template_{uuid.uuid4().hex[:8]}.pdf"
        template_path = os.path.join(TEMPLATE_FOLDER, template_filename)
        file.save(template_path)
        
        # Set as current template
        pdf_filler.set_template(template_path)
        
        return jsonify({
            'message': 'Template uploaded successfully',
            'template_id': template_filename,
            'template_path': template_path
        })
    
    except Exception as e:
        logger.error(f"Error uploading template: {str(e)}")
        return jsonify({'error': f'Failed to upload template: {str(e)}'}), 500

@app.route('/fill-pdf', methods=['POST'])
def fill_pdf():
    """Fill PDF with form data and return job ID"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No JSON data provided'}), 400
        
        # Validate required fields
        if 'form_data' not in data:
            return jsonify({'error': 'form_data field is required'}), 400
        
        form_data = data['form_data']
        if not isinstance(form_data, dict):
            return jsonify({'error': 'form_data must be a dictionary'}), 400
        
        # Generate job ID
        job_id = str(uuid.uuid4())
        
        # Fill the PDF
        output_filename = f"filled_{job_id[:8]}.pdf"
        output_path = pdf_filler.fill_pdf(form_data, output_filename)
        
        # Store job information
        pdf_jobs[job_id] = {
            'status': 'completed',
            'output_path': output_path,
            'output_filename': output_filename,
            'created_at': datetime.now().isoformat(),
            'form_data': form_data
        }
        
        return jsonify({
            'job_id': job_id,
            'status': 'completed',
            'message': 'PDF filled successfully',
            'download_url': f'/download/{job_id}'
        })
    
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        logger.error(f"Error filling PDF: {str(e)}")
        return jsonify({'error': f'Failed to fill PDF: {str(e)}'}), 500

@app.route('/download/<job_id>', methods=['GET'])
def download_pdf(job_id):
    """Download the filled PDF by job ID"""
    try:
        if job_id not in pdf_jobs:
            return jsonify({'error': 'Job not found'}), 404
        
        job = pdf_jobs[job_id]
        if job['status'] != 'completed':
            return jsonify({'error': 'Job not completed yet'}), 400
        
        output_path = job['output_path']
        if not os.path.exists(output_path):
            return jsonify({'error': 'Output file not found'}), 404
        
        return send_file(
            output_path,
            as_attachment=True,
            download_name=job['output_filename'],
            mimetype='application/pdf'
        )
    
    except Exception as e:
        logger.error(f"Error downloading PDF: {str(e)}")
        return jsonify({'error': f'Failed to download PDF: {str(e)}'}), 500

@app.route('/job-status/<job_id>', methods=['GET'])
def get_job_status(job_id):
    """Get the status of a PDF filling job"""
    try:
        if job_id not in pdf_jobs:
            return jsonify({'error': 'Job not found'}), 404
        
        job = pdf_jobs[job_id]
        return jsonify({
            'job_id': job_id,
            'status': job['status'],
            'created_at': job['created_at'],
            'download_url': f'/download/{job_id}' if job['status'] == 'completed' else None
        })
    
    except Exception as e:
        logger.error(f"Error getting job status: {str(e)}")
        return jsonify({'error': f'Failed to get job status: {str(e)}'}), 500

@app.route('/list-jobs', methods=['GET'])
def list_jobs():
    """List all PDF filling jobs"""
    try:
        jobs = []
        for job_id, job in pdf_jobs.items():
            jobs.append({
                'job_id': job_id,
                'status': job['status'],
                'created_at': job['created_at'],
                'download_url': f'/download/{job_id}' if job['status'] == 'completed' else None
            })
        
        return jsonify({
            'jobs': jobs,
            'total': len(jobs)
        })
    
    except Exception as e:
        logger.error(f"Error listing jobs: {str(e)}")
        return jsonify({'error': f'Failed to list jobs: {str(e)}'}), 500

@app.route('/cleanup/<job_id>', methods=['DELETE'])
def cleanup_job(job_id):
    """Clean up a completed job and its files"""
    try:
        if job_id not in pdf_jobs:
            return jsonify({'error': 'Job not found'}), 404
        
        job = pdf_jobs[job_id]
        
        # Delete the output file
        if os.path.exists(job['output_path']):
            os.remove(job['output_path'])
        
        # Remove from jobs dict
        del pdf_jobs[job_id]
        
        return jsonify({
            'message': 'Job cleaned up successfully',
            'job_id': job_id
        })
    
    except Exception as e:
        logger.error(f"Error cleaning up job: {str(e)}")
        return jsonify({'error': f'Failed to cleanup job: {str(e)}'}), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    # Create sample template if none exists
    sample_template_path = os.path.join(TEMPLATE_FOLDER, 'sample_template.pdf')
    if not os.path.exists(sample_template_path):
        logger.info("No template PDF found. Please upload one using /upload-template endpoint")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
