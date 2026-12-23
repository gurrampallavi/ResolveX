from django.contrib import admin
from django.contrib.auth import get_user_model
from .models import Complaint, Notification
from django.utils.html import format_html


@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
   def save_model(self, request, obj, form, change):
        from .utils import send_ticket_email
        from django.db import transaction

        super().save_model(request, obj, form, change)

        if change and 'status' in form.changed_data:
            obj.activities.create(
                action=f"Status updated to {obj.status}"
            )
            Notification.objects.create(
                user=obj.customer,
                complaint=obj,
                message=f"Ticket {obj.ticket_id} status updated to {obj.status}."
            )
            transaction.on_commit(lambda: send_ticket_email(
                obj,
                f"ResolveX - Ticket {obj.ticket_id} Status Updated",
                f"Dear {obj.customer.username},\n\n"
                f"Your complaint status has been updated.\n"
                f"Ticket ID: {obj.ticket_id}\n"
                f"Subject: {obj.subject}\n"
                f"Current Status: {obj.status}\n\n"
                "Thank you,\nResolveX Support Team"
            ))
        if 'assigned_to' in form.changed_data and obj.assigned_to:
            Notification.objects.create(
                user=obj.customer,
                complaint=obj,
                message=f"Support agent assigned to ticket {obj.ticket_id}."
            )

   list_display = (
        'ticket_id',
        'customer',
        'subject',
        'order',
        'category',
        'priority_badge',
        'status_badge',
        'sla_deadline',
        'sla_status',
        'assigned_to',
        'created_at',
        'attachment_link',
    )
   @admin.display(description="SLA Status")
   def sla_status(self, obj):
        if obj.status in ['Resolved', 'Closed']:
            return "Not active"

        if obj.is_overdue:
            colour = "#dc2626"
            label = "Overdue"
        else:
            colour = "#16a34a"
            label = "Within SLA"

        return format_html(
            '<span style="color:{};font-weight:bold;">{}</span>',
            colour, label
        )
   @admin.display(description="Attachment")
   def attachment_link(self, obj):
        from django.urls import reverse

        if obj.attachment:
            return format_html(
                '<a href="{}">Download</a>',
                reverse('download_attachment', args=[obj.pk])
            )
        return "No attachment"
   @admin.display(description="Status", ordering="status")
   def status_badge(self, obj):
        colours = {
            'Open': ('#ffedd5', '#9a3412'),
            'In Progress': ('#e0f2fe', '#0369a1'),
            'Resolved': ('#dcfce7', '#166534'),
            'Closed': ('#e2e8f0', '#475569'),
        }

        bg, fg = colours.get(
            obj.status, ('#f1f5f9', '#475569')
        )

        return format_html(
            '<span style="background:{};color:{};'
            'padding:6px 12px;border-radius:20px;'
            'font-weight:600;">{}</span>',
            bg, fg, obj.status
        )
   @admin.display(description="Priority", ordering="priority")
   def priority_badge(self, obj):
        colours = {
            'Low': ('#dcfce7', '#166534'),
            'Medium': ('#e0f2fe', '#0369a1'),
            'High': ('#ffedd5', '#9a3412'),
            'Urgent': ('#fee2e2', '#b91c1c'),
        }
        bg, fg = colours.get(obj.priority, ('#f1f5f9', '#475569'))

        return format_html(
            '<span style="background:{};color:{};padding:6px 12px;border-radius:20px;font-weight:600;">{}</span>',
            bg, fg, obj.priority
        )

   list_filter = ('status', 'priority', 'category')

   search_fields = (
        'subject',
        'description',
        'customer__username',
    )

   readonly_fields = (
        'ticket_id',
        'created_at',
        'updated_at',
        'attachment_link',
    )
   exclude = ('attachment',)
   def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == 'assigned_to':
            kwargs['queryset'] = get_user_model().objects.filter(
                groups__name='Support Agents',
                is_active=True
            ).distinct()

        return super().formfield_for_foreignkey(
            db_field, request, **kwargs
        )


admin.site.site_header = "ResolveX Administration"
admin.site.site_title = "ResolveX Admin"
admin.site.index_title = "Complaint Management"

from .models import ComplaintFeedback


@admin.register(ComplaintFeedback)
class ComplaintFeedbackAdmin(admin.ModelAdmin):
    list_display = ('complaint', 'rating', 'comment', 'created_at')
    list_filter = ('rating', 'created_at')
    search_fields = ('complaint__id', 'comment')
    readonly_fields = ('complaint', 'rating', 'comment', 'created_at')

    def has_add_permission(self, request):
        return False

from .models import RefundRequest


@admin.register(RefundRequest)
class RefundRequestAdmin(admin.ModelAdmin):
    list_display = (
        'complaint',
        'request_type',
        'status',
        'created_at',
    )

    list_filter = ('request_type', 'status')

    search_fields = (
        'complaint__subject',
        'complaint__customer__username',
    )

    readonly_fields = (
        'complaint',
        'request_type',
        'reason',
        'created_at',
        'updated_at',
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

original_get_app_list = admin.site.get_app_list

def custom_get_app_list(request, app_label=None):
    app_list = original_get_app_list(request, app_label)

    order = {
        "Complaint": 0,
        "ComplaintFeedback": 1,
        "RefundRequest": 2,
    }

    for app in app_list:
        if app["app_label"] == "tickets":
            app["models"].sort(
                key=lambda m: order.get(m["object_name"], 99)
            )

    return app_list

admin.site.get_app_list = custom_get_app_list