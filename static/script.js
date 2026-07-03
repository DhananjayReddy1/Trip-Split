let participants = [];
let qrUploaded = false;

function updateUI() {
    // Update participants table
    const tbody = document.getElementById('participants-table');
    tbody.innerHTML = '';
    
    let total = 0;
    
    participants.forEach(p => {
        total += p.amount;
        
        const row = document.createElement('tr');
        row.className = `participant-row hover:bg-zinc-800`;
        row.innerHTML = `
            <td class="px-5 py-[13px] font-medium">${p.name}</td>
            <td class="px-5 py-[13px]">
                <span class="font-mono text-xs px-2 py-0.5 bg-zinc-800 text-zinc-300 rounded-xl">+${p.phone}</span>
            </td>
            <td class="px-5 py-[13px]">
                <span class="font-semibold text-emerald-300">₹${p.amount.toFixed(2)}</span>
            </td>
            <td class="px-4 py-[13px]">
                <button onclick="removeParticipant('${p.id}')" class="w-7 h-7 flex items-center justify-center text-red-400 hover:text-red-300 hover:bg-zinc-700 transition-colors rounded-2xl">
                    <i class="fa-solid fa-trash text-sm"></i>
                </button>
            </td>
        `;
        tbody.appendChild(row);
    });
    
    // Update counts
    document.getElementById('participant-count').innerHTML = `${participants.length} / 15+`;
    document.getElementById('total-amount').innerHTML = `₹${total.toFixed(2)}`;
    
    // Update status progress bar
    const progressBar = document.getElementById('status-progress');
    if (qrUploaded && participants.length > 0) {
        progressBar.style.width = '100%';
        progressBar.className = `transition-all h-1.5 bg-gradient-to-r from-emerald-400 to-teal-400 rounded-full`;
    } else if (qrUploaded || participants.length > 0) {
        progressBar.style.width = '50%';
    } else {
        progressBar.style.width = '0%';
    }
}

function showAddModal() {
    document.getElementById('add-modal').classList.remove('hidden');
    document.getElementById('add-modal').classList.add('flex');
    
    // Focus name field
    setTimeout(() => {
        document.getElementById('participant-name').focus();
    }, 400);
}

function hideAddModal() {
    const modal = document.getElementById('add-modal');
    modal.classList.remove('flex');
    modal.classList.add('hidden');
    
    // Clear inputs
    document.getElementById('participant-name').value = '';
    document.getElementById('participant-phone').value = '';
    document.getElementById('participant-amount').value = '500';
}

async function addParticipant() {
    const name = document.getElementById('participant-name').value.trim();
    const phone = document.getElementById('participant-phone').value.trim();
    const amount = parseFloat(document.getElementById('participant-amount').value) || 0;
    
    if (!name || !phone) {
        alert('Please enter name and phone number');
        return;
    }
    
    if (phone.length < 10) {
        alert('Phone number must be at least 10 digits');
        return;
    }
    
    try {
        const response = await fetch('/add_participant', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ name, phone, amount })
        });
        
        const data = await response.json();
        
        if (data.success) {
            participants = data.participants;
            updateUI();
            hideAddModal();
        }
    } catch (err) {
        console.error(err);
        alert('Failed to add participant');
    }
}

async function removeParticipant(participantId) {
    try {
        const response = await fetch(`/remove_participant/${participantId}`, {
            method: 'DELETE'
        });
        
        const data = await response.json();
        if (data.success) {
            participants = data.participants;
            updateUI();
        }
    } catch (err) {
        console.error(err);
    }
}

async function uploadQR(event) {
    const file = event.target.files[0];
    if (!file) return;
    
    const formData = new FormData();
    formData.append('qr', file);
    
    try {
        const res = await fetch('/upload_qr', {
            method: 'POST',
            body: formData
        });
        
        const data = await res.json();
        
        if (data.success) {
            qrUploaded = true;
            
            // Show preview
            const previewContainer = document.getElementById('qr-preview-container');
            const placeholder = document.getElementById('qr-placeholder');
            
            document.getElementById('qr-preview').src = data.qr_path;
            previewContainer.classList.remove('hidden');
            placeholder.classList.add('hidden');
            
            updateUI();
        } else {
            alert(data.error || 'Upload failed');
        }
    } catch (err) {
        console.error(err);
        alert('Upload failed. Please try again.');
    }
}

async function sendToWhatsApp() {
    if (!qrUploaded) {
        alert('Please upload a QR code first!');
        return;
    }
    
    if (participants.length === 0) {
        alert('Please add at least one participant!');
        return;
    }
    
    const btn = event.currentTarget;
    
    const originalText = 'SEND TO WHATSAPP';
    
    try {
        const response = await fetch('/send_whatsapp', {
            method: 'POST'
        });
        
        const result = await response.json();
        
        if (result.success) {
            alert(`✅ ${result.message}\n\n${result.sent_count} WhatsApp messages sent successfully!`);
            
            // Reset progress bar
            const progress = document.getElementById('status-progress');
            progress.style.width = '0%';
            
            // Show success animation in UI
            setTimeout(() => {
                alert('All payments have been sent to WhatsApp!');
            }, 700);
        } else {
            alert('Error: ' + (result.error || 'Something went wrong'));
        }
    } catch (err) {
        console.error(err);
        alert('Failed to send messages. Check console.');
    }
}

async function resetAll() {
    if (!confirm('Reset everything? This will clear all participants and QR.')) return;
    
    try {
        await fetch('/reset', { method: 'POST' });
        participants = [];
        qrUploaded = false;
        
        // Reset UI
        document.getElementById('qr-preview-container').classList.add('hidden');
        document.getElementById('qr-placeholder').classList.remove('hidden');
        document.getElementById('qr-input').value = '';
        
        updateUI();
    } catch (err) {
        console.error(err);
    }
}

// Initialize app
function init() {
    updateUI();
    
    // Demo participants hint
    console.log('%c[TripSplit] Ready. Supports 15+ participants.', 'color:#64748b');
    
    // Allow enter key in modal
    const modalInputs = ['participant-name', 'participant-phone', 'participant-amount'];
    modalInputs.forEach(id => {
        const el = document.getElementById(id);
        if (el) {
            el.addEventListener('keypress', function(e) {
                if (e.key === 'Enter') {
                    addParticipant();
                }
            });
        }
    });
    
    // Keyboard shortcut hint
    document.addEventListener('keydown', function(e) {
        if (e.metaKey && e.key === "/") {
            e.preventDefault();
            const modal = document.getElementById('add-modal');
            if (!modal.classList.contains('hidden')) {
                hideAddModal();
            } else {
                showAddModal();
            }
        }
    });
}

window.onload = init;