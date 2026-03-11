from django.contrib import admin
from .models import DocumentArchive, JournalAudit

@admin.register(DocumentArchive)
class DocumentArchiveAdmin(admin.ModelAdmin):
    list_display = ('titre', 'type_document', 'proprietaire', 'date_creation', 'taille')
    list_filter = ('type_document', 'date_creation')
    search_fields = ('titre', 'description')
    readonly_fields = ('hash_sha256', 'hash_md5', 'taille')

@admin.register(JournalAudit)
class JournalAuditAdmin(admin.ModelAdmin):
    list_display = ('date_action', 'action', 'utilisateur', 'document')
    list_filter = ('action', 'date_action')