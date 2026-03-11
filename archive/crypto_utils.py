# archive/crypto_utils.py
# Gestion du chiffrement AES-256 pour les fichiers

from cryptography.fernet import Fernet
from django.conf import settings
import base64
import os

class DocumentCrypto:
    """
    Classe de chiffrement/déchiffrement des documents
    """
    
    @staticmethod
    def get_encryption_key():
        """
        Récupère la clé de chiffrement depuis settings.py
        """
        key = getattr(settings, 'ENCRYPTION_KEY', None)
        if key is None:
            raise ValueError("ERREUR CRITIQUE: Clé de chiffrement non définie dans settings.py")
        
        # Convertir en bytes si c'est une string
        if isinstance(key, str):
            key = key.encode()
        
        return key
    
    @staticmethod
    def encrypt_file(file_content):
        """
        Chiffre le contenu d'un fichier
        """
        key = DocumentCrypto.get_encryption_key()
        f = Fernet(key)
        encrypted_content = f.encrypt(file_content)
        return encrypted_content
    
    @staticmethod
    def decrypt_file(encrypted_content):
        """
        Déchiffre le contenu d'un fichier
        """
        key = DocumentCrypto.get_encryption_key()
        f = Fernet(key)
        try:
            decrypted_content = f.decrypt(encrypted_content)
            return decrypted_content
        except Exception as e:
            raise Exception(f"Erreur de déchiffrement: {str(e)}")
    
    @staticmethod
    def encrypt_file_on_disk(input_path, output_path=None):
        """
        Chiffre un fichier sur le disque
        """
        if output_path is None:
            output_path = input_path + '.encrypted'
        
        with open(input_path, 'rb') as f:
            content = f.read()
        
        encrypted = DocumentCrypto.encrypt_file(content)
        
        with open(output_path, 'wb') as f:
            f.write(encrypted)
        
        return output_path
    
    @staticmethod
    def decrypt_file_on_disk(input_path, output_path=None):
        """
        Déchiffre un fichier sur le disque
        """
        if output_path is None:
            output_path = input_path.replace('.encrypted', '')
        
        with open(input_path, 'rb') as f:
            encrypted_content = f.read()
        
        decrypted = DocumentCrypto.decrypt_file(encrypted_content)
        
        with open(output_path, 'wb') as f:
            f.write(decrypted)
        
        return output_path