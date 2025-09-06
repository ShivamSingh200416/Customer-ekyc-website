from marshmallow import Schema, fields, validate

class KYCRecordSchema(Schema):
    name = fields.String(required=True, validate=validate.Length(min=1))
    address = fields.String(required=True, validate=validate.Length(min=1))
    id_number = fields.String(required=True, validate=validate.Length(min=1))
    photo_url = fields.String(required=True, validate=validate.Length(min=1))
    created_at = fields.DateTime(required=True)