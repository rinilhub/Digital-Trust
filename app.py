from flask import Flask, render_template, request, redirect, url_for, flash, session, send_from_directory, make_response, send_file
import os
import uuid
from ai.predict import predict_fake
from blockchain.ledger import BlockchainLedger
from blockchain.hash_utils import calculate_file_hash
from qr.generate_qr import generate_verification_qr
from qr.read_qr import read_verification_qr
from mfa.otp import generate_otp, verify_otp
import database
from functools import wraps
from werkzeug.security import check_password_hash
from datetime import datetime
import io
import time

app = Flask(__name__)
app.secret_key = 'digital-trust-secret-key-123'
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['QR_FOLDER'] = os.path.join('static', 'qrcodes')

# Initialize Ledger
ledger = BlockchainLedger()
database.init_db()

# Ensure directories exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['QR_FOLDER'], exist_ok=True)

# Auth Decorators
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'admin':
            flash('Admin access required.', 'error')
            return redirect(url_for('user_dashboard'))
        return f(*args, **kwargs)
    return decorated_function

def moderator_required(f):
    """Allows both admin and moderator roles."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') not in ('admin', 'moderator'):
            flash('Moderator or Admin access required.', 'error')
            return redirect(url_for('user_dashboard'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = database.get_user(username)
        
        if user and check_password_hash(user['password_hash'], password):
            # Check approval status
            user_status = user['status'] if 'status' in user.keys() else 'approved'
            if user_status == 'pending':
                flash('Your account is awaiting admin approval. Please check back later.', 'warning')
                return redirect(url_for('pending_approval'))
            elif user_status == 'rejected':
                flash('Your account registration has been rejected. Please contact the administrator.', 'error')
                return redirect(url_for('login'))
            
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            database.log_activity(user['id'], 'LOGIN', f"User {username} logged in")
            flash(f'Welcome back, {username}!', 'success')
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif user['role'] == 'moderator':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('user_dashboard'))
        else:
            flash('Invalid username or password.', 'error')
            
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        full_name = request.form['full_name']
        email = request.form['email']
        phone = request.form['phone']
        password = request.form['password']
        confirm = request.form['confirm_password']
        
        if password != confirm:
            flash('Passwords do not match.', 'error')
            return redirect(url_for('register'))
        
        # Email Validation
        if not database.validate_email(email):
            flash('Invalid email address. Please enter a valid email (e.g., user@gmail.com).', 'error')
            return redirect(url_for('register'))
        
        # Phone Validation
        if not database.validate_phone(phone):
            flash('Invalid phone number. Must be 10-15 digits, optionally starting with +.', 'error')
            return redirect(url_for('register'))
            
        # Password Validation
        if len(password) < 8:
            flash('Security breach: Password must be at least 8 characters for ledger integrity.', 'error')
            return redirect(url_for('register'))
        
        if not password.isalnum():
            flash('Access denied: Password must be alphanumeric only.', 'error')
            return redirect(url_for('register'))
            
        if password.isalpha() or password.isdigit():
            flash('Protocol error: Password must be a combination of letters and numbers.', 'error')
            return redirect(url_for('register'))
            
        if database.add_user(username, password, full_name, email, phone):
            flash('Registration submitted successfully! Your account is pending admin approval.', 'info')
            return redirect(url_for('pending_approval'))
        else:
            flash('Username already exists.', 'error')
            
    return render_template('register.html')

@app.route('/pending-approval')
def pending_approval():
    return render_template('pending_approval.html')

@app.route('/logout')
def logout():
    if 'user_id' in session:
        database.log_activity(session['user_id'], 'LOGOUT', f"User {session['username']} logged out")
    session.clear()
    flash('Logged out successfully.', 'success')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def user_dashboard():
    user = database.get_user(session['username'])
    activities = database.get_user_activities(session['user_id'])
    
    # Calculate stats
    uploads = sum(1 for a in activities if a['action'] == 'UPLOAD')
    verifies = sum(1 for a in activities if 'VERIFY' in a['action'])
    
    return render_template('user_dashboard.html', 
                          user=user, 
                          activities=activities,
                          stats={'total_uploads': uploads, 'total_verifies': verifies},
                          show_tutorial=user['show_tutorial'])

@app.route('/complete_tutorial')
@login_required
def complete_tutorial():
    database.update_tutorial_seen(session['user_id'])
    return redirect(url_for('user_dashboard'))

@app.route('/admin')
@moderator_required
def admin_dashboard():
    users = database.get_all_users()
    activities = database.get_all_activities()
    analytics = database.get_analytics_summary()
    pending_users = database.get_pending_users()
    return render_template('admin_dashboard.html', 
                          users=users, 
                          activities=activities,
                          analytics=analytics,
                          pending_users=pending_users)

@app.route('/admin/approve/<int:user_id>')
@moderator_required
def approve_user(user_id):
    database.approve_user(user_id)
    user = database.get_user_by_id(user_id)
    username = user['username'] if user else 'Unknown'
    database.log_activity(session['user_id'], 'USER_APPROVED', f"Approved user: {username}")
    flash(f'User {username} has been approved.', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/reject/<int:user_id>')
@moderator_required
def reject_user(user_id):
    database.reject_user(user_id)
    user = database.get_user_by_id(user_id)
    username = user['username'] if user else 'Unknown'
    database.log_activity(session['user_id'], 'USER_REJECTED', f"Rejected user: {username}")
    flash(f'User {username} has been rejected.', 'warning')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/promote/<int:user_id>/<string:target_role>')
@admin_required
def promote_user(user_id, target_role='admin'):
    if target_role not in ('admin', 'moderator'):
        flash('Invalid role specified.', 'error')
        return redirect(url_for('admin_dashboard'))
    database.update_user_role(user_id, target_role)
    user = database.get_user_by_id(user_id)
    username = user['username'] if user else 'Unknown'
    database.log_activity(session['user_id'], 'USER_PROMOTED', f"Promoted {username} to {target_role}")
    flash(f'User promoted to {target_role.capitalize()}.', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/demote/<int:user_id>')
@admin_required
def demote_user(user_id):
    if user_id == session.get('user_id'):
        flash('Cannot demote yourself!', 'error')
    else:
        database.update_user_role(user_id, 'user')
        user = database.get_user_by_id(user_id)
        username = user['username'] if user else 'Unknown'
        database.log_activity(session['user_id'], 'USER_DEMOTED', f"Demoted {username} to user")
        flash('User demoted back to regular user.', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/ban/<int:user_id>')
@admin_required
def ban_user(user_id):
    if user_id == session.get('user_id'):
        flash('Cannot ban yourself!', 'error')
    else:
        database.delete_user(user_id)
        flash('User account revoked and all records purged.', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/export-ledger')
@admin_required
def export_ledger():
    from fpdf import FPDF
    
    chain = ledger.chain
    
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()
    
    # Title
    pdf.set_font('Helvetica', 'B', 20)
    pdf.set_text_color(30, 30, 60)
    pdf.cell(0, 15, 'Digital Trust - Blockchain Ledger Report', new_x="LMARGIN", new_y="NEXT", align='C')
    
    # Subtitle with date
    pdf.set_font('Helvetica', '', 10)
    pdf.set_text_color(100, 100, 120)
    pdf.cell(0, 8, f'Generated on {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}', new_x="LMARGIN", new_y="NEXT", align='C')
    pdf.cell(0, 6, f'Total Blocks: {len(chain)}', new_x="LMARGIN", new_y="NEXT", align='C')
    pdf.ln(10)
    
    # Summary stats
    pdf.set_font('Helvetica', 'B', 12)
    pdf.set_fill_color(240, 240, 250)
    pdf.set_text_color(30, 30, 60)
    pdf.cell(0, 10, '  Ledger Summary', new_x="LMARGIN", new_y="NEXT", fill=True)
    pdf.ln(3)
    
    total_docs = sum(1 for b in chain if isinstance(b.get('data'), dict))
    pdf.set_font('Helvetica', '', 10)
    pdf.set_text_color(60, 60, 80)
    pdf.cell(0, 7, f'  Total Document Records: {total_docs}', new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 7, f'  Chain Length: {len(chain)} blocks', new_x="LMARGIN", new_y="NEXT")
    
    is_valid, msg = ledger.verify_integrity()
    integrity_status = 'VERIFIED' if is_valid else f'COMPROMISED - {msg}'
    pdf.cell(0, 7, f'  Chain Integrity: {integrity_status}', new_x="LMARGIN", new_y="NEXT")
    pdf.ln(8)
    
    # Table header
    pdf.set_font('Helvetica', 'B', 9)
    pdf.set_fill_color(30, 30, 60)
    pdf.set_text_color(255, 255, 255)
    col_widths = [15, 35, 30, 50, 60]
    headers = ['#', 'Timestamp', 'Doc ID', 'Image Hash', 'Block Hash']
    for i, header in enumerate(headers):
        pdf.cell(col_widths[i], 9, header, border=1, fill=True, align='C')
    pdf.ln()
    
    # Table rows
    pdf.set_font('Helvetica', '', 7)
    pdf.set_text_color(40, 40, 60)
    
    for block in chain:
        fill = block['index'] % 2 == 0
        if fill:
            pdf.set_fill_color(248, 248, 255)
        else:
            pdf.set_fill_color(255, 255, 255)
        
        # Format timestamp
        ts = block.get('timestamp', 0)
        try:
            time_str = datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M')
        except:
            time_str = str(ts)[:16]
        
        # Get doc_id and image_hash from data
        data = block.get('data', {})
        if isinstance(data, dict):
            doc_id = data.get('doc_id', '-')
            img_hash = data.get('image_hash', '-')[:20] + '...' if data.get('image_hash') else '-'
        else:
            doc_id = '-'
            img_hash = str(data)[:20] if data else '-'
        
        block_hash = block.get('hash', '')[:24] + '...'
        
        pdf.cell(col_widths[0], 8, str(block['index']), border=1, fill=fill, align='C')
        pdf.cell(col_widths[1], 8, time_str, border=1, fill=fill, align='C')
        pdf.cell(col_widths[2], 8, doc_id, border=1, fill=fill, align='C')
        pdf.cell(col_widths[3], 8, img_hash, border=1, fill=fill, align='C')
        pdf.cell(col_widths[4], 8, block_hash, border=1, fill=fill, align='C')
        pdf.ln()
    
    pdf.ln(10)
    pdf.set_font('Helvetica', 'I', 8)
    pdf.set_text_color(150, 150, 160)
    pdf.cell(0, 6, 'This report was generated by Digital Trust Authority. Ledger data is immutable and cryptographically secured.', new_x="LMARGIN", new_y="NEXT", align='C')
    
    # Output PDF
    return send_file(
        io.BytesIO(pdf.output()),
        mimetype='application/pdf',
        as_attachment=True,
        download_name='blockchain_ledger_report.pdf'
    )

@app.route('/vault')
@login_required
def user_vault():
    docs = database.get_user_documents(session['user_id'])
    enhanced_docs = []
    for doc in docs:
        d = dict(doc)
        ledger_record = ledger.get_record_by_doc_id(d['doc_id'])
        if ledger_record:
            d['filename'] = ledger_record['filename']
        enhanced_docs.append(d)
    return render_template('vault.html', documents=enhanced_docs)

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/verify/<string:doc_id>')
def public_verify(doc_id):
    flash(f"Ready to verify asset: {doc_id}. Please upload the source document and trust seal.", "success")
    return render_template('verify.html', prefill_doc_id=doc_id)

@app.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file part', 'error')
            return redirect(request.url)
        
        file = request.files['file']
        if file.filename == '':
            flash('No selected file', 'error')
            return redirect(request.url)

        # Save uploaded image
        filename = f"{uuid.uuid4()}_{file.filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        # 1. Run AI Fake Detection
        ai_result = predict_fake(filepath)
        
        if 'error' in ai_result:
            database.log_activity(session['user_id'], 'UPLOAD_ERROR', f"AI Error: {ai_result['error']}")
            return render_template('upload_result.html', 
                                 result={'status': 'ERROR', 
                                         'reason': f"AI Module Error: {ai_result['error']}"})

        if ai_result.get('status') == 'FAKE':
            database.log_activity(session['user_id'], 'UPLOAD_REJECTED', "AI detected fake image", doc_id=None)
            return render_template('upload_result.html', 
                                 result={'status': 'REJECTED', 
                                         'reason': 'AI detected fake/GAN-generated texture.',
                                         'details': ai_result})

        # 2. Add to Ledger if REAL
        img_hash = calculate_file_hash(filepath)
        doc_id = str(uuid.uuid4())[:8].upper()
        
        record_data = {
            'doc_id': doc_id,
            'image_hash': img_hash,
            'filename': filename,
            'timestamp': os.path.getmtime(filepath)
        }
        
        block = ledger.add_record(record_data)
        
        # 3. Generate QR Code
        qr_filename = f"qr_{doc_id}.png"
        qr_path = os.path.join(app.config['QR_FOLDER'], qr_filename)
        generate_verification_qr(doc_id, img_hash, block['hash'], "DigitalTrust Authority", qr_path)

        database.log_activity(session['user_id'], 'UPLOAD', f"Registered document: {filename}", doc_id=doc_id)

        return render_template('upload_result.html', 
                             result={'status': 'SUCCESS', 
                                     'doc_id': doc_id,
                                     'tx_id': block['hash'],
                                     'qr_url': url_for('static', filename=f'qrcodes/{qr_filename}'),
                                     'ai_confidence': ai_result['confidence'],
                                     'details': ai_result})

    return render_template('upload_form.html')

@app.route('/verify', methods=['GET', 'POST'])
@login_required
def verify():
    user_id = session.get('user_id')
    
    if request.method == 'POST':
        # Stage 1: File Upload and QR Scan
        if 'image' in request.files and 'qr_code' in request.files:
            img_file = request.files['image']
            qr_file = request.files['qr_code']
            
            if img_file.filename == '' or qr_file.filename == '':
                flash('Please upload both image and QR code', 'error')
                return redirect(request.url)

            # Save temp files for verification
            img_path = os.path.join(app.config['UPLOAD_FOLDER'], f"verify_{uuid.uuid4()}_{img_file.filename}")
            qr_path = os.path.join(app.config['UPLOAD_FOLDER'], f"qr_{uuid.uuid4()}_{qr_file.filename}")
            img_file.save(img_path)
            qr_file.save(qr_path)

            # 1. Extract QR Data
            qr_data = read_verification_qr(qr_path)
            if not qr_data:
                if user_id: database.log_activity(user_id, 'VERIFY_FAIL', 'Invalid/Non-Trust QR')
                return render_template('verify.html', status='TAMPERED', reason='Invalid or Non-Trust QR Code.')

            # 2. Recompute Image Hash and Compare
            current_hash = calculate_file_hash(img_path)
            if current_hash != qr_data['img_hash']:
                if user_id: database.log_activity(user_id, 'VERIFY_FAIL', f'Hash mismatch for {qr_data["doc_id"]}', doc_id=qr_data['doc_id'])
                return render_template('verify.html', status='TAMPERED', reason='Image hash mismatch. Document modified after issuance.')

            # 3. Verify Blockchain Integrity
            is_valid, msg = ledger.verify_integrity()
            ledger_record = ledger.get_record_by_hash(qr_data['img_hash'])
            
            if not is_valid:
                if user_id: database.log_activity(user_id, 'VERIFY_FAIL', 'Ledger integrity compromised')
                return render_template('verify.html', status='TAMPERED', reason=f'Ledger Integrity Compromised: {msg}')
            
            if not ledger_record:
                if user_id: database.log_activity(user_id, 'VERIFY_OFFLINE', f'Offline verify for {qr_data["doc_id"]}', doc_id=qr_data['doc_id'])
                return render_template('verify.html', status='OFFLINE_VERIFIED', reason='Hash matched but record not in local ledger. (Offline Verification)', doc_id=qr_data['doc_id'])

            # 4. Re-run AI Fake Detection (Double security)
            ai_result = predict_fake(img_path)
            if 'error' in ai_result:
                 return render_template('verify.html', status='ERROR', reason=f"AI Module Error: {ai_result['error']}")
            
            if ai_result.get('status') == 'FAKE':
                if user_id: database.log_activity(user_id, 'VERIFY_FAIL', f'AI flagged image {qr_data["doc_id"]}', doc_id=qr_data['doc_id'])
                return render_template('verify.html', status='FAKE_IMAGE', reason='Deep learning detected adversarial manipulation.')

            # 5. Trigger OTP
            session_id = str(uuid.uuid4())
            otp = generate_otp(session_id)
            session['verify_session'] = {
                'session_id': session_id,
                'doc_id': qr_data['doc_id'],
                'data': qr_data
            }
            
            return render_template('verify.html', stage='OTP', doc_id=qr_data['doc_id'], otp=otp)

        # Stage 2: OTP Verification
        elif 'otp' in request.form:
            user_otp = request.form['otp']
            verify_session = session.get('verify_session')
            
            if not verify_session:
                flash('Session expired', 'error')
                return redirect(url_for('verify'))

            if verify_otp(verify_session['session_id'], user_otp):
                doc_id = verify_session['doc_id']
                if user_id: database.log_activity(user_id, 'VERIFY_SUCCESS', f'Successfully verified {doc_id}', doc_id=doc_id)
                del session['verify_session']
                return render_template('verify.html', status='VERIFIED', doc_id=doc_id)
            else:
                if user_id: database.log_activity(user_id, 'VERIFY_FAIL', f'Invalid OTP for {verify_session["doc_id"]}', doc_id=verify_session["doc_id"])
                return render_template('verify.html', status='INVALID_OTP', reason='The provided Multi-Factor OTP is incorrect.')

    return render_template('verify.html')

if __name__ == '__main__':
    app.run(debug=True, port=5000)
