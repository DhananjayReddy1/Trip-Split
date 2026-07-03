from flask import Flask, render_template, request, jsonify, session
import os
from werkzeug.utils import secure_filename
from twilio.rest import Client
import uuid
import base64
import tempfile

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'trip-split-secret-key-2025')

# Vercel environment
VERCEL_URL = os.environ.get('VERCEL_URL', 'https://trip-split-five-smoky.vercel.app')

# Twilio credentials
TWILIO_ACCOUNT_SID = os.environ.get('TWILIO_ACCOUNT_SID')
TWILIO_AUTH_TOKEN = os.environ.get('TWILIO_AUTH_TOKEN')
TWILIO_WHATSAPP_FROM = os.environ.get('TWILIO_WHATSAPP_FROM', 'whatsapp:+14155238886')

# In-memory storage (works better on Vercel)
participants_store = {}
qr_store = {}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/add_participant', methods=['POST'])
def add_participant():
    session_id = session.get('session_id', str(uuid.uuid4()))
    session['session_id'] = session_id
    
    if session_id not in participants_store:
        participants_store[session_id] = []
    
    data = request.json
    new_participant = {
        'id': str(uuid.uuid4()),
        'name': data.get('name'),
        'phone': data.get('phone'),
        'amount': float(data.get('amount', 0))
    }
    participants_store[session_id].append(new_participant)
    
    return jsonify({'success': True, 'participants': participants_store[session_id]})

@app.route('/remove_participant/<participant_id>', methods=['DELETE'])
def remove_participant(participant_id):
    session_id = session.get('session_id')
    if session_id and session_id in participants_store:
        participants_store[session_id] = [
            p for p in participants_store[session_id] 
            if p['id'] != participant_id
        ]
        return jsonify({'success': True, 'participants': participants_store[session_id]})
    return jsonify({'success': True, 'participants': []})

@app.route('/upload_qr', methods=['POST'])
def upload_qr():
    if 'qr' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['qr']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    # Convert to base64 for storage
    file_data = file.read()
    base64_data = base64.b64encode(file_data).decode('utf-8')
    
    session_id = session.get('session_id', str(uuid.uuid4()))
    session['session_id'] = session_id
    qr_store[session_id] = {
        'data': base64_data,
        'filename': secure_filename(file.filename)
    }
    
    return jsonify({
        'success': True, 
        'qr_path': f'data:image/png;base64,{base64_data}'
    })

@app.route('/send_whatsapp', methods=['POST'])
def send_whatsapp():
    session_id = session.get('session_id')
    
    if not session_id or session_id not in qr_store:
        return jsonify({'error': 'Please upload QR code first'}), 400
    
    participants = participants_store.get(session_id, [])
    
    if not participants:
        return jsonify({'error': 'No participants added'}), 400
    
    if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN:
        return jsonify({'error': 'Twilio credentials not configured in Vercel'}), 400
    
    try:
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        sent_count = 0
        
        qr_data = qr_store[session_id]
        
        for p in participants:
            message_body = f"""Hello {p['name']}! 👋

Trip Split Payment

Amount to pay: ₹{p['amount']:.2f}

Please scan the attached QR code to pay.

Thank you!"""
            
            # Send message with media (Twilio can handle base64 data URLs)
            message = client.messages.create(
                body=message_body,
                from_=TWILIO_WHATSAPP_FROM,
                to=f'whatsapp:+{p["phone"]}',
                media_url=[f'data:image/png;base64,{qr_data["data"]}']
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
    session_id = session.get('session_id')
    if session_id:
        if session_id in participants_store:
            del participants_store[session_id]
        if session_id in qr_store:
            del qr_store[session_id]
    session.clear()
    return jsonify({'success': True})

if __name__ == '__main__':
    app.run(debug=True, port=5000)