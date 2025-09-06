from flask import Blueprint, render_template

main = Blueprint('main', __name__)

@main.route('/')
def index():
    return render_template('terms.html')

@main.route('/kyc')
def kyc_form():
    return render_template('index.html')

@main.route('/review')
def review():
    from flask import request, current_app, abort
    from bson import ObjectId
    from db.mongo import get_database
    
    try:
        # Get record ID from query parameters
        record_id = request.args.get('id')
        if not record_id:
            return "Record ID not provided", 400
        
        # Get database connection
        db = get_database()
        
        try:
            # Convert string ID to ObjectId
            object_id = ObjectId(record_id)
        except:
            return "Invalid record ID format", 400
            
        # Find the record
        record = db.kyc_records.find_one({'_id': object_id})
        
        if not record:
            return "Record not found", 404
            
        # Convert ObjectId to string for template
        record['_id'] = str(record['_id'])
        
        current_app.logger.info(f"Retrieved record: {record}")
        return render_template('review.html', record=record)
        
    except Exception as e:
        current_app.logger.error(f"Error retrieving record: {e}")
        return "Error retrieving record", 500


@main.route('/success')
def success():
    from flask import request, current_app, abort
    from bson import ObjectId
    from db.mongo import get_database
    
    try:
        # Get record ID from query parameters
        record_id = request.args.get('id')
        if not record_id:
            return "Record ID not provided", 400
        
        # Get database connection
        db = get_database()
        
        try:
            # Convert string ID to ObjectId
            object_id = ObjectId(record_id)
        except:
            return "Invalid record ID format", 400
            
        # Find the record
        record = db.kyc_records.find_one({'_id': object_id})
        
        if not record:
            return "Record not found", 404
            
        # Convert ObjectId to string for template
        record['_id'] = str(record['_id'])
        
        current_app.logger.info(f"Retrieved record for success page: {record}")
        return render_template('success.html', record=record)
        
    except Exception as e:
        current_app.logger.error(f"Error retrieving record for success page: {e}")
        return "Error retrieving record", 500
