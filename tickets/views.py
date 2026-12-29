from django.contrib import messages
from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from .forms import RegisterForm
from django.views.decorators.http import require_POST
from .models import TicketMessage, Notification
from .utils import send_ticket_email

def home(request):
    is_support_agent = (
        request.user.is_authenticated
        and request.user.groups.filter(
            name='Support Agents'
        ).exists()
    )

    return render(request, 'tickets/home.html', {
        'is_support_agent': is_support_agent
    })


def register(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('home')
    else:
        form = RegisterForm()

    return render(request, 'tickets/register.html', {'form': form})


def customer_login(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)

        if form.is_valid():
            user = form.get_user()
            login(request, user)

            if user.groups.filter(name='Support Agents').exists():
                return redirect('agent_dashboard')

            return redirect('customer_dashboard')
    else:
        form = AuthenticationForm(request)

    return render(request, 'tickets/login.html', {'form': form})

@require_POST
def customer_logout(request):
    logout(request)
    return redirect('home')
from django.contrib.auth.decorators import login_required
from .forms import ComplaintForm


from shop.models import Order
from django.shortcuts import get_object_or_404

from uuid import UUID, uuid4
from django.db import IntegrityError, transaction
from django.views.decorators.cache import never_cache

@never_cache
@login_required(login_url='login')
def submit_complaint(request):
    from django.contrib.auth import get_user_model
    from .models import Complaint, TicketActivity

    order = None
    order_id = request.GET.get('order_id')
    submission_token = uuid4()

    if order_id:
        order = get_object_or_404(
            Order,
            pk=order_id,
            customer=request.user
        )

    if request.method == 'POST':
        form = ComplaintForm(request.POST, request.FILES)

        try:
            submission_token = UUID(
                request.POST.get('submission_token', '')
            )
        except ValueError:
            form.add_error(None, 'Please submit the complaint again.')
        else:
            if Complaint.objects.filter(
                customer=request.user,
                submission_token=submission_token
            ).exists():
                return redirect('customer_dashboard')

            if form.is_valid():
                complaint = form.save(commit=False)
                complaint.customer = request.user
                complaint.order = order
                complaint.submission_token = submission_token

                agents = get_user_model().objects.filter(
                    groups__name='Support Agents',
                    is_active=True
                )

                if agents.exists():
                    complaint.assigned_to = min(
                        agents,
                        key=lambda agent: Complaint.objects.filter(
                            assigned_to=agent,
                            status__in=['Open', 'In Progress']
                        ).count()
                    )

                attachment = form.cleaned_data.get('attachment')
                complaint.attachment = ''

                try:
                    with transaction.atomic():
                        complaint.save(force_insert=True)

                        TicketActivity.objects.create(
                            complaint=complaint,
                            performed_by=request.user,
                            action='Complaint Created'
                        )

                        if attachment:
                            complaint.attachment = attachment
                            complaint.save(update_fields=['attachment'])

                except IntegrityError:
                    duplicates = Complaint.objects.filter(
                        submission_token=submission_token
                    )

                    if duplicates.filter(customer=request.user).exists():
                        return redirect('customer_dashboard')

                    if not duplicates.exists():
                        raise

                    submission_token = uuid4()
                    form.add_error(None, 'Please submit the complaint again.')

                else:
                    send_ticket_email(
                        complaint,
                        f"ResolveX - Complaint {complaint.ticket_id} Received",
                        f"Dear {request.user.username},\n\n"
                        f"Your complaint has been successfully registered.\n"
                        f"Ticket ID: {complaint.ticket_id}\n"
                        f"Subject: {complaint.subject}\n"
                        f"Status: {complaint.status}\n\n"
                        "Thank you,\nResolveX Support Team"
                    )

                    return redirect('customer_dashboard')
    else:
        form = ComplaintForm()

    return render(request, 'tickets/submit_complaint.html', {
        'form': form,
        'order': order,
        'submission_token': submission_token
    })
from .models import Complaint
from django.views.decorators.cache import never_cache
@never_cache
@login_required(login_url='login')
def customer_dashboard(request):
    complaints = Complaint.objects.filter(
        customer=request.user
    ).order_by('-created_at')

    context = {
        'complaints': complaints,
        'total': complaints.count(),
        'open_count': complaints.filter(status='Open').count(),
        'in_progress': complaints.filter(status='In Progress').count(),
        'resolved': complaints.filter(status='Resolved').count(),
        'closed': complaints.filter(status='Closed').count(),
        'unread_count': request.user.notifications.filter(is_read=False).count(),
    }

    return render(
        request,
        'tickets/customer_dashboard.html',
        context
    )
from django.http import HttpResponseForbidden, HttpResponseBadRequest
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST

@never_cache
@login_required(login_url='login')
def agent_dashboard(request):
    if not request.user.groups.filter(name='Support Agents').exists():
        return render(request,'403.html',status=403)

    complaints = Complaint.objects.filter(
        assigned_to=request.user
    ).order_by('-created_at')

    context = {
        'complaints': complaints,
        'total': complaints.count(),
        'open_count': complaints.filter(status='Open').count(),
        'in_progress': complaints.filter(status='In Progress').count(),
        'resolved': complaints.filter(status='Resolved').count(),
        'closed': complaints.filter(status='Closed').count(),
    }

    return render(request, 'tickets/agent_dashboard.html', context)


@login_required(login_url='login')
@require_POST
def update_ticket_status(request, pk):
    if not request.user.groups.filter(name='Support Agents').exists():
        return render(request,'403.html',status=403)

    complaint = get_object_or_404(
        Complaint,
        pk=pk,
        assigned_to=request.user
    )

    status = request.POST.get('status')

    if complaint.status in ['Open', 'In Progress'] and status in ['In Progress', 'Resolved']:
        if complaint.status != status:
            complaint.status = status
            complaint.save(update_fields=['status', 'updated_at'])
            from .models import TicketActivity

            TicketActivity.objects.create(
                complaint=complaint,
                performed_by=request.user,
                action=f"Status updated to {complaint.status}"
            )
            Notification.objects.create(
                user=complaint.customer,
                complaint=complaint,
                message=f"Ticket {complaint.ticket_id} status updated to {complaint.status}."
            )

            send_ticket_email(
                complaint,
                f"ResolveX - Ticket {complaint.ticket_id} Status Updated",
                f"Dear {complaint.customer.username},\n\n"
                f"Your complaint status has been updated.\n"
                f"Ticket ID: {complaint.ticket_id}\n"
                f"Subject: {complaint.subject}\n"
                f"Current Status: {complaint.status}\n\n"
                "Thank you,\nResolveX Support Team"
            )
        
    else:
        return HttpResponseBadRequest("Invalid status update")

    return redirect('agent_dashboard')

@login_required(login_url='login')
def ticket_details(request, pk):
    from .forms import FeedbackForm, RefundRequestForm
    from .models import ComplaintFeedback, RefundRequest

    complaint = get_object_or_404(
        Complaint,
        pk=pk,
        customer=request.user
    )

    feedback = ComplaintFeedback.objects.filter(
        complaint=complaint
    ).first()

    refund_request = RefundRequest.objects.filter(
        complaint=complaint
    ).first()

    can_give_feedback = (
        complaint.status in ['Resolved', 'Closed']
        and feedback is None
    )

    can_request_refund = (
        complaint.order_id is not None
        and complaint.order.customer_id == request.user.pk
        and complaint.status != 'Closed'
        and refund_request is None
    )

    form = FeedbackForm()
    refund_form = RefundRequestForm()

    if request.method == 'POST':
        form_type = request.POST.get('form_type', 'feedback')

        if form_type == 'refund':
            if not can_request_refund:
                return HttpResponseBadRequest(
                    "Refund request not allowed"
                )

            refund_form = RefundRequestForm(request.POST)

            if refund_form.is_valid():
                RefundRequest.objects.get_or_create(
                    complaint=complaint,
                    defaults=refund_form.cleaned_data
                )
                return redirect(request.path)

        elif form_type == 'feedback':
            if not can_give_feedback:
                return HttpResponseBadRequest(
                    "Feedback not allowed"
                )

            form = FeedbackForm(request.POST)

            if form.is_valid():
                feedback, created = ComplaintFeedback.objects.get_or_create(
                    complaint=complaint,
                    defaults=form.cleaned_data
                )

                if created:
                    from .models import TicketActivity

                    TicketActivity.objects.create(
                        complaint=complaint,
                        performed_by=request.user,
                        action="Feedback Submitted"
                    )

                return redirect(request.path)
               

        else:
            return HttpResponseBadRequest("Invalid request")

    stages = ['Open', 'In Progress', 'Resolved', 'Closed']

    context = {
        'complaint': complaint,
        'stages': stages,
        'current_stage': stages.index(complaint.status),
        'feedback': feedback,
        'feedback_form': form,
        'can_give_feedback': can_give_feedback,
        'refund_request': refund_request,
        'refund_form': refund_form,
        'can_request_refund': can_request_refund,
    }

    return render(
        request,
        'tickets/ticket_details.html',
        context
    )

from django.http import FileResponse, Http404, HttpResponseForbidden


@login_required(login_url='login')
def download_attachment(request, pk):
    complaint = get_object_or_404(Complaint, pk=pk)

    user = request.user

    if not (
        complaint.customer_id == user.id
        or (
            complaint.assigned_to_id == user.id
            and user.groups.filter(name='Support Agents').exists()
        )
        or user.is_superuser
        or (
            user.is_staff
            and user.has_perm('tickets.view_complaint')
        )
    ):
        return HttpResponseForbidden("Access denied.")

    if not complaint.attachment:
        raise Http404("Attachment not found.")

    try:
        return FileResponse(
            complaint.attachment.open('rb'),
            as_attachment=True
        )
    except FileNotFoundError:
        raise Http404("File not found.")

    from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction


@login_required(login_url='login')
@require_POST
@transaction.atomic
def manage_attachment(request, pk):
    complaint = get_object_or_404(
        Complaint.objects.select_for_update(),
        pk=pk,
        customer=request.user
    )

    if complaint.status not in ['Open', 'In Progress']:
        return HttpResponseForbidden(
            "Attachment editing is not allowed."
        )

    action = request.POST.get('action')
    old_name = complaint.attachment.name
    storage = complaint.attachment.storage

    if action == 'replace':
        new_file = request.FILES.get('attachment')

        if not new_file:
            messages.error(request, "Please select a file.")
            return redirect('ticket_details', pk=pk)

        try:
            field = Complaint._meta.get_field('attachment')
            field.run_validators(new_file)
        except ValidationError as error:
            messages.error(request, " ".join(error.messages))
            return redirect('ticket_details', pk=pk)

        complaint.attachment = new_file
        success_message = "Attachment updated successfully."

    elif action == 'remove':
        complaint.attachment = ''
        success_message = "Attachment removed successfully."

    else:
        return HttpResponseForbidden("Invalid action.")

    complaint.save(update_fields=['attachment', 'updated_at'])

    if old_name and old_name != complaint.attachment.name:
        transaction.on_commit(
            lambda: storage.delete(old_name),
            robust=True
        )

    messages.success(request, success_message)
    return redirect('ticket_details', pk=pk)
@login_required(login_url='login')
def ticket_chat(request, pk):
    complaint = get_object_or_404(Complaint, pk=pk)

    is_customer = complaint.customer_id == request.user.id

    is_agent = (
        complaint.assigned_to_id == request.user.id
        and request.user.groups.filter(
            name='Support Agents'
        ).exists()
    )

    if not (is_customer or is_agent):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied

    can_send = complaint.status in ['Open', 'In Progress']

    if request.method == 'POST':
        if not can_send:
            return HttpResponseForbidden("Chat is closed.")

        message = request.POST.get('message', '').strip()

        if not message or len(message) > 2000:
            messages.error(request, "Enter 1 to 2000 characters.")
        else:
            TicketMessage.objects.create(
                complaint=complaint,
                sender=request.user,
                message=message
            )

        return redirect('ticket_chat', pk=pk)

    return render(request, 'tickets/ticket_chat.html', {
        'complaint': complaint,
        'chat_messages': complaint.messages.select_related('sender').all(),
        'can_send': can_send,
        'is_agent': is_agent
    })

@login_required(login_url='login')
def admin_analytics(request):
    from django.db.models import Avg, Count
    from .models import ComplaintFeedback, RefundRequest

    if not request.user.is_superuser:
        return HttpResponseForbidden("Access denied.")

    context = {
        'total': Complaint.objects.count(),
        'open_count': Complaint.objects.filter(status='Open').count(),
        'in_progress': Complaint.objects.filter(status='In Progress').count(),
        'resolved': Complaint.objects.filter(status='Resolved').count(),
        'closed': Complaint.objects.filter(status='Closed').count(),

        'average_rating': ComplaintFeedback.objects.aggregate(
            average=Avg('rating')
        )['average'] or 0,

        'total_feedback': ComplaintFeedback.objects.count(),

        'refund_count': RefundRequest.objects.filter(
            request_type='Refund'
        ).count(),

        'replacement_count': RefundRequest.objects.filter(
            request_type='Replacement'
        ).count(),

        'categories': Complaint.objects.values(
            'category'
        ).annotate(total=Count('id')),
    }

    return render(
        request,
        'tickets/admin_analytics.html',
        context
    )

@login_required(login_url='login')
def notifications(request):
    from .models import Notification

    notifications = Notification.objects.filter(
        user=request.user
    )
    notifications.filter(is_read=False).update(is_read=True)

    return render(
        request,
        'tickets/notifications.html',
        {'notifications': notifications}
    )

@login_required(login_url='login')
@require_POST
def reopen_complaint(request, pk):
    from django.db import transaction
    from .models import TicketActivity, Notification

    with transaction.atomic():
        complaint = get_object_or_404(
            Complaint.objects.select_for_update(),
            pk=pk,
            customer=request.user
        )

        if complaint.status == 'Closed':
            from django.utils import timezone

            complaint.status = 'Open'
            complaint.reopened_at = timezone.now()
            complaint.save(
                update_fields=['status', 'reopened_at', 'updated_at']
            )

            TicketActivity.objects.create(
                complaint=complaint,
                performed_by=request.user,
                action='Complaint reopened by customer'
            )

            Notification.objects.create(
                user=request.user,
                complaint=complaint,
                message=f'Ticket {complaint.ticket_id} has been reopened.'
            )

    return redirect(f'/ticket/{pk}/')

@login_required(login_url='login')
def download_pdf_report(request):
    from django.http import HttpResponse, HttpResponseForbidden
    from django.utils import timezone
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer,
        Table, TableStyle
    )

    if not request.user.is_superuser:
        return HttpResponseForbidden("Access Denied")

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = (
        'attachment; filename="ResolveX_Report.pdf"'
    )
    response['Cache-Control'] = 'no-store'

    complaints = list(
        Complaint.objects.all().order_by('-created_at')
    )
    doc = SimpleDocTemplate(
        response,
        pagesize=A4,
        title="ResolveX Complaint Report",
        topMargin=36,
        bottomMargin=36,
        leftMargin=36,
        rightMargin=36
    )
    styles = getSampleStyleSheet()
    styles['Title'].textColor = colors.HexColor('#2563eb')
    elements = [
        Paragraph("ResolveX Complaint Report", styles['Title']),
        Spacer(1, 12),
        Paragraph(
            timezone.localtime().strftime(
                "Generated: %d %b %Y, %I:%M %p %Z"
            ),
            styles['Normal']
        ),
        Spacer(1, 12),
        Paragraph(
            f"Total Complaints: {len(complaints)}",
            styles['Heading2']
        ),
    ]

    for status in ['Open', 'In Progress', 'Resolved', 'Closed']:
        count = sum(c.status == status for c in complaints)
        elements.append(
            Paragraph(f"{status}: {count}", styles['Normal'])
        )

    elements.append(Spacer(1, 20))

    data = [['Ticket ID', 'Status', 'Priority', 'Category']]

    for complaint in complaints:
        data.append([
            complaint.ticket_id,
            complaint.status,
            complaint.priority,
            complaint.category
        ])

    table = Table(
        data,
        colWidths=[110, 110, 90, 110],
        repeatRows=1
    )

    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2563eb')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1),
         [colors.white, colors.HexColor('#eff6ff')]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.lightgrey),
    ]))

    elements.append(table)
    doc.build(elements)

    return response

@login_required(login_url='login')
def download_excel_report(request):
    from django.http import HttpResponse, HttpResponseForbidden
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment

    if not request.user.is_superuser:
        return HttpResponseForbidden("Access Denied")

    wb = Workbook()
    ws = wb.active
    ws.title = "Complaint Report"

    ws.append(["Ticket ID", "Status", "Priority", "Category"])

    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(
            fill_type="solid",
            fgColor="2563EB"
        )
        cell.alignment = Alignment(horizontal="center")

    complaints = Complaint.objects.all().order_by('-created_at')

    for complaint in complaints:
        ws.append([
            complaint.ticket_id,
            complaint.status,
            complaint.priority,
            complaint.category
        ])

    for column in ["A", "B", "C", "D"]:
        ws.column_dimensions[column].width = 22

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="ResolveX_Report.xlsx"'
    response["Cache-Control"] = "no-store"

    wb.save(response)
    return response

@login_required(login_url='login')
def agent_performance(request):
    from django.contrib.auth import get_user_model
    from django.http import HttpResponseForbidden

    if not request.user.is_superuser:
        return HttpResponseForbidden("Access Denied")

    agents = get_user_model().objects.filter(
        groups__name='Support Agents',
        is_active=True
    ).order_by('username')

    performance = []

    for agent in agents:
        tickets = Complaint.objects.filter(assigned_to=agent)

        total = tickets.count()
        opened = tickets.filter(status='Open').count()
        in_progress = tickets.filter(status='In Progress').count()
        resolved = tickets.filter(status='Resolved').count()
        closed = tickets.filter(status='Closed').count()

        rate = round((resolved + closed) / total * 100, 2) if total else 0

        performance.append({
            'agent': agent.username,
            'total': total,
            'opened': opened,
            'in_progress': in_progress,
            'resolved': resolved,
            'closed': closed,
            'rate': rate,
        })

    return render(request, 'tickets/agent_performance.html', {
        'performance': performance
    })