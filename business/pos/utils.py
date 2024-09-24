import jwt
import datetime
from django.conf import settings

def create_jwt_token(pos):
    """Generates JWT token for a POS user."""
    payload = {
        'username': pos.username,
        'pos_id': pos.id,
        'exp': datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1),  # Token expiration
        'iat': datetime.datetime.now(datetime.timezone.utc)  # Token issue time
    }
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm='HS256')
    return token

def decode_jwt_token(token):
    """Decodes the JWT token to extract the payload."""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
        return payload
    except jwt.ExpiredSignatureError:
        return None  # Token expired
    except jwt.InvalidTokenError:
        return None  # Invalid token
