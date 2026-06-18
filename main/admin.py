from django.contrib import admin

from main.models import *

admin.site.register(Category)
admin.site.register(PatientProfile)
admin.site.register(Doctor)
admin.site.register(Article)
admin.site.register(DoctorSchedule)
admin.site.register(Appointment)

from .models import Comment

@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('id', 'author', 'article', 'created_at', 'is_approved')
    list_filter = ('is_approved', 'created_at')
    search_fields = ('author__username', 'article__title', 'text')
    actions = ['approve_comments']

    def approve_comments(self, request, queryset):
        queryset.update(is_approved=True)
        self.message_user(request, f"{queryset.count()} отзывов одобрено.")
    approve_comments.short_description = "Одобрить выбранные отзывы"

    fieldsets = (
        (None, {'fields': ('article', 'author', 'text')}),
        ('Статус', {'fields': ('is_approved',)}),
    )