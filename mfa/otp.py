import random

# For MVP, we'll store OTPs in a simple dictionary
# In a real app, this would be in a database or cache with expiry
OTP_STORE = {}

def generate_otp(session_id):
    otp = str(random.randint(100000, 999999))
    OTP_STORE[session_id] = otp
    print(f"DEBUG: OTP for {session_id} is {otp}") # Mock SMS/Email delivery
    return otp

def verify_otp(session_id, user_otp):
    stored_otp = OTP_STORE.get(session_id)
    if stored_otp and stored_otp == user_otp:
        # Delete after use
        del OTP_STORE[session_id]
        return True
    return False
