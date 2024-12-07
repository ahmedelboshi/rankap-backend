import random
import hashlib
from django.utils.timezone import now
from datetime import timedelta


def generate_otp():
    """Generate a 6-digit OTP."""
    return random.randint(100000, 999999)

def hash_otp(otp, salt):
    """Hash OTP with a salt."""
    return hashlib.sha256(f"{otp}{salt}".encode()).hexdigest()

def can_request_otp(last_requested):
    """Ensure a new OTP request is only possible after 1 minute."""
    return now() > last_requested + timedelta(minutes=1)
