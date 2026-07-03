from flask import Flask, render_template, request, jsonify, send_file
import os
from werkzeug.utils import secure_filename
from twilio.rest import Client
import uuid
from io import BytesIO
import base64

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Twilio config - replace with your credentials
TWILIO_ACCOUNT_SID = os.environ.get('TWILIO_ACCOUNT_SID', 'your_account_sid')
TWILIO_AUTH_TOKEN = os.environ.get('TWILIO_AUTH_TOKEN', 'your_auth_token')
TWILIO_WHATSAPP_FROM = os.environ.get('TWILIO_WHATSAPP_FROM', 'whatsapp:+14155238886')  # Twilio sandbox number

participants = []
qr_code_path = None

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/add_participant', methods=['POST'])
def add_participant():
    global participants
    data = request.json
    participants.append({
        'id': str(uuid.uuid4()),
        'name': data.get('name'),
        'phone': data.get('phone'),
        'amount': float(data.get('amount', 0))
    })
    return jsonify({'success': True, 'participants': participants})

@app.route('/remove_participant/<participant_id>', methods=['DELETE'])
def remove_participant(participant_id):
    global participants
    participants = [p for p in participants if p['id'] != participant_id]
    return jsonify({'success': True, 'participants': participants})

@app.route('/upload_qr', methods=['POST'])
def upload_qr():
    global qr_code_path
    if 'qr' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['qr']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    filename = secure_filename(file.filename)
    unique_filename = f"{uuid.uuid4()}_{filename}"
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
    file.save(filepath)
    qr_code_path = filepath
    return jsonify({'success': True, 'qr_path': f'/static/uploads/{unique_filename}'})

@app.route('/send_whatsapp', methods=['POST'])
def send_whatsapp():
    global participants, qr_code_path
    
    if not qr_code_path or not os.path.exists(qr_code_path):
        return jsonify({'error': 'Please upload QR code first'}), 400
    
    if not participants:
        return jsonify({'error': 'No participants added'}), 400
    
    if TWILIO_ACCOUNT_SID == 'your_account_sid':
        return jsonify({'error': 'Twilio credentials not configured. Please set environment variables.'}), 400
    
    try:
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        sent_count = 0
        
        for p in participants:
            message_body = f"""Hello {p['name']}! 👋

Trip Split Payment

Amount to pay: ₹{p['amount']:.2f}

Please scan the attached QR code to pay.

Thank you!"""
            
            # Send WhatsApp message with media
            message = client.messages.create(
                body=message_body,
                from_=TWILIO_WHATSAPP_FROM,
                to=f'whatsapp:+{p["phone"]}',
                media_url=[f'https://your-vercel-app.vercel.app{ qr_code_path.replace("static", "") }']  # Will be updated for prod
            )
            sent_count += 1
        
        return jsonify({
            'success': True, 
            'message': f'Successfully sent to {sent_count} participants!',
            'sent_count': sent_count
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/reset', methods=['POST'])
def reset():
    global participants, qr_code_path
    participants = []
    qr_code_path = None
    return jsonify({'success': True})

if __name__ == '__main__':
    app.run(debug=True, port=5000)