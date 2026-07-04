from flask import Flask, render_template, request, jsonify, session
import os
from twilio.rest import Client
import uuid

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'trip-split-secret-key-2025')

# Load Twilio credentials
TWILIO_ACCOUNT_SID = os.environ.get('TWILIO_ACCOUNT_SID')
TWILIO_AUTH_TOKEN = os.environ.get('TWILIO_AUTH_TOKEN')
TWILIO_WHATSAPP_FROM = os.environ.get('TWILIO_WHATSAPP_FROM', 'whatsapp:+14155238886')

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
    participants_store[session_id].append({
        'id': str(uuid.uuid4()),
        'name': data.get('name'),
        'phone': data.get('phone'),
        'amount': float(data.get('amount', 0))
    })
    return jsonify({'success': True, 'participants': participants_store[session_id]})

@app.route('/remove_participant/<participant_id>', methods=['DELETE'])
def remove_participant(participant_id):
    session_id = session.get('session_id')
    if session_id and session_id in participants_store:
        participants_store[session_id] = [p for p in participants_store[session_id] if p['id'] != participant_id]
    return jsonify({'success': True, 'participants': participants_store.get(session_id, [])})

@app.route('/upload_qr', methods=['POST'])
def upload_qr():
    if 'qr' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['qr']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    session_id = session.get('session_id', str(uuid.uuid4()))
    session['session_id'] = session_id
    
    import base64
    qr_data = file.read()
    qr_store[session_id] = base64.b64encode(qr_data).decode('utf-8')
    
    return jsonify({'success': True, 'qr_path': f'data:image/png;base64,{qr_store[session_id]}'})

@app.route('/send_whatsapp', methods=['POST'])
def send_whatsapp():
    session_id = session.get('session_id')
    
    if not session_id or session_id not in qr_store:
        return jsonify({'error': 'Please upload QR code first'}), 400
    
    participants = participants_store.get(session_id, [])
    if not participants:
        return jsonify({'error': 'No participants added'}), 400
    
    # === DEBUG: Check if credentials exist ===
    if not TWILIO_ACCOUNT_SID:
        return jsonify({'error': 'TWILIO_ACCOUNT_SID is missing in Vercel Environment Variables'}), 400
    if not TWILIO_AUTH_TOKEN:
        return jsonify({'error': 'TWILIO_AUTH_TOKEN is missing in Vercel Environment Variables'}), 400
    
    try:
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        sent_count = 0
        
        for p in participants:
            message_body = f"""Hello {p['name']}! 👋

Trip Split Payment

Amount to pay: ₹{p['amount']:.2f}

Please scan the QR code.

Thank you!"""
            
            message = client.messages.create(
                body=message_body,
                from_=TWILIO_WHATSAPP_FROM,
                to=f'whatsapp:+{p["phone"]}'
            )
            sent_count += 1
        
        return jsonify({
            'success': True, 
            'message': f'Successfully sent to {sent_count} participants!',
            'sent_count': sent_count
        })
    
    except Exception as e:
        # Show detailed Twilio error
        error_msg = str(e)
        if "401" in error_msg or "authenticate" in error_msg.lower():
            return jsonify({
                'error': 'Twilio Authentication Failed (401). Please check your TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN in Vercel.'
            }), 401
        return jsonify({'error': error_msg}), 500

@app.route('/reset', methods=['POST'])
def reset():
    session_id = session.get('session_id')
    if session_id:
        participants_store.pop(session_id, None)
        qr_store.pop(session_id, None)
    session.clear()
    return jsonify({'success': True})

if __name__ == '__main__':
    app.run(debug=True)