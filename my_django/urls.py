"""
URL configuration for my_django project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin

from django.urls import path

from main import views
from main.views import index, logout_view, register, tape, article_detail, doctor_list, available_slots, \
    book_appointment, my_appointments, cancel_appointment, admin_appointments, admin_appointment_edit, \
    admin_appointment_cancel, category_detail, article_create


from django.contrib.auth import views as auth_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', index, name='index'),
    path('logout/', logout_view, name='logout'),
    path("login/", auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('register/', register, name='register'),
    path('tape/', tape, name='tape'),
    path('doctors/', doctor_list, name='doctor_list'),
    path('doctors/<int:doctor_id>/slots/', available_slots, name='available_slots'),
    path('doctors/<int:doctor_id>/book/', book_appointment, name='book_appointment'),
    path('appointments/', my_appointments, name='my_appointments'),
    path('appointments/<int:appointment_id>/cancel/', cancel_appointment, name='cancel_appointment'),
    path('staff/appointments/', admin_appointments, name='admin_appointments'),
    path('staff/appointments/<int:appointment_id>/edit/', admin_appointment_edit, name='admin_appointment_edit'),
    path('staff/appointments/<int:appointment_id>/cancel/', admin_appointment_cancel, name='admin_appointment_cancel'),
    path('category/<slug:slug>/', category_detail, name='category_detail'),
    path('article/create/', article_create, name='article_create'),
    path('article/<slug:slug>/', article_detail, name='article_detail'),
    path('moderate/comments/', views.moderate_comments, name='moderate_comments'),
    path('moderate/comment/<int:comment_id>/approve/', views.approve_comment, name='approve_comment'),
    path('moderate/comment/<int:comment_id>/delete/', views.delete_comment, name='delete_comment'),
    path('health/', views.health_diary, name='health_diary'),
    path('health/delete/<int:record_id>/', views.health_record_delete, name='health_record_delete'),
    path('dashboard/', views.admin_dashboard, name='admin_dashboard'),
]

