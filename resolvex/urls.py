from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from tickets import views
from tickets import api_views
from shop import views as shop_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('login/', views.customer_login, name='login'),
    path('logout/', views.customer_logout, name='logout'),
    path('submit-complaint/', views.submit_complaint, name='submit_complaint'),
    path('dashboard/', views.customer_dashboard, name='customer_dashboard'),
    path('agent-dashboard/', views.agent_dashboard, name='agent_dashboard'),
    path('update-ticket/<int:pk>/', views.update_ticket_status, name='update_ticket_status'),
    path('ticket/<int:pk>/',views.ticket_details,name='ticket_details'),
    path('attachment/<int:pk>/', views.download_attachment, name='download_attachment'),
    path('manage-attachment/<int:pk>/', views.manage_attachment, name='manage_attachment'),
    path('api/complaints/', api_views.ComplaintListAPI.as_view(), name='api_complaints'),
    path('api/complaints/create/', api_views.ComplaintCreateAPI.as_view(), name='api_create_complaint'),
    path('shop/', shop_views.shop_home, name='shop_home'),
    path('shop/order/<int:pk>/', shop_views.place_order, name='place_order'),
    path('shop/my-orders/', shop_views.my_orders, name='my_orders'),
    path('ticket-chat/<int:pk>/', views.ticket_chat, name='ticket_chat'),
    path('admin-analytics/', views.admin_analytics, name='admin_analytics'),
    path('notifications/', views.notifications, name='notifications'),
    path('reopen-complaint/<int:pk>/', views.reopen_complaint, name='reopen_complaint'),
    path('download-pdf-report/', views.download_pdf_report, name='download_pdf_report'),
    path('download-excel-report/', views.download_excel_report, name='download_excel_report'),
    path('agent-performance/', views.agent_performance, name='agent_performance'),

    path('password-reset/',
         auth_views.PasswordResetView.as_view(
             template_name='tickets/password_reset.html'),
         name='password_reset'),

    path('password-reset/done/',
         auth_views.PasswordResetDoneView.as_view(
             template_name='tickets/password_reset_done.html'),
         name='password_reset_done'),

    path('password-reset-confirm/<uidb64>/<token>/',
         auth_views.PasswordResetConfirmView.as_view(
             template_name='tickets/password_reset_confirm.html'),
         name='password_reset_confirm'),

    path('password-reset-complete/',
         auth_views.PasswordResetCompleteView.as_view(
             template_name='tickets/password_reset_complete.html'),
         name='password_reset_complete'),
]
