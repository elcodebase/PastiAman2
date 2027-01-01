from django.contrib import admin

from .models import Report


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ["deal", "author", "approved", "created_at"]
    list_filter = ["approved"]
    readonly_fields = ["deal", "author", "complaint", "facts", "created_at"]
    actions = ["approve"]

    @admin.action(description="Setujui dan bagikan ke kedua pihak", permissions=["change"])
    def approve(self, request, queryset):
        for report in queryset:
            if request.user.pk not in (report.deal.seller_id, report.deal.buyer_id):
                report.approved = True
                report.save(update_fields=["approved"])
