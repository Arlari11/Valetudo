from django.contrib.auth.models import User
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from datetime import datetime, timedelta
from django.utils import timezone




class PatientProfile(models.Model):
    """Профиль пациента (доп. информация)."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='patient_profile')
    date_of_birth = models.DateField(null=True, blank=True)
    phone_number = models.CharField(max_length=15, blank=True)
    # Медицинские интересы (ManyToMany на справочник заболеваний/тегов)

class Doctor(models.Model):
    """Модель врача (не пользователь)."""
    first_name = models.CharField(max_length=100, verbose_name="Имя")
    last_name = models.CharField(max_length=100, verbose_name="Фамилия")
    specialization = models.CharField(max_length=200, verbose_name="Специализация")
    bio = models.TextField(verbose_name="Биография", blank=True)
    photo = models.ImageField(upload_to='doctors/', blank=True, null=True)

    class Meta:
        ordering = ['last_name', 'first_name']

    def __str__(self):
        return f"{self.last_name} {self.first_name} ({self.specialization})"

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}"


class Category(models.Model):
    """Категории материалов (например: Кардиология, Диабет, Питание)."""
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    icon = models.ImageField(upload_to='icons/', blank=True)  # Для иконки в меню

    class Meta:
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name


class Article(models.Model):
    """Статья или образовательный материал."""
    title = models.CharField(max_length=300)
    slug = models.SlugField(unique=True)
    author = models.ForeignKey(Doctor, on_delete=models.SET_NULL, null=True, related_name='articles')
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name='articles')


    # Контент
    short_description = models.TextField(max_length=500, help_text="Краткое описание для карточки статьи")
    content = models.TextField(
        verbose_name="Полный текст статьи")  # Или использовать RichTextUploadingField из CKEditor

    # Медиа
    featured_image = models.ImageField(upload_to='articles/', blank=True, null=True)

    # Мета-информация
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_published = models.BooleanField(default=False)
    views_count = models.PositiveIntegerField(default=0, editable=False)  # Счетчик просмотров

    def __str__(self):
        return self.title

class DoctorSchedule(models.Model):
    """Расписание работы врача."""
    doctor = models.ForeignKey(
        Doctor,
        on_delete=models.CASCADE,
        related_name='schedules'
    )
    DAYS_OF_WEEK = [
        (0, 'Понедельник'),
        (1, 'Вторник'),
        (2, 'Среда'),
        (3, 'Четверг'),
        (4, 'Пятница'),
        (5, 'Суббота'),
        (6, 'Воскресенье'),
    ]
    day_of_week = models.IntegerField(choices=DAYS_OF_WEEK, null=True, blank=True,
                                      help_text="Для регулярного еженедельного расписания")
    specific_date = models.DateField(null=True, blank=True,
                                     help_text="Для разовых дней (например, праздничный приём)")
    start_time = models.TimeField()
    end_time = models.TimeField()
    slot_duration = models.DurationField(default=timedelta(minutes=30),
                                         help_text="Длительность одного приёма")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['doctor', 'day_of_week', 'start_time']

    def clean(self):
        if self.day_of_week is None and self.specific_date is None:
            raise ValidationError('Должен быть указан либо день недели, либо конкретная дата.')
        if self.start_time >= self.end_time:
            raise ValidationError('Время начала должно быть меньше времени окончания.')

    def __str__(self):
        if self.day_of_week is not None:
            day_name = self.get_day_of_week_display()
            return f"{self.doctor} - {day_name} {self.start_time}-{self.end_time}"
        else:
            return f"{self.doctor} - {self.specific_date} {self.start_time}-{self.end_time}"


class Appointment(models.Model):
    """Запись пациента к врачу."""
    STATUS_CHOICES = [
        ('scheduled', 'Запланирован'),
        ('completed', 'Проведён'),
        ('cancelled', 'Отменён пациентом'),
        ('no_show', 'Пациент не явился'),
    ]
    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='appointments'
    )
    doctor = models.ForeignKey(
        Doctor,
        on_delete=models.CASCADE,
        related_name='appointments'
    )
    date = models.DateField()
    time = models.TimeField()
    duration = models.DurationField(default=timedelta(minutes=30))
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='scheduled')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    notes = models.TextField(blank=True, help_text="Комментарий пациента")

    class Meta:
        ordering = ['date', 'time']


    def clean(self):
        from django.utils import timezone
        from datetime import datetime
        # Проверка, что дата и время не в прошлом (для новых записей)
        if self.date < timezone.now().date():
            raise ValidationError('Нельзя записаться на прошедшую дату.')
        if self.date == timezone.now().date() and self.time < timezone.now().time():
            raise ValidationError('Нельзя записаться на прошедшее время.')

    def __str__(self):
        return f"{self.patient.get_full_name() or self.patient.username} к {self.doctor} на {self.date} {self.time}"

class Comment(models.Model):
    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='comments')
    text = models.TextField(max_length=2000, verbose_name="Текст отзыва")
    created_at = models.DateTimeField(auto_now_add=True)
    is_approved = models.BooleanField(default=False, help_text="Одобрен администратором")
    likes = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Отзыв"
        verbose_name_plural = "Отзывы"

    def __str__(self):
        return f"Отзыв от {self.author.username} на {self.article.title}"




class HealthRecord(models.Model):
    """Дневник здоровья пациента"""
    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='health_records'
    )
    date = models.DateField(verbose_name="Дата", default=timezone.now)
    weight = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True, verbose_name="Вес (кг)")
    systolic = models.PositiveSmallIntegerField(null=True, blank=True, verbose_name="Давление (верхнее)")
    diastolic = models.PositiveSmallIntegerField(null=True, blank=True, verbose_name="Давление (нижнее)")
    pulse = models.PositiveSmallIntegerField(null=True, blank=True, verbose_name="Пульс (уд/мин)")
    blood_sugar = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True, verbose_name="Сахар (ммоль/л)")
    well_being = models.CharField(
        max_length=20,
        choices=[
            ('excellent', 'Отлично'),
            ('good', 'Хорошо'),
            ('normal', 'Нормально'),
            ('poor', 'Плохо'),
            ('very_poor', 'Очень плохо'),
        ],
        blank=True,
        verbose_name="Самочувствие"
    )
    sleep_hours = models.DecimalField(max_digits=3, decimal_places=1, null=True, blank=True, verbose_name="Сон (часы)")
    notes = models.TextField(blank=True, verbose_name="Заметки")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date']
        unique_together = ('patient', 'date')  # одна запись на день
        verbose_name = "Запись дневника"
        verbose_name_plural = "Дневник здоровья"

    def __str__(self):
        return f"{self.patient.username} - {self.date}"


