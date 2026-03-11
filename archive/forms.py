# archive/forms.py
# Formulaires pour l'application

from django import forms
from .models import DocumentArchive

class DocumentUploadForm(forms.ModelForm):
    """Formulaire pour l'upload de documents"""
    
    class Meta:
        model = DocumentArchive
        fields = ['titre', 'description', 'fichier', 'type_document']
        widgets = {
            'titre': forms.TextInput(attrs={
                'class': 'cyber-input',
                'placeholder': 'Titre du document',
                'required': 'required'
            }),
            'description': forms.Textarea(attrs={
                'class': 'cyber-input',
                'rows': 3,
                'placeholder': 'Description optionnelle...'
            }),
            'fichier': forms.FileInput(attrs={
                'class': 'cyber-file',
                'required': 'required'
            }),
            'type_document': forms.Select(attrs={
                'class': 'cyber-select'
            }),
        }
        labels = {
            'titre': 'Titre du document',
            'description': 'Description',
            'fichier': 'Fichier à archiver',
            'type_document': 'Type de document',
        }
    
    def clean_fichier(self):
        """Validation du fichier uploadé"""
        fichier = self.cleaned_data.get('fichier')
        
        if fichier:
            # Vérification de la taille (max 100MB)
            if fichier.size > 100 * 1024 * 1024:
                raise forms.ValidationError("Le fichier ne doit pas dépasser 100 MB.")
            
            # Vérification de l'extension
            ext = fichier.name.split('.')[-1].lower()
            extensions_autorisees = [
                'pdf', 'jpg', 'jpeg', 'png', 'gif', 'bmp',
                'doc', 'docx', 'xls', 'xlsx', 'txt', 'csv'
            ]
            if ext not in extensions_autorisees:
                raise forms.ValidationError(f"Extension .{ext} non autorisée.")
        
        return fichier