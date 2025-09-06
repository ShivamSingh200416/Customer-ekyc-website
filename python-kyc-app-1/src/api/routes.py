from flask import Blueprint, request, jsonify, current_app, redirect, url_for
import os
import base64
import re
import json
from werkzeug.utils import secure_filename
from services.ocr import extract_text_from_image
from services.drive import upload_to_drive
from db.mongo import MongoDB
from functools import wraps
import time
from PIL import Image
import io
import fitz  # PyMuPDF

api = Blueprint('api', __name__)
db = MongoDB()

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'pdf'}

def allowed_file(filename):
    """Check if the file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def compress_image(image_data, max_size=(1024, 1024)):
    """Compress image to reduce file size"""
    try:
        img = Image.open(io.BytesIO(image_data))
        img.thumbnail(max_size, Image.Resampling.LANCZOS)
        output = io.BytesIO()
        # Ensure image is in a web-friendly format like JPEG
        if img.mode in ("RGBA", "P"): # Convert transparent images
            img = img.convert("RGB")
        img.save(output, format='JPEG', quality=85, optimize=True)
        output.seek(0)
        return output.getvalue()
    except Exception as e:
        current_app.logger.error(f"Image compression error: {e}")
        return image_data

def log_execution_time(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        start = time.time()
        result = f(*args, **kwargs)
        end = time.time()
        current_app.logger.info(f'{f.__name__} executed in {end - start:.2f}s')
        return result
    return wrapper

@api.route('/upload', methods=['POST'])
@log_execution_time
def upload_kyc():
    """Handle KYC document upload and processing"""
    try:
        # Define required and optional fields
        required_targets = ['photo', 'id_proof_front', 'id_proof_back']
        optional_targets = ['signature']
        image_targets = required_targets + optional_targets
        
        # Initialize storage
        image_data = {}
        temp_paths = {}
        timestamp = int(time.time())
        
        # Ensure directories exist
        upload_folder = current_app.config['UPLOAD_FOLDER']
        os.makedirs(upload_folder, exist_ok=True)
        
        # Create static/img directory if it doesn't exist
        static_img_folder = os.path.join(current_app.static_folder, 'img')
        os.makedirs(static_img_folder, exist_ok=True)

        # Validate required fields
        missing_fields = [target for target in required_targets 
                     if target not in request.files and target not in request.form]
        if missing_fields:
            return jsonify({
                'error': f'Missing required fields: {", ".join(missing_fields)}'
            }), 400
            
        for target in image_targets:
            data = None
            filename_base = f"{target}_{timestamp}"
            filename = f"{filename_base}.jpg" # Default to jpg after processing

            if target in request.form and request.form[target].startswith('data:image'):
                data_url = request.form[target]
                try:
                    data = base64.b64decode(re.sub('^data:image/.+;base64,', '', data_url))
                except (TypeError, base64.binascii.Error):
                    return jsonify({'error': f'Invalid base64 for {target}'}), 400
            
            elif target in request.files:
                file = request.files[target]
                if file.filename == '':
                    return jsonify({'error': f'No file for {target}'}), 400
                if not allowed_file(file.filename):
                    return jsonify({'error': 'Invalid file type. Use JPG, PNG, or PDF.'}), 400
                
                raw_data = file.read()
                if file.filename.lower().endswith('.pdf'):
                    try:
                        pdf_doc = fitz.open(stream=raw_data, filetype="pdf")
                        page = pdf_doc.load_page(0)  # Get the first page
                        pix = page.get_pixmap(dpi=300) # Render at high DPI for quality
                        data = pix.tobytes("jpeg") # Convert to jpeg bytes
                        pdf_doc.close()
                    except Exception as e:
                        current_app.logger.error(f"PDF processing error: {e}")
                        return jsonify({'error': 'Failed to process PDF file.'}), 400
                else:
                    data = raw_data
                filename = f"{filename_base}_{secure_filename(file.filename)}"

            if not data:
                return jsonify({'error': f'Missing data for {target}'}), 400

            image_data[target] = compress_image(data)
            # Standardize all output to .jpg for consistency after processing
            temp_paths[target] = os.path.join(upload_folder, os.path.splitext(filename)[0] + ".jpg")

        for target, path in temp_paths.items():
            with open(path, 'wb') as f:
                f.write(image_data[target])

        try:
            current_app.logger.info('Starting OCR processing')
            # Initialize empty OCR results
            merged_ocr = {
                'name': '',
                'id_number': '',
                'address': '',
                'dob': '',
                'gender': '',
                'id_type': '',
                'raw_text_front': '',
                'raw_text_back': ''
            }
            
            try:
                # Process front ID with Gemini
                from services.gemini_processor import process_document_with_gemini
                
                current_app.logger.info('Starting Gemini document processing')
                
                if 'id_proof_front' in temp_paths and os.path.exists(temp_paths['id_proof_front']):
                    current_app.logger.info(f'Processing front ID: {temp_paths["id_proof_front"]}')
                    gemini_results = process_document_with_gemini(temp_paths['id_proof_front'])
                    current_app.logger.info(f'Gemini front results: {gemini_results}')
                    
                    if gemini_results:
                        merged_ocr.update({
                            'name': gemini_results.get('name', ''),
                            'id_number': gemini_results.get('doc_number', ''),
                            'address': gemini_results.get('address', ''),
                            'dob': gemini_results.get('dob', ''),
                            'gender': gemini_results.get('gender', ''),
                            'id_type': gemini_results.get('doc_type', ''),
                            'raw_text_front': str(gemini_results)  # Store full Gemini response
                        })
                        current_app.logger.info(f'Updated merged_ocr with front results: {merged_ocr}')
                    else:
                        current_app.logger.warning('No results from Gemini for front ID')
                
                # Process back ID with Gemini
                if 'id_proof_back' in temp_paths and os.path.exists(temp_paths['id_proof_back']):
                    current_app.logger.info(f'Processing back ID: {temp_paths["id_proof_back"]}')
                    gemini_results_back = process_document_with_gemini(temp_paths['id_proof_back'])
                    current_app.logger.info(f'Gemini back results: {gemini_results_back}')
                    
                    if gemini_results_back:
                        # Only update empty fields from back side
                        if not merged_ocr['name']: merged_ocr['name'] = gemini_results_back.get('name', '')
                        if not merged_ocr['id_number']: merged_ocr['id_number'] = gemini_results_back.get('doc_number', '')
                        if not merged_ocr['address']: merged_ocr['address'] = gemini_results_back.get('address', '')
                        if not merged_ocr['dob']: merged_ocr['dob'] = gemini_results_back.get('dob', '')
                        if not merged_ocr['gender']: merged_ocr['gender'] = gemini_results_back.get('gender', '')
                        if not merged_ocr['id_type']: merged_ocr['id_type'] = gemini_results_back.get('doc_type', '')
                        merged_ocr['raw_text_back'] = str(gemini_results_back)  # Store full Gemini response
                        current_app.logger.info(f'Updated merged_ocr with back results: {merged_ocr}')
                    else:
                        current_app.logger.warning('No results from Gemini for back ID')
                
                current_app.logger.info(f'Final OCR Results: {merged_ocr}')
                
            except Exception as e:
                current_app.logger.error(f'OCR processing error: {str(e)}')
                import traceback
                current_app.logger.error(f'Traceback: {traceback.format_exc()}')
                # Continue with empty OCR results if processing fails
            
            # Handle file storage - copy files to static directory for web access
            urls = {}
            static_img_folder = os.path.join(current_app.static_folder, 'uploads')
            os.makedirs(static_img_folder, exist_ok=True)
            
            if os.getenv('GOOGLE_SERVICE_ACCOUNT_FILE'):
                current_app.logger.info('Uploading files to Google Drive')
                try:
                    for target, path in temp_paths.items():
                        if os.path.exists(path):
                            urls[target] = upload_to_drive(path)
                except Exception as e:
                    current_app.logger.error(f'Google Drive upload error: {str(e)}')
                    # Fallback to local static files
                    for target, path in temp_paths.items():
                        if os.path.exists(path):
                            import shutil
                            filename = os.path.basename(path)
                            static_path = os.path.join(static_img_folder, filename)
                            shutil.copy2(path, static_path)
                            urls[target] = f'/static/uploads/{filename}'
            else:
                current_app.logger.info('Google Drive upload not configured, using static files')
                # Copy files to static directory for web access
                for target, path in temp_paths.items():
                    if os.path.exists(path):
                        import shutil
                        filename = os.path.basename(path)
                        static_path = os.path.join(static_img_folder, filename)
                        shutil.copy2(path, static_path)
                        urls[target] = f'/static/uploads/{filename}'
                        current_app.logger.info(f'Copied {target} to static path: {urls[target]}')

            geolocation_data = request.form.get('geolocation')
            location = None
            if geolocation_data:
                try:
                    location = json.loads(geolocation_data)
                except json.JSONDecodeError:
                    current_app.logger.warning("Invalid geolocation format received.")

            kyc_record = {
                'name': merged_ocr.get('name') or '',
                'address': merged_ocr.get('address') or '',
                'dob': merged_ocr.get('dob') or '',
                'gender': merged_ocr.get('gender') or '',
                'id_type': merged_ocr.get('id_type') or '',
                'id_number': merged_ocr.get('id_number'),  # Allow None/empty for non-unique
                'confidence': merged_ocr.get('confidence') or 'low',
                'raw_text_front': merged_ocr.get('raw_text_front') or '',
                'raw_text_back': merged_ocr.get('raw_text_back') or '',
                'photo_url': urls.get('photo', ''),
                'id_proof_front_url': urls.get('id_proof_front', ''),
                'id_proof_back_url': urls.get('id_proof_back', ''),
                'signature_url': urls.get('signature', ''),
                'created_at': time.time(),
                'status': 'pending'
            }

            if location:
                kyc_record['geolocation'] = location
            current_app.logger.info('Saving to MongoDB')
            
            # Add timestamp to make records unique even with same ID number
            kyc_record['submission_timestamp'] = time.time()
            kyc_record['unique_identifier'] = f"{kyc_record.get('id_number', 'unknown')}_{int(time.time())}"
                
            record_id = db.insert_one('kyc_records', kyc_record)

            return jsonify({
                'success': True, 
                'message': 'KYC submitted successfully',
                'record_id': str(record_id),
                'data': {k: v for k, v in kyc_record.items() if k in ['name', 'address', 'dob', 'gender', 'id_type', 'id_number']}
            })

        finally:
            for path in temp_paths.values():
                if os.path.exists(path): os.remove(path)

    except Exception as e:
        current_app.logger.error(f'KYC upload error: {str(e)}')
        import traceback
        current_app.logger.error(f'Full traceback: {traceback.format_exc()}')
        return jsonify({'error': f'Internal server error: {str(e)}'}), 500

# Other routes remain unchanged
@api.route('/status/<record_id>', methods=['GET'])
@log_execution_time
def get_kyc_status(record_id):
    try:
        record = db.find_one('kyc_records', {'_id': record_id})
        if not record: return jsonify({'error': 'Record not found'}), 404
        return jsonify({'success': True, 'data': {'status': record.get('status'), 'name': record.get('name')}})
    except Exception as e:
        current_app.logger.error(f'Status check error: {str(e)}')
        return jsonify({'error': 'Internal server error'}), 500

@api.route('/records', methods=['GET'])
@log_execution_time
def get_kyc_records():
    try:
        records = db.find_all('kyc_records')
        for record in records: record['_id'] = str(record['_id'])
        return jsonify({'success': True, 'data': records})
    except Exception as e:
        current_app.logger.error(f'Records fetch error: {str(e)}')
        return jsonify({'error': 'Internal server error'}), 500
