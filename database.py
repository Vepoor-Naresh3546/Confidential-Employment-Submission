"""
TinyDB Database Module for Secure Employment Reference System
"""
from tinydb import TinyDB, Query
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
import os
from datetime import datetime
import uuid

# --- Database Initialization ---
os.makedirs('data', exist_ok=True)
db = TinyDB('data/database.json')

users_table = db.table('users')
files_table = db.table('files')
shared_secrets_table = db.table('shared_secrets')
reference_requests_table = db.table('reference_requests')
verification_status_table = db.table('verification_status')
audit_logs_table = db.table('audit_logs')

# --- User Class ---
class User(UserMixin):
    # FIX: Changed 'user_id' to 'id' to match the key in the database dictionary
    def __init__(self, id, username, email, password_hash, user_type, 
                 organization_name=None, contact_person=None, phone=None, 
                 address=None, created_at=None):
        self.id = id # Updated assignment
        self.username = username
        self.email = email
        self.password_hash = password_hash
        self.user_type = user_type
        self.organization_name = organization_name
        self.contact_person = contact_person
        self.phone = phone
        self.address = address
        self.created_at = created_at or datetime.now().isoformat()
    
    def get_id(self):
        return str(self.id)
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'password_hash': self.password_hash,
            'user_type': self.user_type,
            'organization_name': self.organization_name,
            'contact_person': self.contact_person,
            'phone': self.phone,
            'address': self.address,
            'created_at': self.created_at
        }

# --- User Management Functions ---

def create_user(username, email, password, user_type, organization_name=None,
                contact_person=None, phone=None, address=None):
    """Create a new user"""
    UserQuery = Query()
    
    if users_table.search(UserQuery.username == username):
        return None, "Username already exists"
    if users_table.search(UserQuery.email == email):
        return None, "Email already exists"
    
    user_id = str(uuid.uuid4())
    password_hash = generate_password_hash(password)
    
    user = User(
        id=user_id, # Passed as 'id' to match the corrected __init__
        username=username,
        email=email,
        password_hash=password_hash,
        user_type=user_type,
        organization_name=organization_name,
        contact_person=contact_person,
        phone=phone,
        address=address
    )
    
    users_table.insert(user.to_dict())
    return user, None


def authenticate_user(username, password):
    """Authenticate user credentials"""
    UserQuery = Query()
    result = users_table.search(UserQuery.username == username)
    
    if not result:
        return None, "Invalid username or password"
    
    user_data = result[0]
    if not check_password_hash(user_data['password_hash'], password):
        return None, "Invalid username or password"
    
    # This line now works because User.__init__ accepts 'id'
    user = User(**user_data) 
    return user, None


def get_user_by_id(user_id):
    """Get user by ID"""
    UserQuery = Query()
    result = users_table.search(UserQuery.id == user_id)
    
    if not result:
        return None
    
    # This line now works because User.__init__ accepts 'id'
    return User(**result[0])


def get_user_by_username(username):
    """Get user by username"""
    UserQuery = Query()
    result = users_table.search(UserQuery.username == username)
    
    if not result:
        return None
    
    # This line now works because User.__init__ accepts 'id'
    return User(**result[0])


def get_users_by_type(user_type):
    """Get all users of a specific type"""
    UserQuery = Query()
    results = users_table.search(UserQuery.user_type == user_type)
    return [User(**data) for data in results]


def update_user_profile(user_id, **kwargs):
    """Update user profile"""
    UserQuery = Query()
    users_table.update(kwargs, UserQuery.id == user_id)

# --- File Metadata Functions ---

def save_file_metadata(file_id, filename, original_filename, uploader_id, uploader_type,
                       encrypted_path, hmac_value, affine_keys, file_size, file_type,
                       recipient_id=None, recipient_type=None, description=None):
    """Save file metadata to database"""
    file_data = {
        'id': file_id,
        'filename': filename,
        'original_filename': original_filename,
        'uploader_id': uploader_id,
        'uploader_type': uploader_type,
        'encrypted_path': encrypted_path,
        'hmac_value': hmac_value,
        'affine_keys': affine_keys,
        'file_size': file_size,
        'file_type': file_type,
        'recipient_id': recipient_id,
        'recipient_type': recipient_type,
        'description': description,
        'uploaded_at': datetime.now().isoformat(),
        'status': 'uploaded'
    }
    files_table.insert(file_data)
    return file_data


def get_files_by_uploader(uploader_id):
    """Get all files uploaded by a user"""
    FileQuery = Query()
    return files_table.search(FileQuery.uploader_id == uploader_id)


def get_files_for_recipient(recipient_id):
    """Get all files shared with a recipient"""
    FileQuery = Query()
    return files_table.search(FileQuery.recipient_id == recipient_id)


def get_file_by_id(file_id):
    """Get file by ID"""
    FileQuery = Query()
    result = files_table.search(FileQuery.id == file_id)
    return result[0] if result else None

# --- Shared Secrets Functions ---

def save_shared_secret(secret_id, owner_id, owner_type, recipient_id, recipient_type,
                       hmac_secret, affine_keys, description=None):
    """Save shared secret between users"""
    secret_data = {
        'id': secret_id,
        'owner_id': owner_id,
        'owner_type': owner_type,
        'recipient_id': recipient_id,
        'recipient_type': recipient_type,
        'hmac_secret': hmac_secret,
        'affine_keys': affine_keys,
        'description': description,
        'created_at': datetime.now().isoformat(),
        'status': 'active'
    }
    shared_secrets_table.insert(secret_data)
    return secret_data


def get_shared_secrets_for_user(user_id):
    """Get all shared secrets where user is owner or recipient"""
    SecretQuery = Query()
    owned = shared_secrets_table.search(SecretQuery.owner_id == user_id)
    received = shared_secrets_table.search(SecretQuery.recipient_id == user_id)
    return owned + received


def get_shared_secret_by_id(secret_id):
    """Get shared secret by ID"""
    SecretQuery = Query()
    result = shared_secrets_table.search(SecretQuery.id == secret_id)
    return result[0] if result else None


def get_shared_secret_between_users(user1_id, user2_id):
    """Get shared secret between two users"""
    SecretQuery = Query()
    result = shared_secrets_table.search(
        ((SecretQuery.owner_id == user1_id) & (SecretQuery.recipient_id == user2_id)) |
        ((SecretQuery.owner_id == user2_id) & (SecretQuery.recipient_id == user1_id))
    )
    return result[0] if result else None

# --- Reference Request Functions ---

def create_reference_request(request_id, requester_id, requester_type, 
                             target_id, target_type, student_id=None,
                             subject=None, description=None, priority='normal'):
    """Create a reference request"""
    request_data = {
        'id': request_id,
        'requester_id': requester_id,
        'requester_type': requester_type,
        'target_id': target_id,
        'target_type': target_type,
        'student_id': student_id,
        'subject': subject,
        'description': description,
        'priority': priority,
        'status': 'pending',
        'created_at': datetime.now().isoformat(),
        'updated_at': datetime.now().isoformat()
    }
    reference_requests_table.insert(request_data)
    return request_data


def get_reference_requests_by_requester(requester_id):
    """Get all reference requests made by a user"""
    RequestQuery = Query()
    return reference_requests_table.search(RequestQuery.requester_id == requester_id)


def get_reference_requests_for_target(target_id):
    """Get all reference requests targeting a user"""
    RequestQuery = Query()
    return reference_requests_table.search(RequestQuery.target_id == target_id)


def get_reference_requests_for_student(student_id):
    """Get all reference requests related to a student"""
    RequestQuery = Query()
    return reference_requests_table.search(RequestQuery.student_id == student_id)


def update_reference_request_status(request_id, status, response=None):
    """Update reference request status"""
    RequestQuery = Query()
    update_data = {
        'status': status,
        'updated_at': datetime.now().isoformat()
    }
    if response:
        update_data['response'] = response
    reference_requests_table.update(update_data, RequestQuery.id == request_id)


def get_reference_request_by_id(request_id):
    """Get reference request by ID"""
    RequestQuery = Query()
    result = reference_requests_table.search(RequestQuery.id == request_id)
    return result[0] if result else None

# --- Verification Status Functions ---

def create_verification_status(verification_id, student_id, verifier_id, verifier_type,
                                 verification_type, status='pending', details=None):
    """Create verification status record"""
    verification_data = {
        'id': verification_id,
        'student_id': student_id,
        'verifier_id': verifier_id,
        'verifier_type': verifier_type,
        'verification_type': verification_type,
        'status': status,
        'details': details,
        'created_at': datetime.now().isoformat(),
        'updated_at': datetime.now().isoformat()
    }
    verification_status_table.insert(verification_data)
    return verification_data


def get_verifications_for_student(student_id):
    """Get all verifications for a student"""
    VerificationQuery = Query()
    return verification_status_table.search(VerificationQuery.student_id == student_id)


def get_verifications_by_verifier(verifier_id):
    """Get all verifications done by a verifier"""
    VerificationQuery = Query()
    return verification_status_table.search(VerificationQuery.verifier_id == verifier_id)


def update_verification_status(verification_id, status, details=None):
    """Update verification status"""
    VerificationQuery = Query()
    update_data = {
        'status': status,
        'updated_at': datetime.now().isoformat()
    }
    if details:
        update_data['details'] = details
    verification_status_table.update(update_data, VerificationQuery.id == verification_id)

# --- Audit Logging Functions ---

def log_audit(action, user_id, user_type, target_type=None, target_id=None, 
              details=None, ip_address=None):
    """Log an audit event"""
    audit_data = {
        'id': str(uuid.uuid4()),
        'action': action,
        'user_id': user_id,
        'user_type': user_type,
        'target_type': target_type,
        'target_id': target_id,
        'details': details,
        'ip_address': ip_address,
        'timestamp': datetime.now().isoformat()
    }
    audit_logs_table.insert(audit_data)
    return audit_data


def get_audit_logs_for_user(user_id):
    """Get audit logs for a user"""
    AuditQuery = Query()
    return audit_logs_table.search(AuditQuery.user_id == user_id)