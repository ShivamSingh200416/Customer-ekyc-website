from mongoengine import Document, StringField, DateTimeField, ListField, DictField
from datetime import datetime

class KYCRecord(Document):
    name = StringField(required=False, default='')
    address = StringField(required=False, default='')
    id_number = StringField(required=False, default='')
    id_type = StringField(required=False, default='')
    dob = StringField(required=False, default='')
    gender = StringField(required=False, default='')
    confidence = StringField(required=False, default='low')
    raw_text_front = StringField(required=False, default='')
    raw_text_back = StringField(required=False, default='')
    photos = ListField(StringField())  # List of URLs to the uploaded photos
    geolocation = DictField()  # To store latitude and longitude
    created_at = DateTimeField(default=datetime.utcnow)  # Timestamp of record creation

    meta = {
        'collection': 'kyc_records',
        'indexes': [
            {'fields': ['id_number'], 'unique': True, 'sparse': True}  # Only enforce uniqueness for non-empty values
        ]
    }