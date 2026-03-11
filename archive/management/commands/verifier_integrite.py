# archive/management/commands/verifier_integrite.py
# Commande pour vérifier tous les documents

from django.core.management.base import BaseCommand
from archive.models import DocumentArchive, JournalAudit

class Command(BaseCommand):
    help = 'Vérifie l\'intégrité de tous les documents archivés'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--reparer',
            action='store_true',
            help='Tente de réparer les documents corrompus',
        )
    
    def handle(self, *args, **options):
        self.stdout.write("🔍 Vérification d'intégrité en cours...")
        
        documents = DocumentArchive.objects.all()
        total = documents.count()
        corrompus = 0
        
        for doc in documents:
            self.stdout.write(f"  Vérification de {doc.titre}... ", ending='')
            
            if doc.verifier_integrite():
                self.stdout.write(self.style.SUCCESS("✓ OK"))
            else:
                corrompus += 1
                self.stdout.write(self.style.ERROR("✗ CORROMPU"))
                
                JournalAudit.objects.create(
                    document=doc,
                    utilisateur=None,
                    action='VERIFICATION',
                    details="Échec de la vérification d'intégrité",
                    adresse_ip='127.0.0.1'
                )
        
        self.stdout.write(self.style.SUCCESS(
            f"\n✅ Vérification terminée : {total-corrompus}/{total} documents intègres"
        ))
        if corrompus > 0:
            self.stdout.write(self.style.ERROR(
                f"❌ {corrompus} documents corrompus détectés"
            ))