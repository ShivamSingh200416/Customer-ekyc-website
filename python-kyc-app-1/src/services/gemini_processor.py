import google.generativeai as genai
import os
from PIL import Image
import fitz  # PyMuPDF
import io
import json
import re

# Configure Gemini API
gemini_api_key = os.getenv("GEMINI_API_KEY")
if not gemini_api_key:
    raise ValueError("GEMINI_API_KEY environment variable not set.")
genai.configure(api_key=gemini_api_key)
model = genai.GenerativeModel('gemini-1.5-flash')

def process_document_with_gemini(file_path):
    """Process ID document using Gemini AI and parse the JSON response."""
    try:
        print(f"Processing document: {file_path}")
        if not os.path.exists(file_path):
            print(f"File not found: {file_path}")
            return None
            
        try:
            if file_path.lower().endswith('.pdf'):
                doc = fitz.open(file_path)
                page = doc[0]
                pix = page.get_pixmap()
                img_data = pix.tobytes("png")
                image = Image.open(io.BytesIO(img_data))
                doc.close()
            else:
                image = Image.open(file_path)
        except Exception as e:
            print(f"Error loading document: {e}")
            return None

        prompt = """Analyze this ID document and extract the following information accurately.
        Format your response strictly as a JSON object with the specified keys.

        1.  **Document Type**: Classify as "Aadhaar", "PAN", "Passport", "Driving License", or "Other".
        2.  **Document Number**: Extract the document number (12-digit Aadhaar, 10-character PAN, etc.).
        3.  **Full Name**: Extract the full name in Title Case.
        4.  **Date of Birth**: Extract in DD/MM/YYYY format.
        5.  **Gender**: Extract as "Male" or "Female".
        6.  **Address**: Extract the complete address.

        JSON structure:
        {
            "doc_type": "",
            "doc_number": "",
            "name": "",
            "dob": "",
            "gender": "",
            "address": ""
        }
        
        IMPORTANT: Return ONLY the JSON object, no other text or explanation."""

        print("Calling Gemini API...")
        response = model.generate_content([prompt, image])
        
        if not response or not response.text:
            print("No response from Gemini API")
            return None
            
        print(f"Gemini raw response: {response.text}")
        
        # Clean the response text to extract only the JSON part.
        text = response.text.strip()
        
        # Try multiple patterns to extract JSON
        patterns = [
            r'```json\s*({.*?})\s*```',  # JSON in code blocks
            r'```\s*({.*?})\s*```',      # JSON in generic code blocks
            r'({.*?})',                   # Any JSON-like structure
        ]
        
        json_data = None
        for pattern in patterns:
            match = re.search(pattern, text, re.DOTALL)
            if match:
                json_str = match.group(1).strip()
                try:
                    json_data = json.loads(json_str)
                    print(f"Successfully parsed JSON: {json_data}")
                    break
                except json.JSONDecodeError as e:
                    print(f"JSON decode error with pattern {pattern}: {e}")
                    continue
        
        # If no JSON found, try to parse the entire response as JSON
        if not json_data:
            try:
                json_data = json.loads(text)
                print(f"Successfully parsed entire response as JSON: {json_data}")
            except json.JSONDecodeError:
                print(f"Could not parse response as JSON. Raw text: {text}")
                return None
        
        return json_data

    except Exception as e:
        print(f"Error processing document with Gemini: {e}")
        import traceback
        traceback.print_exc()
        # Return a default structure instead of None to prevent downstream errors
        return {
            "doc_type": "Unknown",
            "doc_number": "",
            "name": "",
            "dob": "",
            "gender": "",
            "address": ""
        }
