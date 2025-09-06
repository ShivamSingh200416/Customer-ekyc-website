from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import os
import logging
from logging.handlers import RotatingFileHandler
import time
from werkzeug.exceptions import RequestEntityTooLarge
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def create_app():
    app = Flask(__name__)
    
    # Configuration
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key')
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
    
    # Upload folder configuration
    upload_folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
    os.makedirs(upload_folder, exist_ok=True)
    app.config['UPLOAD_FOLDER'] = upload_folder
    
    # CORS configuration
    CORS(app, resources={
        r"/api/*": {"origins": "*"},
        r"/static/*": {"origins": "*"},
        r"/*": {"origins": "*"}
    })
    
    # Setup logging
    log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
    os.makedirs(log_dir, exist_ok=True)
    
    if not app.debug:
        file_handler = RotatingFileHandler(
            os.path.join(log_dir, 'kyc_app.log'), 
            maxBytes=10240, 
            backupCount=10
        )
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
        ))
        file_handler.setLevel(logging.INFO)
        app.logger.addHandler(file_handler)
        app.logger.setLevel(logging.INFO)
        app.logger.info('KYC application startup')

    # Import and register blueprints
    from api.routes import api
    from main_routes import main
    
    app.register_blueprint(api, url_prefix='/api')
    app.register_blueprint(main)
    
    # Serve uploaded files
    @app.route('/uploads/<filename>')
    def uploaded_file(filename):
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

    # Error handlers
    @app.errorhandler(413)
    @app.errorhandler(RequestEntityTooLarge)
    def handle_file_too_large(e):
        return jsonify({'error': 'File too large. Maximum size is 16MB.'}), 413
    
    @app.errorhandler(404)
    def handle_not_found(e):
        return jsonify({'error': 'Endpoint not found'}), 404
    
    @app.errorhandler(500)
    def handle_internal_error(e):
        app.logger.error(f'Internal server error: {str(e)}')
        return jsonify({'error': 'Internal server error'}), 500

    # Add request timing middleware
    @app.before_request
    def before_request():
        setattr(app, 'request_start_time', time.time())

    @app.after_request
    def after_request(response):
        if hasattr(app, 'request_start_time'):
            elapsed = time.time() - getattr(app, 'request_start_time')
            app.logger.info(f'Request completed in {elapsed:.2f}s')
        return response

    return app

if __name__ == '__main__':
    try:
        print("Starting eKYC Flask application...")
        print("Server will be available at: http://localhost:5000")
        print("Press Ctrl+C to stop the server")
        app = create_app()
        app.run(debug=True, host='127.0.0.1', port=5000, use_reloader=False, threaded=True)
    except Exception as e:
        print(f"Failed to start server: {e}")
        import traceback
        traceback.print_exc()