from flask import jsonify
from src.models.kyc_record import KYCRecord
from src.services.ocr import extract_text_from_image
from src.services.drive import upload_to_drive
from src.db.mongo import get_db

def process_kyc_data(user_id, id_image, selfie_image):
    db = get_db()
    
    # Upload images to Google Drive
    id_image_link = upload_to_drive(id_image)
    selfie_image_link = upload_to_drive(selfie_image)
    
    # Extract text from ID image using OCR
    extracted_text = extract_text_from_image(id_image)
    
    # Validate and prepare KYC data
    kyc_data = {
        "user_id": user_id,
        "id_image_link": id_image_link,
        "selfie_image_link": selfie_image_link,
        "extracted_data": extracted_text
    }
    
    # Create a new KYC record
    kyc_record = KYCRecord(**kyc_data)
    
    # Save the KYC record to the database
    db.kyc_records.insert_one(kyc_record.to_dict())
    
    return jsonify({"message": "KYC data processed successfully", "data": kyc_data}), 201