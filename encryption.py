"""
Affine Cipher with HMAC Authentication Module
Uses Crypto.Hash.HMAC for message authentication
No random data generation - uses deterministic key derivation
"""
from Crypto.Hash import HMAC, SHA256
import base64
import hashlib

_key_counter = 0


def mod_inverse(a, m):
    """Calculate modular inverse using extended Euclidean algorithm"""
    def extended_gcd(a, b):
        if a == 0:
            return b, 0, 1
        gcd, x1, y1 = extended_gcd(b % a, a)
        x = y1 - (b // a) * x1
        y = x1
        return gcd, x, y
    
    gcd, x, _ = extended_gcd(a % m, m)
    if gcd != 1:
        raise ValueError(f"Modular inverse doesn't exist for a={a}, m={m}")
    return (x % m + m) % m


def get_valid_a_values():
    """Get valid 'a' values for affine cipher (coprime with 256)"""
    valid_a = []
    for a in range(1, 256):
        if gcd(a, 256) == 1:
            valid_a.append(a)
    return valid_a


def gcd(a, b):
    """Calculate GCD"""
    while b:
        a, b = b, a % b
    return a


def generate_affine_keys():
    """
    Generate valid affine cipher keys using deterministic counter-based approach
    No random data generation - uses incrementing counter and hash derivation
    """
    global _key_counter
    _key_counter += 1
    
    key_seed = f"SecureRef_Affine_Key_{_key_counter}_2024"
    hash_bytes = hashlib.sha256(key_seed.encode()).digest()
    
    valid_a_values = get_valid_a_values()
    a = valid_a_values[hash_bytes[0] % len(valid_a_values)]
    b = hash_bytes[1]
    
    return a, b


def derive_affine_keys(user_id, file_id, timestamp):
    """
    Derive affine keys deterministically from user context
    Provides reproducible keys based on input parameters
    """
    key_material = f"{user_id}:{file_id}:{timestamp}:SecureRef2024"
    hash_bytes = hashlib.sha256(key_material.encode()).digest()
    
    valid_a_values = get_valid_a_values()
    a = valid_a_values[hash_bytes[0] % len(valid_a_values)]
    b = hash_bytes[1]
    
    return a, b


def affine_encrypt_byte(byte_val, a, b):
    """Encrypt a single byte using affine cipher: E(x) = (ax + b) mod 256"""
    return (a * byte_val + b) % 256


def affine_decrypt_byte(byte_val, a, b):
    """Decrypt a single byte using affine cipher: D(y) = a^(-1)(y - b) mod 256"""
    a_inv = mod_inverse(a, 256)
    return (a_inv * (byte_val - b)) % 256


def affine_encrypt(data, a, b):
    """Encrypt data using affine cipher"""
    if isinstance(data, str):
        data = data.encode('utf-8')
    encrypted = bytes([affine_encrypt_byte(byte, a, b) for byte in data])
    return encrypted


def affine_decrypt(data, a, b):
    """Decrypt data using affine cipher"""
    decrypted = bytes([affine_decrypt_byte(byte, a, b) for byte in data])
    return decrypted


def generate_hmac(data, secret_key):
    """Generate HMAC for data authentication using Crypto.Hash.HMAC"""
    if isinstance(data, str):
        data = data.encode('utf-8')
    if isinstance(secret_key, str):
        secret_key = secret_key.encode('utf-8')
    
    h = HMAC.new(secret_key, digestmod=SHA256)
    h.update(data)
    return h.hexdigest()


def verify_hmac(data, secret_key, hmac_value):
    """Verify HMAC for data authentication"""
    calculated_hmac = generate_hmac(data, secret_key)
    return calculated_hmac == hmac_value


def encrypt_file_content(file_content, a, b, hmac_secret):
    """
    Encrypt file content with affine cipher and add HMAC for authentication
    Returns: encrypted_data (base64), hmac_value
    """
    if isinstance(file_content, str):
        file_content = file_content.encode('utf-8')
    
    encrypted_data = affine_encrypt(file_content, a, b)
    hmac_value = generate_hmac(encrypted_data, hmac_secret)
    
    encrypted_b64 = base64.b64encode(encrypted_data).decode('utf-8')
    
    return encrypted_b64, hmac_value


def decrypt_file_content(encrypted_b64, a, b, hmac_secret, hmac_value):
    """
    Decrypt file content after verifying HMAC
    Returns: decrypted_data or raises ValueError if HMAC verification fails
    """
    encrypted_data = base64.b64decode(encrypted_b64)
    
    if not verify_hmac(encrypted_data, hmac_secret, hmac_value):
        raise ValueError("HMAC verification failed - data may have been tampered with")
    
    decrypted_data = affine_decrypt(encrypted_data, a, b)
    
    return decrypted_data


def generate_shared_secret():
    """
    Generate shared secret for HMAC deterministically
    Uses counter-based approach without random data
    """
    global _key_counter
    _key_counter += 1
    
    secret_seed = f"SecureRef_HMAC_Secret_{_key_counter}_Verification_2024"
    hash_bytes = hashlib.sha256(secret_seed.encode()).digest()
    
    return base64.b64encode(hash_bytes).decode('utf-8')


def derive_shared_secret(owner_id, recipient_id, timestamp):
    """
    Derive HMAC secret deterministically from user context
    Provides reproducible secrets based on input parameters
    """
    secret_material = f"{owner_id}:{recipient_id}:{timestamp}:HMACSecret2024"
    hash_bytes = hashlib.sha256(secret_material.encode()).digest()
    
    return base64.b64encode(hash_bytes).decode('utf-8')


def keys_to_string(a, b):
    """Convert affine keys to shareable string format"""
    return f"{a}:{b}"


def string_to_keys(key_string):
    """Parse affine keys from string format"""
    parts = key_string.split(':')
    if len(parts) != 2:
        raise ValueError("Invalid key format. Expected 'a:b'")
    return int(parts[0]), int(parts[1])
