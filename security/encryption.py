import os
import base64
import hashlib
import secrets
from typing import Tuple, Optional
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding, hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend
import logging

logger = logging.getLogger(__name__)

class EncryptionManager:
    def __init__(self):
        self.algorithm = algorithms.AES
        self.key_length = 32  # 256 bits
        self.iv_length = 16   # 128 bits
        self.salt_length = 32
        self.iterations = 100000
    
    def generate_key(self, password: str, salt: Optional[bytes] = None) -> Tuple[bytes, bytes]:
        """Generate AES-256 key from password using PBKDF2"""
        if salt is None:
            salt = os.urandom(self.salt_length)
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=self.key_length,
            salt=salt,
            iterations=self.iterations,
            backend=default_backend()
        )
        key = kdf.derive(password.encode('utf-8'))
        return key, salt
    
    def generate_iv(self) -> bytes:
        """Generate random initialization vector"""
        return os.urandom(self.iv_length)
    
    def encrypt_data(self, data: str, key: bytes, iv: Optional[bytes] = None) -> Tuple[bytes, bytes]:
        """Encrypt data using AES-256-CBC"""
        try:
            if iv is None:
                iv = self.generate_iv()
            
            # Pad data to block size
            padder = padding.PKCS7(128).padder()
            padded_data = padder.update(data.encode('utf-8'))
            padded_data += padder.finalize()
            
            # Encrypt
            cipher = Cipher(self.algorithm(key), modes.CBC(iv), backend=default_backend())
            encryptor = cipher.encryptor()
            encrypted_data = encryptor.update(padded_data) + encryptor.finalize()
            
            return encrypted_data, iv
        except Exception as e:
            logger.error(f"Encryption failed: {str(e)}")
            raise
    
    def decrypt_data(self, encrypted_data: bytes, key: bytes, iv: bytes) -> str:
        """Decrypt data using AES-256-CBC"""
        try:
            # Decrypt
            cipher = Cipher(self.algorithm(key), modes.CBC(iv), backend=default_backend())
            decryptor = cipher.decryptor()
            decrypted_padded = decryptor.update(encrypted_data) + decryptor.finalize()
            
            # Remove padding
            unpadder = padding.PKCS7(128).unpadder()
            decrypted_data = unpadder.update(decrypted_padded)
            decrypted_data += unpadder.finalize()
            
            return decrypted_data.decode('utf-8')
        except Exception as e:
            logger.error(f"Decryption failed: {str(e)}")
            raise
    
    def encrypt_with_master_key(self, data: str, master_password: str) -> Tuple[str, str, str]:
        """Encrypt data with master password and return base64 encoded results"""
        try:
            # Generate key and IV
            key, salt = self.generate_key(master_password)
            iv = self.generate_iv()
            
            # Encrypt data
            encrypted_data, _ = self.encrypt_data(data, key, iv)
            
            # Return base64 encoded values
            return (
                base64.b64encode(encrypted_data).decode('utf-8'),
                base64.b64encode(iv).decode('utf-8'),
                base64.b64encode(salt).decode('utf-8')
            )
        except Exception as e:
            logger.error(f"Master key encryption failed: {str(e)}")
            raise
    
    def decrypt_with_master_key(self, encrypted_data_b64: str, iv_b64: str, 
                               salt_b64: str, master_password: str) -> str:
        """Decrypt data with master password from base64 encoded values"""
        try:
            # Decode base64 values
            encrypted_data = base64.b64decode(encrypted_data_b64)
            iv = base64.b64decode(iv_b64)
            salt = base64.b64decode(salt_b64)
            
            # Generate key from password and salt
            key, _ = self.generate_key(master_password, salt)
            
            # Decrypt data
            return self.decrypt_data(encrypted_data, key, iv)
        except Exception as e:
            logger.error(f"Master key decryption failed: {str(e)}")
            raise
    
    def hash_password(self, password: str, salt: Optional[bytes] = None) -> Tuple[str, str]:
        """Hash password using bcrypt-like approach with PBKDF2"""
        if salt is None:
            salt = os.urandom(self.salt_length)
        
        # Use PBKDF2 for password hashing
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=64,  # 512 bits
            salt=salt,
            iterations=self.iterations,
            backend=default_backend()
        )
        password_hash = kdf.derive(password.encode('utf-8'))
        
        return (
            base64.b64encode(password_hash).decode('utf-8'),
            base64.b64encode(salt).decode('utf-8')
        )
    
    def verify_password(self, password: str, stored_hash: str, salt: str) -> bool:
        """Verify password against stored hash"""
        try:
            salt_bytes = base64.b64decode(salt)
            stored_hash_bytes = base64.b64decode(stored_hash)
            
            # Generate hash for provided password
            kdf = PBKDF2HMAC(
                algorithm=hashes.SHA256(),
                length=64,
                salt=salt_bytes,
                iterations=self.iterations,
                backend=default_backend()
            )
            password_hash = kdf.derive(password.encode('utf-8'))
            
            # Compare hashes
            return secrets.compare_digest(password_hash, stored_hash_bytes)
        except Exception as e:
            logger.error(f"Password verification failed: {str(e)}")
            return False
    
    def generate_secure_id(self, prefix: str = "") -> str:
        """Generate cryptographically secure ID"""
        random_bytes = os.urandom(16)
        hex_string = random_bytes.hex()
        return f"{prefix}{hex_string}" if prefix else hex_string
    
    def generate_transaction_id(self, year: int, month: int) -> str:
        """Generate unique transaction ID"""
        random_part = os.urandom(4).hex().upper()
        return f"TXN_{year:04d}{month:02d}_{random_part}"
    
    def hash_file(self, file_path: str) -> str:
        """Generate SHA-256 hash of file"""
        try:
            hasher = hashlib.sha256()
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hasher.update(chunk)
            return hasher.hexdigest()
        except Exception as e:
            logger.error(f"File hashing failed: {str(e)}")
            raise

# Global encryption manager instance
encryption_manager = EncryptionManager()