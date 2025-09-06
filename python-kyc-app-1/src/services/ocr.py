from PIL import Image
import os
import subprocess
import re
import cv2

def extract_text_using_tesseract(image_path):
    """Use tesseract directly via subprocess"""
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image file not found: {image_path}")

    tesseract_cmd = os.getenv('TESSERACT_CMD', r'C:\Program Files\Tesseract-OCR\tesseract.exe')
    if not os.path.exists(tesseract_cmd):
        raise FileNotFoundError(f"Tesseract executable not found at {tesseract_cmd}")

    output_base = os.path.join(os.path.dirname(image_path), f'temp_output_{os.path.basename(image_path)}')
    output_file = output_base + '.txt'
    
    try:
        # Run tesseract
        process = subprocess.run(
            [tesseract_cmd, image_path, output_base, '-l', 'eng'],
            capture_output=True,
            text=True,
            check=True
        )
        
        # Read the output file
        if not os.path.exists(output_file):
            raise FileNotFoundError(f"OCR output file not created: {output_file}")

        with open(output_file, 'r', encoding='utf-8') as f:
            text = f.read()
        
        return text
    except subprocess.CalledProcessError as e:
        print(f"Tesseract OCR failed: {e.stderr}")
        return None
    except Exception as e:
        print(f"Error in OCR processing: {str(e)}")
        return None
    finally:
        # Clean up
        try:
            if os.path.exists(output_file):
                os.remove(output_file)
        except Exception as e:
            print(f"Warning: Could not remove temporary file {output_file}: {e}")

def preprocess_image(image_path):
    """
    Preprocess image to improve OCR accuracy
    """
    try:
        # Read image using opencv
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError("Failed to read image")
        
        # Convert to grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Apply thresholding to preprocess the image
        gray = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
        
        # Apply dilation to connect text components
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3,3))
        gray = cv2.dilate(gray, kernel, iterations=1)
        
        # Write the grayscale image to disk as temporary file
        processed_image_path = os.path.join(os.path.dirname(image_path), "temp_processed.png")
        cv2.imwrite(processed_image_path, gray)
        
        return processed_image_path
        
    except Exception as e:
        print(f"Error preprocessing image: {e}")
        return None

def extract_text_from_image(image_path):
    """
    Extract text from image using Tesseract OCR via subprocess
    """
    output_file = None
    processed_image_path = None
    try:
        # Preprocess the image
        processed_image_path = preprocess_image(image_path)
        if not processed_image_path:
            return None

        # Get tesseract command
        tesseract_cmd = os.getenv('TESSERACT_CMD', r'C:\Program Files\Tesseract-OCR\tesseract.exe')
        output_base = os.path.join(os.path.dirname(image_path), 'temp_output')
        output_file = output_base + '.txt'
        
        # Run tesseract with optimized settings
        process = subprocess.run(
            [tesseract_cmd, processed_image_path, output_base, '-l', 'eng', '--oem', '3', '--psm', '6'],
            capture_output=True,
            text=True,
            check=True
        )
        
        # Read the output file
        if not os.path.exists(output_file):
            raise FileNotFoundError(f"OCR output file not created: {output_file}")
            
        with open(output_file, 'r', encoding='utf-8') as f:
            text = f.read()
            
        # Process the extracted text
        fields = extract_fields_from_text(text)
        return fields
        
    except Exception as e:
        print(f"Error processing image {image_path}: {e}")
        return None
        
    finally:
        # Clean up temporary files
        try:
            if output_file and os.path.exists(output_file):
                os.remove(output_file)
            if processed_image_path and os.path.exists(processed_image_path):
                os.remove(processed_image_path)
        except Exception as cleanup_error:
            print(f"Warning: Error during cleanup: {cleanup_error}")

def extract_fields_from_text(text):
    """
    Extract structured fields from OCR text with improved accuracy
    """
    fields = {
        "raw_text": text,
        "name": "",
        "address": "",
        "id_number": "",
        "id_type": "",
        "dob": "",
        "gender": "",
        "confidence": "low"
    }

    # Normalize text: remove extra spaces and convert to uppercase for better matching
    text = ' '.join(text.split())
    text_upper = text.upper()
    
    # Improved patterns for ID numbers
    aadhaar_patterns = [
        r'\b[2-9]{1}[0-9]{3}\s[0-9]{4}\s[0-9]{4}\b',  # With spaces
        r'\b[2-9]{1}[0-9]{11}\b',                      # Without spaces
        r'(?i)(?:aadhaar|uid).*?([2-9]{1}[0-9]{11})'  # Near keyword
    ]
    
    pan_patterns = [
        r'[A-Z]{5}[0-9]{4}[A-Z]{1}',                  # Standard format
        r'(?i)(?:permanent|account|number|pan).*?([A-Z]{5}[0-9]{4}[A-Z]{1})'  # Near keyword
    ]

    # Clean and split text into lines
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    
    # Check for Aadhaar number
    for pattern in aadhaar_patterns:
        aadhaar_match = re.search(pattern, text)
        if aadhaar_match:
            number = aadhaar_match.group()
            # Clean the number
            number = ''.join(c for c in number if c.isdigit())
            if len(number) == 12 and number[0] in '23456789':
                fields['id_type'] = 'Aadhaar'
                fields['id_number'] = number
                fields['confidence'] = 'high'
                break

    # Check for PAN number if Aadhaar not found
    if not fields['id_number']:
        for pattern in pan_patterns:
            pan_match = re.search(pattern, text_upper)
            if pan_match:
                number = pan_match.group()
                # Clean the number
                number = ''.join(c for c in number if c.isalnum())
                if len(number) == 10 and re.match(r'[A-Z]{5}[0-9]{4}[A-Z]{1}', number):
                    fields['id_type'] = 'PAN'
                    fields['id_number'] = number
                    fields['confidence'] = 'high'
                    break

    # Name extraction with improved heuristics
    name_patterns = [
        r'(?i)name[\s:]+([^\n\d]{3,50})',  # After "Name:" label
        r'(?i)(?:mr\.|mrs\.|ms\.|shri|smt)\.?\s+([^\n\d]{3,50})',  # After title
    ]
    
    for pattern in name_patterns:
        name_match = re.search(pattern, text)
        if name_match:
            name = name_match.group(1).strip()
            if len(name) > 3 and not any(c.isdigit() for c in name):
                fields['name'] = name.title()
                break
    
    # If no name found with patterns, try the traditional way
    if not fields['name']:
        for line in lines[:4]:
            if (len(line) > 3 and not any(c.isdigit() for c in line) 
                and not any(word.lower() in line.lower() for word in ['aadhaar', 'unique', 'identification', 'number', 'government'])):
                fields['name'] = line.strip().title()
                break

    # Improved address extraction
    address_keywords = [
        'road', 'street', 'lane', 'nagar', 'district', 'city', 'state', 
        'pin', 'village', 'town', 'building', 'phase', 'sector', 'house'
    ]
    
    # Look for address block (multiple consecutive lines with address indicators)
    address_lines = []
    in_address_block = False
    
    for line in lines:
        line = line.strip()
        # Skip empty lines and known non-address content
        if not line or any(word.lower() in line.lower() for word in ['aadhaar', 'unique', 'identification', 'government']):
            if in_address_block and address_lines:  # End of address block
                break
            continue
            
        # Check if line contains address indicators
        has_address_indicator = any(keyword.lower() in line.lower() for keyword in address_keywords)
        has_pin_code = bool(re.search(r'\b\d{6}\b', line))  # Indian PIN code
        
        if has_address_indicator or has_pin_code:
            in_address_block = True
            address_lines.append(line)
        elif in_address_block:
            # Continue adding lines if we're in an address block
            if len(line) > 5:  # Avoid very short lines
                address_lines.append(line)
            elif address_lines:  # Empty or short line might indicate end of address
                break
    
    # Extract DOB
    dob_patterns = [
        r'(?i)(?:DOB|Date\s+of\s+Birth|Birth\s+Date)\s*:?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})',
        r'(?i)(?:DOB|Date\s+of\s+Birth|Birth\s+Date)\s*:?\s*(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{2,4})',
    ]
    
    for pattern in dob_patterns:
        dob_match = re.search(pattern, text)
        if dob_match:
            fields['dob'] = dob_match.group(1).strip()
            break
    
    # Extract Gender
    gender_patterns = [
        r'(?i)(?:Gender|Sex)\s*:?\s*(Male|Female|M|F)\b',
        r'(?i)\b(Male|Female)\b(?=\s|$)',
    ]
    
    for pattern in gender_patterns:
        gender_match = re.search(pattern, text)
        if gender_match:
            gender = gender_match.group(1).upper()
            if gender in ['M', 'MALE']:
                fields['gender'] = 'Male'
            elif gender in ['F', 'FEMALE']:
                fields['gender'] = 'Female'
            break
    
    if address_lines:
        fields['address'] = ', '.join(address_lines)

    return fields