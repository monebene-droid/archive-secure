# archive/views.py
# Vues avec gestion du déchiffrement et recherche

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponse, FileResponse
import os
import tempfile
from .models import DocumentArchive, JournalAudit
from .forms import DocumentUploadForm
from .crypto_utils import DocumentCrypto

# Page d'accueil (publique)
def accueil(request):
    """Page d'accueil publique"""
    return render(request, 'archive/accueil.html')

# Liste des documents avec recherche
@login_required
def liste_documents(request):
    """Affiche tous les documents de l'utilisateur connecté avec recherche"""
    # Base query
    documents = DocumentArchive.objects.filter(proprietaire=request.user)
    
    # RECHERCHE PAR TITRE
    recherche = request.GET.get('q', '')
    if recherche:
        documents = documents.filter(
            Q(titre__icontains=recherche) | 
            Q(description__icontains=recherche)
        )
        messages.info(request, f"Résultats pour : '{recherche}'")
    
    # Filtrage par type
    type_filtre = request.GET.get('type', '')
    if type_filtre:
        documents = documents.filter(type_document=type_filtre)
    
    # Pagination (9 documents par page)
    paginator = Paginator(documents, 9)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'type_filtre': type_filtre,
        'recherche': recherche,
        'types_document': DocumentArchive.TYPE_DOCUMENT,
        'total_documents': documents.count(),
    }
    return render(request, 'archive/liste_documents.html', context)

# Upload de document
@login_required
def upload_document(request):
    """Permet d'archiver un nouveau document (avec chiffrement auto)"""
    if request.method == 'POST':
        form = DocumentUploadForm(request.POST, request.FILES)
        if form.is_valid():
            document = form.save(commit=False)
            document.proprietaire = request.user
            
            # Récupération de l'adresse IP
            x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
            if x_forwarded_for:
                ip = x_forwarded_for.split(',')[0]
            else:
                ip = request.META.get('REMOTE_ADDR')
            
            # Sauvegarde (le chiffrement se fait automatiquement dans models.py)
            document.save()
            
            # Enregistrement dans le journal
            JournalAudit.objects.create(
                document=document,
                utilisateur=request.user,
                action='AJOUT',
                details=f"Ajout du document : {document.titre}",
                adresse_ip=ip
            )
            
            messages.success(request, f"Document '{document.titre}' archivé et chiffré avec succès !")
            return redirect('detail_document', pk=document.pk)
    else:
        form = DocumentUploadForm()
    
    return render(request, 'archive/upload_document.html', {'form': form})

# Détail d'un document
@login_required
def detail_document(request, pk):
    """Affiche les détails d'un document et vérifie son intégrité"""
    document = get_object_or_404(DocumentArchive, pk=pk, proprietaire=request.user)
    
    # Vérification de l'intégrité
    integrite_ok = document.verifier_integrite()
    
    # Récupération de l'historique
    historique = JournalAudit.objects.filter(document=document).order_by('-date_action')[:10]
    
    # Enregistrement de la consultation
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    
    JournalAudit.objects.create(
        document=document,
        utilisateur=request.user,
        action='CONSULTATION',
        adresse_ip=ip
    )
    
    context = {
        'document': document,
        'integrite_ok': integrite_ok,
        'historique': historique,
    }
    return render(request, 'archive/detail_document.html', context)

# Téléchargement avec déchiffrement automatique
@login_required
def telecharger_document(request, pk):
    """Télécharge le document en le déchiffrant à la volée"""
    document = get_object_or_404(DocumentArchive, pk=pk, proprietaire=request.user)
    
    try:
        # Récupérer le contenu déchiffré
        contenu_clair = document.get_decrypted_content()
        
        if contenu_clair is None:
            messages.error(request, "Erreur de déchiffrement du fichier")
            return redirect('detail_document', pk=document.pk)
        
        # Créer une réponse HTTP avec le fichier déchiffré
        response = HttpResponse(contenu_clair, content_type='application/octet-stream')
        
        # Nom du fichier original (sans .encrypted)
        nom_fichier = document.fichier.name.split('/')[-1]
        if nom_fichier.endswith('.encrypted'):
            nom_fichier = nom_fichier[:-10]  # Enlever .encrypted
        
        response['Content-Disposition'] = f'attachment; filename="{nom_fichier}"'
        
        # Journaliser le téléchargement
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        
        JournalAudit.objects.create(
            document=document,
            utilisateur=request.user,
            action='EXPORT',
            adresse_ip=ip
        )
        
        return response
        
    except Exception as e:
        messages.error(request, f"Erreur lors du téléchargement: {str(e)}")
        return redirect('detail_document', pk=document.pk)

# Visualisation du document (pour les images)
@login_required
def visualiser_document(request, pk):
    """Affiche le document dans le navigateur (images)"""
    document = get_object_or_404(DocumentArchive, pk=pk, proprietaire=request.user)
    
    try:
        contenu_clair = document.get_decrypted_content()
        
        if contenu_clair is None:
            messages.error(request, "Erreur de déchiffrement du fichier")
            return redirect('detail_document', pk=document.pk)
        
        # Déterminer le type MIME
        nom_fichier = document.fichier.name.lower()
        if nom_fichier.endswith('.jpg') or nom_fichier.endswith('.jpeg'):
            content_type = 'image/jpeg'
        elif nom_fichier.endswith('.png'):
            content_type = 'image/png'
        elif nom_fichier.endswith('.gif'):
            content_type = 'image/gif'
        elif nom_fichier.endswith('.pdf'):
            content_type = 'application/pdf'
        else:
            content_type = 'application/octet-stream'
        
        return HttpResponse(contenu_clair, content_type=content_type)
        
    except Exception as e:
        messages.error(request, f"Erreur de visualisation: {str(e)}")
        return redirect('detail_document', pk=document.pk)

# Supprimer un document
@login_required
def supprimer_document(request, pk):
    """Supprime un document après confirmation"""
    document = get_object_or_404(DocumentArchive, pk=pk, proprietaire=request.user)
    
    if request.method == 'POST':
        # Enregistrement dans le journal AVANT suppression
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        
        JournalAudit.objects.create(
            document=document,
            utilisateur=request.user,
            action='SUPPRESSION',
            details=f"Suppression du document : {document.titre}",
            adresse_ip=ip
        )
        
        titre = document.titre
        document.delete()
        messages.success(request, f"Document '{titre}' supprimé.")
        return redirect('liste_documents')
    
    return render(request, 'archive/confirmation_suppression.html', {'document': document})

# Vérifier l'intégrité
@login_required
def verifier_integrite(request, pk):
    """Vérifie l'intégrité d'un document spécifique"""
    document = get_object_or_404(DocumentArchive, pk=pk, proprietaire=request.user)
    
    integrite = document.verifier_integrite()
    
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    
    JournalAudit.objects.create(
        document=document,
        utilisateur=request.user,
        action='VERIFICATION',
        details=f"Vérification manuelle: {'OK' if integrite else 'ÉCHEC'}",
        adresse_ip=ip
    )
    
    if integrite:
        messages.success(request, f"✅ Le document '{document.titre}' est intègre et le chiffrement est valide.")
    else:
        messages.error(request, f"❌ Le document '{document.titre}' a été altéré !")
    
    return redirect('detail_document', pk=document.pk)

# Profil utilisateur
@login_required
def profil(request):
    """Page de profil utilisateur"""
    context = {
        'user': request.user,
        'documents_count': DocumentArchive.objects.filter(proprietaire=request.user).count(),
        'last_actions': JournalAudit.objects.filter(utilisateur=request.user)[:10],
    }
    return render(request, 'archive/profil.html', context)