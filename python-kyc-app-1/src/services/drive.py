import os
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError

class GoogleDriveService:
    def __init__(self):
        credentials_path = os.getenv('GOOGLE_SERVICE_ACCOUNT_FILE')
        if not credentials_path or not os.path.exists(credentials_path):
            raise ValueError("Google Drive service account credentials not found")
        
        self.credentials = service_account.Credentials.from_service_account_file(
            credentials_path,
            scopes=['https://www.googleapis.com/auth/drive.file']
        )
        self.service = build('drive', 'v3', credentials=self.credentials)
        self.folder_id = os.getenv('GOOGLE_DRIVE_FOLDER_ID')

    def upload_file(self, file_path):
        """
        Upload a file to Google Drive and return its sharable link
        """
        try:
            file_metadata = {
                'name': os.path.basename(file_path),
            }
            
            if self.folder_id:
                file_metadata['parents'] = [self.folder_id]

            mime_type = 'image/jpeg' if file_path.lower().endswith(('.jpg', '.jpeg')) else 'image/png'
            media = MediaFileUpload(file_path, mimetype=mime_type, resumable=True)
            
            file = self.service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id,webViewLink'
            ).execute()

            # Make the file accessible via link
            self.service.permissions().create(
                fileId=file.get('id'),
                body={'type': 'anyone', 'role': 'reader'},
                fields='id'
            ).execute()

            return file.get('webViewLink')

        except HttpError as error:
            print(f'An error occurred while uploading to Drive: {error}')
            return None

# Global instance
_drive_service = None

def get_drive_service():
    """
    Get or create Google Drive service instance
    """
    global _drive_service
    if _drive_service is None:
        try:
            _drive_service = GoogleDriveService()
        except Exception as e:
            print(f"Warning: Failed to initialize Google Drive service: {e}")
            return None
    return _drive_service

def upload_to_drive(file_path):
    """
    Upload a file to Google Drive and return its sharable link.
    If Drive service is not available, return the local path.
    """
    service = get_drive_service()
    if service:
        link = service.upload_file(file_path)
        if link:
            return link
    # Fallback to local path if upload fails
    return file_path