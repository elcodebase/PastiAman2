from django.conf import settings
from django.db import models


class Report(models.Model):
    deal = models.ForeignKey("deals.Deal", on_delete=models.PROTECT, related_name="reports")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    complaint = models.TextField()
    facts = models.JSONField()
    summary = models.TextField()
    mismatches = models.JSONField(default=list)
    missing_evidence = models.JSONField(default=list)
    approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
