import os
import json
import base64
import hashlib

from pathlib import Path
from platformdirs import user_data_dir

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

class InvalidPasswordError(Exception):
    pass

class EncryptedStorage:
    def __init__(self, password: str) -> None:
        self._password = password.encode('utf-8')
        self._dir_path = Path("/var/lib/panic")
        self._file_name = "__kernel_state.dat"
        self._filepath = self._dir_path / self._file_name
    
    def save(self, paths: list[str]) -> None:
        self._dir_path.mkdir(parents=True, exist_ok=True)
        os.chmod(self._dir_path, 0o700)
        
        salt = os.urandom(16)
        key = self._derive_key(salt)
        fernet = Fernet(key)
        
        json_data = json.dumps(paths).encode('utf-8')
        encrypted_data = fernet.encrypt(json_data)
        
        self._filepath.write_bytes(salt + encrypted_data)
        os.chmod(self._filepath, 0o600)
        
    def load(self) -> list[str]:
        if not self._filepath.exists():
            return
        
        blob = self._filepath.read_bytes()
        
        salt = blob[:16]
        encrypted_data = blob[16:]
        
        key = self._derive_key(salt)
        fernet = Fernet(key)
        
        try:
            decrypted_data = fernet.decrypt(encrypted_data)
            return json.loads(decrypted_data)
        except:
            return InvalidPasswordError(f"Пароль {self._password} неверен!")
    
    def exists(self) -> bool:
        return self._filepath.exists()    
        
    def _derive_key(self, salt: bytes) -> bytes:
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=600_000,
        )
        return base64.urlsafe_b64encode(kdf.derive(self._password))
        
    