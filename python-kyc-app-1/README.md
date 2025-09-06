# KYC Validation Web Application

This project is a KYC (Know Your Customer) validation web application built using Python and Flask. It allows users to upload their identification documents, which are then processed to extract relevant information for KYC compliance. The application utilizes Google Drive for storing user photos and Tesseract OCR for text extraction from ID proofs.

## Features

- User authentication for secure access
- Photo upload functionality for KYC documents
- OCR processing to extract text from ID proofs
- Data validation and storage in MongoDB Atlas
- Simple and accessible frontend UI for user interactions

## Project Structure

```
python-kyc-app
├── src
│   ├── main.py                # Entry point of the application
│   ├── api                    # API routes and authentication
│   ├── services               # Business logic for OCR and Google Drive
│   ├── models                 # MongoDB models for user and KYC records
│   ├── db                     # Database connection management
│   ├── schemas                # Data validation schemas
│   ├── templates              # HTML templates for the frontend
│   └── static                 # Static files (CSS, JS)
├── tests                      # Unit tests for the application
├── Dockerfile                 # Docker configuration for the application
├── docker-compose.yml         # Docker Compose configuration
├── requirements.txt           # Python dependencies
├── .env.example               # Example environment variables
└── README.md                  # Project documentation
```

## Installation

1. Clone the repository:
   ```
   git clone <repository-url>
   cd python-kyc-app
   ```

2. Create a virtual environment and activate it:
   ```
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   ```

3. Install the required dependencies:
   ```
   pip install -r requirements.txt
   ```

4. Set up environment variables by copying `.env.example` to `.env` and filling in the necessary values.

## Usage

1. Start the application:
   ```
   python src/main.py
   ```

2. Access the application in your web browser at `http://localhost:5000`.

3. Follow the on-screen instructions to upload your identification documents and complete the KYC process.

## Testing

To run the tests, use the following command:
```
pytest tests/
```

## License

This project is licensed under the MIT License. See the LICENSE file for more details.