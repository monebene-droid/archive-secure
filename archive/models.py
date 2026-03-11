# archive/models.py
# Modèles de données avec chiffrement automatique

from django.db import models
from django.contrib.auth.models import User
import hashlib
import os
from datetime import datetime
from .crypto_utils import DocumentCrypto

class DocumentArchive(models.Model):
    """
    Modèle principal pour les documents archivés avec chiffrement automatique
    """
    # Métadonnées de base
    titre = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    
    # Le fichier lui-même (stocké dans archives_securisees/)
    fichier = models.FileField(upload_to='documents/%Y/%m/')
    
    # Taille du fichier (en octets)
    taille = models.BigIntegerField(editable=False, null=True)
    
    # EMPREINTE NUMÉRIQUE (HASH)
    hash_sha256 = models.CharField(max_length=64, editable=False)
    hash_md5 = models.CharField(max_length=32, editable=False)
    
    # Pour le chiffrement
    est_chiffre = models.BooleanField(default=True, editable=False)
    hash_chiffre = models.CharField(max_length=64, editable=False, null=True, blank=True)
    
    # Traçabilité
    proprietaire = models.ForeignKey(User, on_delete=models.PROTECT)
    est_archive = models.BooleanField(default=True)
    
    # Catégorisation
    TYPE_DOCUMENT = [
        ('CONTRAT', 'Contrat'),
        ('FACTURE', 'Facture'),
        ('RH', 'Document RH'),
        ('PERSONNEL', 'Document personnel'),
        ('PHOTO', 'Photo'),
        ('AUTRE', 'Autre'),
    ]
    type_document = models.CharField(max_length=20, choices=TYPE_DOCUMENT, default='AUTRE')
    
    class Meta:
        ordering = ['-date_creation']
        indexes = [
            models.Index(fields=['hash_sha256']),
            models.Index(fields=['proprietaire', '-date_creation']),
            models.Index(fields=['titre']),  # Pour la recherche
        ]
    
    def __str__(self):
        return f"{self.titre} - {self.proprietaire.username}"
    
    def save(self, *args, **kwargs):
        """
        Surcharge de la méthode save pour chiffrer automatiquement les fichiers
        """
        if self.fichier and not self.hash_sha256:
            # Lecture du fichier original
            self.fichier.seek(0)
            file_content = self.fichier.read()
            
            # Calcul des hash du fichier original
            self.hash_sha256 = hashlib.sha256(file_content).hexdigest()
            self.hash_md5 = hashlib.md5(file_content).hexdigest()
            self.taille = len(file_content)
            
            # CHIFFREMENT du contenu (AES-256)
            encrypted_content = DocumentCrypto.encrypt_file(file_content)
            
            # Calcul du hash du fichier chiffré
            self.hash_chiffre = hashlib.sha256(encrypted_content).hexdigest()
            
            # ÉCRITURE du fichier chiffré (remplace l'original)
            self.fichier.seek(0)
            self.fichier.write(encrypted_content)
            self.fichier.truncate()
            
            self.fichier.seek(0)
        
        super().save(*args, **kwargs)
    
    def get_decrypted_content(self):
        """
        Récupère le contenu déchiffré du document pour visualisation
        """
        try:
            # Vérifier que le fichier existe
            if not os.path.exists(self.fichier.path):
                raise FileNotFoundError(f"Fichier non trouvé: {self.fichier.path}")
            
            # Lire le contenu chiffré
            with open(self.fichier.path, 'rb') as f:
                encrypted_content = f.read()
            
            # Déchiffrer
            decrypted_content = DocumentCrypto.decrypt_file(encrypted_content)
            return decrypted_content
            
        except Exception as e:
            print(f"Erreur de déchiffrement pour {self.titre}: {e}")
            return None
    
    def verifier_integrite(self):
        """
        Vérifie si le fichier a été modifié depuis l'archivage
        Retourne True si l'intégrité est préservée
        """
        try:
            # Vérifier que le fichier existe
            if not os.path.exists(self.fichier.path):
                return False
            
            # Lecture du fichier chiffré actuel
            with open(self.fichier.path, 'rb') as f:
                contenu_chiffre = f.read()
            
            # Vérification que le fichier chiffré n'a pas été modifié
            hash_chiffre_actuel = hashlib.sha256(contenu_chiffre).hexdigest()
            if hash_chiffre_actuel != self.hash_chiffre:
                return False
            
            # Déchiffrement et vérification du contenu
            try:
                contenu_clair = DocumentCrypto.decrypt_file(contenu_chiffre)
                hash_clair_actuel = hashlib.sha256(contenu_clair).hexdigest()
                return hash_clair_actuel == self.hash_sha256
            except:
                return False
                
        except Exception as e:
            print(f"Erreur lors de la vérification: {e}")
            return False


class JournalAudit(models.Model):
    """
    Journal de traçabilité - ENREGISTRE TOUTES LES ACTIONS
    """
    ACTION_CHOICES = [
        ('CONSULTATION', 'Consultation'),
        ('AJOUT', 'Ajout'),
        ('MODIFICATION', 'Modification'),
        ('SUPPRESSION', 'Suppression'),
        ('EXPORT', 'Export'),
        ('VERIFICATION', 'Vérification intégrité'),
    ]
    
    document = models.ForeignKey(DocumentArchive, on_delete=models.CASCADE, null=True)
    utilisateur = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    date_action = models.DateTimeField(auto_now_add=True)
    details = models.TextField(blank=True)
    adresse_ip = models.GenericIPAddressField(null=True)
    
    class Meta:
        ordering = ['-date_action']
        indexes = [
            models.Index(fields=['-date_action']),
            models.Index(fields=['document', '-date_action']),
        ]
    
    def __str__(self):
        return f"{self.action} - {self.date_action}"