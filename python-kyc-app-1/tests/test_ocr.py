import unittest
from src.services.ocr import extract_text_from_image

class TestOCR(unittest.TestCase):

    def test_extract_text_from_image_valid(self):
        # Assuming we have a sample image with known text
        image_path = 'tests/sample_id_image.jpg'
        expected_text = 'John Doe\n123 Main St\nCity, State, ZIP\nID Number: 123456789'
        extracted_text = extract_text_from_image(image_path)
        self.assertIn(expected_text, extracted_text)

    def test_extract_text_from_image_invalid(self):
        # Test with an invalid image path
        image_path = 'tests/invalid_image.jpg'
        with self.assertRaises(FileNotFoundError):
            extract_text_from_image(image_path)

    def test_extract_text_from_image_empty(self):
        # Test with an empty image
        image_path = 'tests/empty_image.jpg'
        extracted_text = extract_text_from_image(image_path)
        self.assertEqual(extracted_text, '')

if __name__ == '__main__':
    unittest.main()