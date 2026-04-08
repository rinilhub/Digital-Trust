import cv2
import json
import hmac
import hashlib

# High-security secret for QR signing (must match generator)
QR_SECRET_KEY = b'digital-trust-secure-qr-signing-key-!!!'

def read_verification_qr(image_path):
    try:
        img = cv2.imread(image_path)
        detector = cv2.QRCodeDetector()
        data, bbox, straight_qrcode = detector.detectAndDecode(img)
        
        if data:
            payload = json.loads(data)
            qr_data = payload.get('data')
            signature = payload.get('signature')
            
            if not qr_data or not signature:
                return None
            
            # Verify signature
            data_bytes = json.dumps(qr_data, sort_keys=True).encode()
            recomputed_sig = hmac.new(QR_SECRET_KEY, data_bytes, hashlib.sha256).hexdigest()
            
            if hmac.compare_digest(recomputed_sig, signature):
                return qr_data
                
        return None
    except Exception as e:
        print(f"Error reading QR: {e}")
        return None
