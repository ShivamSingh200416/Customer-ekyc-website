from flask import Blueprint, request, jsonify, current_app
from werkzeug.security import generate_password_hash, check_password_hash
from models.user import User
from db.mongo import MongoDB
import jwt
from functools import wraps
from datetime import datetime, timedelta

auth = Blueprint('auth', __name__)
db = MongoDB()

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token:
            return jsonify({'error': 'Token is missing', 'code': 'NO_TOKEN'}), 401
            
        try:
            token = token.split(' ')[1]  # Remove 'Bearer ' prefix
            data = jwt.decode(token, current_app.config['SECRET_KEY'], algorithms=['HS256'])
            current_user = db.find_one('users', {'username': data['username']})
            if not current_user:
                return jsonify({'error': 'Invalid token', 'code': 'INVALID_TOKEN'}), 401
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token has expired', 'code': 'TOKEN_EXPIRED'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Invalid token', 'code': 'INVALID_TOKEN'}), 401
        except Exception as e:
            current_app.logger.error(f'Auth error: {str(e)}')
            return jsonify({'error': 'Could not verify token', 'code': 'AUTH_ERROR'}), 401
            
        return f(current_user, *args, **kwargs)
    return decorated

auth_bp = Blueprint('auth', __name__)

@auth.route('/register', methods=['POST'])
def register():
    try:
        data = request.json
        username = data.get('username')
        password = data.get('password')
        email = data.get('email')

        if not username or not password or not email:
            return jsonify({
                'error': 'All fields are required',
                'code': 'MISSING_FIELDS'
            }), 400

        # Check if user already exists
        existing_user = db.find_one('users', {'username': username})
        if existing_user:
            return jsonify({
                'error': 'Username already exists',
                'code': 'USER_EXISTS'
            }), 400

        # Hash password
        hashed_password = generate_password_hash(password)

        # Create new user
        new_user = {
            'username': username,
            'password': hashed_password,
            'email': email,
            'created_at': datetime.utcnow(),
            'role': 'user'
        }

        # Save user to database
        db.insert_one('users', new_user)

        return jsonify({
            'message': 'User registered successfully',
            'username': username
        }), 201

    except Exception as e:
        current_app.logger.error(f'Registration error: {str(e)}')
        return jsonify({
            'error': 'Registration failed',
            'code': 'REG_ERROR'
        }), 500

@auth.route('/login', methods=['POST'])
def login():
    try:
        data = request.json
        username = data.get('username')
        password = data.get('password')

        if not username or not password:
            return jsonify({
                'error': 'Username and password are required',
                'code': 'MISSING_CREDS'
            }), 400

        # Find user
        user = db.find_one('users', {'username': username})

        if not user or not check_password_hash(user['password'], password):
            return jsonify({
                'error': 'Invalid username or password',
                'code': 'INVALID_CREDS'
            }), 401

        # Generate token
        token = jwt.encode({
            'username': user['username'],
            'role': user['role'],
            'exp': datetime.utcnow() + timedelta(days=1)
        }, current_app.config['SECRET_KEY'], algorithm='HS256')

        return jsonify({
            'message': 'Login successful',
            'token': token,
            'username': user['username'],
            'role': user['role']
        }), 200

    except Exception as e:
        current_app.logger.error(f'Login error: {str(e)}')
        return jsonify({
            'error': 'Login failed',
            'code': 'LOGIN_ERROR'
        }), 500