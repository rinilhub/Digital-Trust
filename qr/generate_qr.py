import qrcode
import json
import os
import hmac
import hashlib

# High-security secret for QR signing
QR_SECRET_KEY = b'digital-trust-secure-qr-signing-key-!!!'

def generate_verification_qr(doc_id, img_hash, tx_id, issuer, output_path):
    qr_data = {
        'doc_id': doc_id,
        'img_hash': img_hash,
        'tx_id': tx_id,
        'issuer': issuer
    }
    
    # Generate HMAC signature
    data_bytes = json.dumps(qr_data, sort_keys=True).encode()
    signature = hmac.new(QR_SECRET_KEY, data_bytes, hashlib.sha256).hexdigest()
    
    # Bundle data with its signature
    secure_payload = {
        'data': qr_data,
        'signature': signature
    }
    
    # Convert dict to JSON string for the QR code
    qr_string = json.dumps(secure_payload)
    
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H, # Higher error correction for professional use
        box_size=10,
        border=4,
    )
    qr.add_data(qr_string)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    img.save(output_path)
    return output_path
