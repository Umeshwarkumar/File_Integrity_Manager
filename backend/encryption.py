"""
Encryption Utilities Module
Handles AES-256 encryption for sensitive data and database encryption
"""

import os
import base64
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend
import json


class EncryptionManager:
    """Manages encryption and decryption of sensitive data"""
    
    def __init__(self, master_key=None):
        """
        Initialize encryption manager with a master key
        If no key provided, generates a new one
        """
        if master_key:
            self.master_key = master_key
        else:
            # Generate a master key from environment or create new
            self.master_key = os.environ.get('ENCRYPTION_KEY')
            if not self.master_key:
                self.master_key = Fernet.generate_key().decode()
        
        self.fernet = Fernet(self.master_key.encode() if isinstance(self.master_key, str) else self.master_key)
    
    def encrypt_string(self, plaintext):
        """Encrypt a string and return base64 encoded result"""
        if not plaintext:
            return None
        encrypted = self.fernet.encrypt(plaintext.encode())
        return base64.b64encode(encrypted).decode()
    
    def decrypt_string(self, encrypted_text):
        """Decrypt a base64 encoded string"""
        if not encrypted_text:
            return None
        try:
            decoded = base64.b64decode(encrypted_text.encode())
            decrypted = self.fernet.decrypt(decoded)
            return decrypted.decode()
        except Exception as e:
            print(f"Decryption error: {e}")
            return None
    
    def encrypt_dict(self, data_dict):
        """Encrypt a dictionary by converting to JSON first"""
        json_str = json.dumps(data_dict)
        return self.encrypt_string(json_str)
    
    def decrypt_dict(self, encrypted_text):
        """Decrypt an encrypted dictionary"""
        json_str = self.decrypt_string(encrypted_text)
        if json_str:
            return json.loads(json_str)
        return None
    
    def derive_key_from_password(self, password, salt=None):
        """
        Derive a cryptographic key from a password using PBKDF2
        Returns (key, salt) tuple
        """
        if not salt:
            salt = os.urandom(16)
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
            backend=default_backend()
        )
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        return key, salt
    
    def get_master_key(self):
        """Return the master encryption key"""
        return self.master_key
    
    @staticmethod
    def generate_token():
        """Generate a secure random token"""
        return base64.urlsafe_b64encode(os.urandom(32)).decode()


def save_encryption_key(filepath='.encryption_key'):
    """Save the encryption key to a file (DO NOT commit to version control)"""
    key = Fernet.generate_key()
    with open(filepath, 'wb') as key_file:
        key_file.write(key)
    return key.decode()


def load_encryption_key(filepath='.encryption_key'):
    """Load encryption key from file"""
    try:
        with open(filepath, 'rb') as key_file:
            return key_file.read().decode()
    except FileNotFoundError:
        # Generate and save new key
        return save_encryption_key(filepath)


# Global encryption manager instance
encryption_manager = None


def get_encryption_manager():
    """Get or create the global encryption manager"""
    global encryption_manager
    if encryption_manager is None:
        key = load_encryption_key()
        encryption_manager = EncryptionManager(key)
    return encryption_manager
