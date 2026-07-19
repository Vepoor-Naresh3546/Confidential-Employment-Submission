"""
Flask Routes for Secure Employment Reference System
"""
from flask import render_template, redirect, url_for, flash, request, send_file
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.utils import secure_filename
from app import app
from database import (
    create_user, authenticate_user, get_user_by_id, get_users_by_type,
    save_file_metadata, get_files_by_uploader, get_files_for_recipient, get_file_by_id,
    save_shared_secret, get_shared_secrets_for_user, get_shared_secret_by_id,
    get_shared_secret_between_users,
    create_reference_request, get_reference_requests_by_requester,
    get_reference_requests_for_target, get_reference_requests_for_student,
    update_reference_request_status, get_reference_request_by_id,
    create_verification_status, get_verifications_for_student,
    get_verifications_by_verifier, update_verification_status,
    log_audit, update_user_profile
)
from encryption import (
    generate_affine_keys, encrypt_file_content, decrypt_file_content,
    generate_shared_secret, keys_to_string, string_to_keys
)
import os
import uuid
from io import BytesIO
import base64

ALLOWED_EXTENSIONS = {'txt', 'pdf', 'doc', 'docx', 'xls', 'xlsx', 'png', 'jpg', 'jpeg'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/')
def index():
    if current_user.is_authenticated:
        if current_user.user_type == 'mnc':
            return redirect(url_for('mnc_dashboard'))
        elif current_user.user_type == 'training_institute':
            return redirect(url_for('training_dashboard'))
        elif current_user.user_type == 'student':
            return redirect(url_for('student_dashboard'))
    return render_template('index.html')


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        user_type = request.form.get('user_type')
        organization_name = request.form.get('organization_name')
        contact_person = request.form.get('contact_person')
        phone = request.form.get('phone')
        address = request.form.get('address')
        
        if password != confirm_password:
            flash('Passwords do not match', 'error')
            return render_template('signup.html')
        
        user, error = create_user(
            username=username,
            email=email,
            password=password,
            user_type=user_type,
            organization_name=organization_name,
            contact_person=contact_person,
            phone=phone,
            address=address
        )
        
        if error:
            flash(error, 'error')
            return render_template('signup.html')
        
        log_audit('signup', user.id, user.user_type, details='New user registration')
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))
    
    return render_template('signup.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user, error = authenticate_user(username, password)
        
        if error:
            flash(error, 'error')
            return render_template('login.html')
        
        login_user(user)
        log_audit('login', user.id, user.user_type, ip_address=request.remote_addr)
        
        next_page = request.args.get('next')
        if next_page:
            return redirect(next_page)
        
        return redirect(url_for('index'))
    
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    log_audit('logout', current_user.id, current_user.user_type)
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))


# ================= MNC Routes =================

@app.route('/mnc/dashboard')
@login_required
def mnc_dashboard():
    if current_user.user_type != 'mnc':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    files = get_files_by_uploader(current_user.id)
    requests = get_reference_requests_by_requester(current_user.id)
    shared_files = get_files_for_recipient(current_user.id)
    verifications = get_verifications_by_verifier(current_user.id)
    
    return render_template('mnc/dashboard.html', 
                          files=files, 
                          requests=requests,
                          shared_files=shared_files,
                          verifications=verifications)


@app.route('/mnc/reference-request', methods=['GET', 'POST'])
@login_required
def mnc_reference_request():
    if current_user.user_type != 'mnc':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        target_type = request.form.get('target_type')
        target_id = request.form.get('target_id')
        student_id = request.form.get('student_id')
        subject = request.form.get('subject')
        description = request.form.get('description')
        priority = request.form.get('priority', 'normal')
        
        request_id = str(uuid.uuid4())
        create_reference_request(
            request_id=request_id,
            requester_id=current_user.id,
            requester_type='mnc',
            target_id=target_id,
            target_type=target_type,
            student_id=student_id,
            subject=subject,
            description=description,
            priority=priority
        )
        
        log_audit('create_reference_request', current_user.id, 'mnc', 
                  target_type=target_type, target_id=target_id)
        flash('Reference request submitted successfully!', 'success')
        return redirect(url_for('mnc_reference_request'))
    
    training_institutes = get_users_by_type('training_institute')
    students = get_users_by_type('student')
    my_requests = get_reference_requests_by_requester(current_user.id)
    
    return render_template('mnc/reference_request.html',
                          training_institutes=training_institutes,
                          students=students,
                          requests=my_requests)


@app.route('/mnc/upload-documents', methods=['GET', 'POST'])
@login_required
def mnc_upload_documents():
    if current_user.user_type != 'mnc':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file selected', 'error')
            return redirect(request.url)
        
        file = request.files['file']
        if file.filename == '':
            flash('No file selected', 'error')
            return redirect(request.url)
        
        if file and allowed_file(file.filename):
            recipient_type = request.form.get('recipient_type')
            recipient_id = request.form.get('recipient_id')
            description = request.form.get('description')
            
            a, b = generate_affine_keys()
            hmac_secret = generate_shared_secret()
            
            file_content = file.read()
            encrypted_content, hmac_value = encrypt_file_content(file_content, a, b, hmac_secret)
            
            file_id = str(uuid.uuid4())
            original_filename = secure_filename(file.filename)
            encrypted_filename = f"{file_id}.enc"
            encrypted_path = os.path.join('uploads/encrypted', encrypted_filename)
            
            os.makedirs('uploads/encrypted', exist_ok=True)
            with open(encrypted_path, 'w') as f:
                f.write(encrypted_content)
            
            save_file_metadata(
                file_id=file_id,
                filename=encrypted_filename,
                original_filename=original_filename,
                uploader_id=current_user.id,
                uploader_type='mnc',
                encrypted_path=encrypted_path,
                hmac_value=hmac_value,
                affine_keys=keys_to_string(a, b),
                file_size=len(file_content),
                file_type=file.content_type,
                recipient_id=recipient_id,
                recipient_type=recipient_type,
                description=description
            )
            
            secret_id = str(uuid.uuid4())
            save_shared_secret(
                secret_id=secret_id,
                owner_id=current_user.id,
                owner_type='mnc',
                recipient_id=recipient_id,
                recipient_type=recipient_type,
                hmac_secret=hmac_secret,
                affine_keys=keys_to_string(a, b),
                description=f"Secret for file: {original_filename}"
            )
            
            log_audit('upload_file', current_user.id, 'mnc', 
                     target_type='file', target_id=file_id)
            flash('File uploaded and encrypted successfully!', 'success')
            return redirect(url_for('mnc_upload_documents'))
        else:
            flash('File type not allowed', 'error')
    
    training_institutes = get_users_by_type('training_institute')
    students = get_users_by_type('student')
    my_files = get_files_by_uploader(current_user.id)
    
    return render_template('mnc/upload_documents.html',
                          training_institutes=training_institutes,
                          students=students,
                          files=my_files)


@app.route('/mnc/download-files')
@login_required
def mnc_download_files():
    if current_user.user_type != 'mnc':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    shared_files = get_files_for_recipient(current_user.id)
    my_files = get_files_by_uploader(current_user.id)
    
    return render_template('mnc/download_files.html',
                          shared_files=shared_files,
                          my_files=my_files)


@app.route('/mnc/verification-status')
@login_required
def mnc_verification_status():
    if current_user.user_type != 'mnc':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    my_requests = get_reference_requests_by_requester(current_user.id)
    verifications = get_verifications_by_verifier(current_user.id)
    
    return render_template('mnc/verification_status.html',
                          requests=my_requests,
                          verifications=verifications)


@app.route('/mnc/manage-secrets')
@login_required
def mnc_manage_secrets():
    if current_user.user_type != 'mnc':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    secrets = get_shared_secrets_for_user(current_user.id)
    training_institutes = get_users_by_type('training_institute')
    students = get_users_by_type('student')
    
    return render_template('mnc/manage_secrets.html',
                          secrets=secrets,
                          training_institutes=training_institutes,
                          students=students)


@app.route('/mnc/create-secret', methods=['POST'])
@login_required
def mnc_create_secret():
    if current_user.user_type != 'mnc':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    recipient_type = request.form.get('recipient_type')
    recipient_id = request.form.get('recipient_id')
    description = request.form.get('description')
    
    a, b = generate_affine_keys()
    hmac_secret = generate_shared_secret()
    
    secret_id = str(uuid.uuid4())
    save_shared_secret(
        secret_id=secret_id,
        owner_id=current_user.id,
        owner_type='mnc',
        recipient_id=recipient_id,
        recipient_type=recipient_type,
        hmac_secret=hmac_secret,
        affine_keys=keys_to_string(a, b),
        description=description
    )
    
    log_audit('create_shared_secret', current_user.id, 'mnc',
             target_type=recipient_type, target_id=recipient_id)
    flash('Shared secret created successfully!', 'success')
    return redirect(url_for('mnc_manage_secrets'))


# ================= Training Institute Routes =================

@app.route('/training/dashboard')
@login_required
def training_dashboard():
    if current_user.user_type != 'training_institute':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    files = get_files_by_uploader(current_user.id)
    incoming_requests = get_reference_requests_for_target(current_user.id)
    shared_files = get_files_for_recipient(current_user.id)
    verifications = get_verifications_by_verifier(current_user.id)
    
    return render_template('training_institute/dashboard.html',
                          files=files,
                          incoming_requests=incoming_requests,
                          shared_files=shared_files,
                          verifications=verifications)


@app.route('/training/respond-requests', methods=['GET', 'POST'])
@login_required
def training_respond_requests():
    if current_user.user_type != 'training_institute':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        request_id = request.form.get('request_id')
        status = request.form.get('status')
        response = request.form.get('response')
        
        update_reference_request_status(request_id, status, response)
        log_audit('respond_reference_request', current_user.id, 'training_institute',
                 target_type='reference_request', target_id=request_id)
        flash('Response submitted successfully!', 'success')
    
    incoming_requests = get_reference_requests_for_target(current_user.id)
    
    for req in incoming_requests:
        requester = get_user_by_id(req['requester_id'])
        req['requester_name'] = requester.organization_name if requester else 'Unknown'
        if req.get('student_id'):
            student = get_user_by_id(req['student_id'])
            req['student_name'] = student.username if student else 'Unknown'
    
    return render_template('training_institute/respond_requests.html',
                          requests=incoming_requests)


@app.route('/training/upload-records', methods=['GET', 'POST'])
@login_required
def training_upload_records():
    if current_user.user_type != 'training_institute':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file selected', 'error')
            return redirect(request.url)
        
        file = request.files['file']
        if file.filename == '':
            flash('No file selected', 'error')
            return redirect(request.url)
        
        if file and allowed_file(file.filename):
            recipient_type = request.form.get('recipient_type')
            recipient_id = request.form.get('recipient_id')
            description = request.form.get('description')
            
            a, b = generate_affine_keys()
            hmac_secret = generate_shared_secret()
            
            file_content = file.read()
            encrypted_content, hmac_value = encrypt_file_content(file_content, a, b, hmac_secret)
            
            file_id = str(uuid.uuid4())
            original_filename = secure_filename(file.filename)
            encrypted_filename = f"{file_id}.enc"
            encrypted_path = os.path.join('uploads/encrypted', encrypted_filename)
            
            os.makedirs('uploads/encrypted', exist_ok=True)
            with open(encrypted_path, 'w') as f:
                f.write(encrypted_content)
            
            save_file_metadata(
                file_id=file_id,
                filename=encrypted_filename,
                original_filename=original_filename,
                uploader_id=current_user.id,
                uploader_type='training_institute',
                encrypted_path=encrypted_path,
                hmac_value=hmac_value,
                affine_keys=keys_to_string(a, b),
                file_size=len(file_content),
                file_type=file.content_type,
                recipient_id=recipient_id,
                recipient_type=recipient_type,
                description=description
            )
            
            secret_id = str(uuid.uuid4())
            save_shared_secret(
                secret_id=secret_id,
                owner_id=current_user.id,
                owner_type='training_institute',
                recipient_id=recipient_id,
                recipient_type=recipient_type,
                hmac_secret=hmac_secret,
                affine_keys=keys_to_string(a, b),
                description=f"Secret for file: {original_filename}"
            )
            
            log_audit('upload_file', current_user.id, 'training_institute',
                     target_type='file', target_id=file_id)
            flash('Student record uploaded and encrypted successfully!', 'success')
            return redirect(url_for('training_upload_records'))
        else:
            flash('File type not allowed', 'error')
    
    mncs = get_users_by_type('mnc')
    students = get_users_by_type('student')
    my_files = get_files_by_uploader(current_user.id)
    
    return render_template('training_institute/upload_records.html',
                          mncs=mncs,
                          students=students,
                          files=my_files)


@app.route('/training/download-requests')
@login_required
def training_download_requests():
    if current_user.user_type != 'training_institute':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    shared_files = get_files_for_recipient(current_user.id)
    my_files = get_files_by_uploader(current_user.id)
    
    return render_template('training_institute/download_requests.html',
                          shared_files=shared_files,
                          my_files=my_files)


@app.route('/training/certificate-verification', methods=['GET', 'POST'])
@login_required
def training_certificate_verification():
    if current_user.user_type != 'training_institute':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        student_id = request.form.get('student_id')
        verification_type = request.form.get('verification_type')
        status = request.form.get('status')
        details = request.form.get('details')
        
        verification_id = str(uuid.uuid4())
        create_verification_status(
            verification_id=verification_id,
            student_id=student_id,
            verifier_id=current_user.id,
            verifier_type='training_institute',
            verification_type=verification_type,
            status=status,
            details=details
        )
        
        log_audit('create_verification', current_user.id, 'training_institute',
                 target_type='student', target_id=student_id)
        flash('Verification record created successfully!', 'success')
    
    students = get_users_by_type('student')
    verifications = get_verifications_by_verifier(current_user.id)
    
    return render_template('training_institute/certificate_verification.html',
                          students=students,
                          verifications=verifications)


@app.route('/training/manage-secrets')
@login_required
def training_manage_secrets():
    if current_user.user_type != 'training_institute':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    secrets = get_shared_secrets_for_user(current_user.id)
    mncs = get_users_by_type('mnc')
    students = get_users_by_type('student')
    
    return render_template('training_institute/manage_secrets.html',
                          secrets=secrets,
                          mncs=mncs,
                          students=students)


@app.route('/training/create-secret', methods=['POST'])
@login_required
def training_create_secret():
    if current_user.user_type != 'training_institute':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    recipient_type = request.form.get('recipient_type')
    recipient_id = request.form.get('recipient_id')
    description = request.form.get('description')
    
    a, b = generate_affine_keys()
    hmac_secret = generate_shared_secret()
    
    secret_id = str(uuid.uuid4())
    save_shared_secret(
        secret_id=secret_id,
        owner_id=current_user.id,
        owner_type='training_institute',
        recipient_id=recipient_id,
        recipient_type=recipient_type,
        hmac_secret=hmac_secret,
        affine_keys=keys_to_string(a, b),
        description=description
    )
    
    log_audit('create_shared_secret', current_user.id, 'training_institute',
             target_type=recipient_type, target_id=recipient_id)
    flash('Shared secret created successfully!', 'success')
    return redirect(url_for('training_manage_secrets'))


# ================= Student Routes =================

@app.route('/student/dashboard')
@login_required
def student_dashboard():
    if current_user.user_type != 'student':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    my_files = get_files_by_uploader(current_user.id)
    shared_files = get_files_for_recipient(current_user.id)
    my_requests = get_reference_requests_for_student(current_user.id)
    verifications = get_verifications_for_student(current_user.id)
    
    return render_template('student/dashboard.html',
                          files=my_files,
                          shared_files=shared_files,
                          requests=my_requests,
                          verifications=verifications)


@app.route('/student/view-requests')
@login_required
def student_view_requests():
    if current_user.user_type != 'student':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    my_requests = get_reference_requests_for_student(current_user.id)
    
    for req in my_requests:
        requester = get_user_by_id(req['requester_id'])
        req['requester_name'] = requester.organization_name if requester else 'Unknown'
        target = get_user_by_id(req['target_id'])
        req['target_name'] = target.organization_name if target else 'Unknown'
    
    return render_template('student/view_requests.html',
                          requests=my_requests)


@app.route('/student/submit-documents', methods=['GET', 'POST'])
@login_required
def student_submit_documents():
    if current_user.user_type != 'student':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file selected', 'error')
            return redirect(request.url)
        
        file = request.files['file']
        if file.filename == '':
            flash('No file selected', 'error')
            return redirect(request.url)
        
        if file and allowed_file(file.filename):
            recipient_type = request.form.get('recipient_type')
            recipient_id = request.form.get('recipient_id')
            description = request.form.get('description')
            
            a, b = generate_affine_keys()
            hmac_secret = generate_shared_secret()
            
            file_content = file.read()
            encrypted_content, hmac_value = encrypt_file_content(file_content, a, b, hmac_secret)
            
            file_id = str(uuid.uuid4())
            original_filename = secure_filename(file.filename)
            encrypted_filename = f"{file_id}.enc"
            encrypted_path = os.path.join('uploads/encrypted', encrypted_filename)
            
            os.makedirs('uploads/encrypted', exist_ok=True)
            with open(encrypted_path, 'w') as f:
                f.write(encrypted_content)
            
            save_file_metadata(
                file_id=file_id,
                filename=encrypted_filename,
                original_filename=original_filename,
                uploader_id=current_user.id,
                uploader_type='student',
                encrypted_path=encrypted_path,
                hmac_value=hmac_value,
                affine_keys=keys_to_string(a, b),
                file_size=len(file_content),
                file_type=file.content_type,
                recipient_id=recipient_id,
                recipient_type=recipient_type,
                description=description
            )
            
            secret_id = str(uuid.uuid4())
            save_shared_secret(
                secret_id=secret_id,
                owner_id=current_user.id,
                owner_type='student',
                recipient_id=recipient_id,
                recipient_type=recipient_type,
                hmac_secret=hmac_secret,
                affine_keys=keys_to_string(a, b),
                description=f"Secret for file: {original_filename}"
            )
            
            log_audit('upload_file', current_user.id, 'student',
                     target_type='file', target_id=file_id)
            flash('Document submitted and encrypted successfully!', 'success')
            return redirect(url_for('student_submit_documents'))
        else:
            flash('File type not allowed', 'error')
    
    mncs = get_users_by_type('mnc')
    training_institutes = get_users_by_type('training_institute')
    my_files = get_files_by_uploader(current_user.id)
    
    return render_template('student/submit_documents.html',
                          mncs=mncs,
                          training_institutes=training_institutes,
                          files=my_files)


@app.route('/student/download-encrypted')
@login_required
def student_download_encrypted():
    if current_user.user_type != 'student':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    shared_files = get_files_for_recipient(current_user.id)
    my_files = get_files_by_uploader(current_user.id)
    
    return render_template('student/download_encrypted.html',
                          shared_files=shared_files,
                          my_files=my_files)


@app.route('/student/verification-status')
@login_required
def student_verification_status():
    if current_user.user_type != 'student':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    verifications = get_verifications_for_student(current_user.id)
    
    for v in verifications:
        verifier = get_user_by_id(v['verifier_id'])
        v['verifier_name'] = verifier.organization_name if verifier else 'Unknown'
    
    return render_template('student/verification_status.html',
                          verifications=verifications)


@app.route('/student/profile', methods=['GET', 'POST'])
@login_required
def student_profile():
    if current_user.user_type != 'student':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        organization_name = request.form.get('organization_name')
        contact_person = request.form.get('contact_person')
        phone = request.form.get('phone')
        address = request.form.get('address')
        
        update_user_profile(
            current_user.id,
            organization_name=organization_name,
            contact_person=contact_person,
            phone=phone,
            address=address
        )
        
        log_audit('update_profile', current_user.id, 'student')
        flash('Profile updated successfully!', 'success')
    
    secrets = get_shared_secrets_for_user(current_user.id)
    
    return render_template('student/profile.html',
                          secrets=secrets)


# ================= File Download Routes =================

@app.route('/download/encrypted/<file_id>')
@login_required
def download_encrypted_file(file_id):
    file_data = get_file_by_id(file_id)
    if not file_data:
        flash('File not found', 'error')
        return redirect(url_for('index'))
    
    if (file_data['uploader_id'] != current_user.id and 
        file_data.get('recipient_id') != current_user.id):
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    encrypted_path = file_data['encrypted_path']
    if not os.path.exists(encrypted_path):
        flash('File not found on server', 'error')
        return redirect(url_for('index'))
    
    with open(encrypted_path, 'r') as f:
        encrypted_content = f.read()
    
    log_audit('download_encrypted', current_user.id, current_user.user_type,
             target_type='file', target_id=file_id)
    
    return send_file(
        BytesIO(encrypted_content.encode()),
        download_name=f"encrypted_{file_data['original_filename']}.enc",
        as_attachment=True
    )


@app.route('/download/decrypted/<file_id>')
@login_required
def download_decrypted_file(file_id):
    if current_user.user_type == 'student':
        flash('Students can only download encrypted files', 'error')
        return redirect(url_for('student_download_encrypted'))
    
    file_data = get_file_by_id(file_id)
    if not file_data:
        flash('File not found', 'error')
        return redirect(url_for('index'))
    
    if (file_data['uploader_id'] != current_user.id and 
        file_data.get('recipient_id') != current_user.id):
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    encrypted_path = file_data['encrypted_path']
    if not os.path.exists(encrypted_path):
        flash('File not found on server', 'error')
        return redirect(url_for('index'))
    
    with open(encrypted_path, 'r') as f:
        encrypted_content = f.read()
    
    try:
        a, b = string_to_keys(file_data['affine_keys'])
        
        secret = get_shared_secret_between_users(
            file_data['uploader_id'],
            current_user.id if current_user.id != file_data['uploader_id'] else file_data.get('recipient_id', current_user.id)
        )
        
        if secret:
            hmac_secret = secret['hmac_secret']
        else:
            flash('No shared secret found for decryption', 'error')
            return redirect(url_for('index'))
        
        decrypted_content = decrypt_file_content(
            encrypted_content, a, b, hmac_secret, file_data['hmac_value']
        )
        
        log_audit('download_decrypted', current_user.id, current_user.user_type,
                 target_type='file', target_id=file_id)
        
        return send_file(
            BytesIO(decrypted_content),
            download_name=file_data['original_filename'],
            as_attachment=True
        )
    except ValueError as e:
        flash(f'Decryption failed: {str(e)}', 'error')
        return redirect(url_for('index'))
    except Exception as e:
        flash(f'Error during decryption: {str(e)}', 'error')
        return redirect(url_for('index'))


@app.route('/view-secret/<secret_id>')
@login_required
def view_secret(secret_id):
    secret = get_shared_secret_by_id(secret_id)
    if not secret:
        flash('Secret not found', 'error')
        return redirect(url_for('index'))
    
    if secret['owner_id'] != current_user.id and secret['recipient_id'] != current_user.id:
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    owner = get_user_by_id(secret['owner_id'])
    recipient = get_user_by_id(secret['recipient_id'])
    
    return render_template('view_secret.html',
                          secret=secret,
                          owner=owner,
                          recipient=recipient)
