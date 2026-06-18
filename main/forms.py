from datetime import datetime

from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django import forms
from django.forms import ModelForm
from django.utils import timezone


from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
import re

from main.models import Appointment


class RegisterForm(UserCreationForm):

    # noinspection PyTypeChecker
    class Meta:
        model = User
        fields = ["username", "password1", "password2", "fio", "phone", "email"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update({"class": "form-control"})
        self.fields["password1"].widget.attrs.update({"class": "form-control"})
        self.fields["password2"].widget.attrs.update({"class": "form-control"})
        self.fields["fio"].widget.attrs.update({"class": "form-control"})
        self.fields["phone"].widget.attrs.update({"class": "form-control"})
        self.fields["email"].widget.attrs.update({"class": "form-control"})


    fio = forms.CharField(label="ФИО", max_length=100)
    phone = forms.CharField(
        label="Телефон",
        max_length=20,
        validators=[
            RegexValidator(
                regex=r'^(\+7|8)?[\s\-]?\(?[0-9]{3}\)?[\s\-]?[0-9]{3}[\s\-]?[0-9]{2}[\s\-]?[0-9]{2}$',
                message='Введите корректный российский номер телефона (например, +7 123 456-78-90 или 89123456789)'
            )
        ]
    )
    email = forms.EmailField(label="Email", required=True)

    class Meta:
        model = User
        fields = ["username", "password1", "password2", "fio", "phone", "email"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Применяем класс form-control ко всем полям
        for field_name, field in self.fields.items():
            field.widget.attrs.update({"class": "form-control"})
            self.fields['username'].help_text = None

        self.fields['password2'].help_text = "Повторите пароль для подтверждения."

    def clean_fio(self):
        fio = self.cleaned_data.get('fio', '').strip()
        if not fio:
            raise ValidationError("ФИО обязательно для заполнения.")
        # Проверка: только русские буквы, пробелы и дефисы
        if not re.match(r'^[А-Яа-яЁё\s\-]+$', fio):
            raise ValidationError("ФИО может содержать только буквы русского алфавита, пробелы и дефисы.")
        parts = fio.split()
        if len(parts) < 2:
            raise ValidationError("Укажите хотя бы фамилию и имя (например, Иванов Иван).")
        if len(parts) > 3:
            raise ValidationError("ФИО не может содержать более трёх слов.")
        return fio

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '').strip()
        if not phone:
            raise ValidationError("Телефон обязателен для заполнения.")
        # Нормализация: убираем лишние символы, приводим к единому формату
        digits = re.sub(r'\D', '', phone)
        if len(digits) == 11 and digits[0] in ('7', '8'):
            normalized = '+7' + digits[1:] if digits[0] == '8' else '+' + digits
        elif len(digits) == 10:
            # если написали 9031234567 (без кода страны)
            normalized = '+7' + digits
        else:
            raise ValidationError("Номер телефона должен содержать 10 или 11 цифр.")
        # Проверка на уникальность телефона в базе (если у вас поле phone в PatientProfile уникальное)
        # Но у нас phone_number в PatientProfile не обязательно уникальный, поэтому можно пропустить.
        # Если хотите уникальность, раскомментируйте блок ниже.
        # from .models import PatientProfile
        # if PatientProfile.objects.filter(phone_number=normalized).exists():
        #     raise ValidationError("Пользователь с таким телефоном уже зарегистрирован.")
        return normalized

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip()
        if not email:
            raise ValidationError("Email обязателен для заполнения.")
        # Проверка на уникальность email
        if User.objects.filter(email=email).exists():
            raise ValidationError("Пользователь с таким email уже зарегистрирован.")
        return email

    def clean_username(self):
        username = self.cleaned_data.get('username', '').strip()
        if not username:
            raise ValidationError("Логин обязателен.")
        # Проверка на уникальность логина (UserCreationForm уже проверяет, но можно добавить)
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError("Пользователь с таким логином уже существует.")
        # Дополнительные ограничения на логин
        if len(username) < 3:
            raise ValidationError("Логин должен содержать не менее 3 символов.")
        if not re.match(r'^[a-zA-Z0-9_]+$', username):
            raise ValidationError("Логин может содержать только латинские буквы, цифры и символ подчёркивания.")
        return username

    def clean_password2(self):
        password1 = self.cleaned_data.get('password1')
        password2 = self.cleaned_data.get('password2')
        if password1 and password2 and password1 != password2:
            raise ValidationError("Пароли не совпадают.")
        # Дополнительная проверка сложности пароля
        if password1 and len(password1) < 8:
            raise ValidationError("Пароль должен содержать не менее 8 символов.")
        if password1 and password1.isdigit():
            raise ValidationError("Пароль не может состоять только из цифр.")
        # Проверка на распространённые пароли
        common_passwords = ['password', '12345678', 'qwerty123', 'admin123', 'qwerty123']
        if password1 and password1.lower() in common_passwords:
            raise ValidationError("Пароль слишком простой. Выберите более надёжный пароль.")
        return password2


class AppointmentForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ['date', 'time', 'notes']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'time': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        self.doctor = kwargs.pop('doctor')
        self.patient = kwargs.pop('patient')
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        date = cleaned_data.get('date')
        time = cleaned_data.get('time')

        if date and time:
            # Проверяем, свободен ли слот
            if Appointment.objects.filter(
                    doctor=self.doctor,
                    date=date,
                    time=time,
                    status__in=['scheduled', 'completed']
            ).exists():
                raise forms.ValidationError('Это время уже занято. Выберите другое.')

            # Проверяем, что время не в прошлом
            slot_datetime = datetime.combine(date, time)
            # Делаем datetime aware, если USE_TZ=True
            if timezone.is_naive(slot_datetime):
                slot_datetime = timezone.make_aware(slot_datetime)

            if slot_datetime < timezone.now():
                raise forms.ValidationError('Нельзя записаться на прошедшее время.')

        return cleaned_data


class AdminAppointmentForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ['doctor', 'patient', 'date', 'time', 'status', 'notes']
        widgets = {
            'doctor': forms.Select(attrs={'class': 'form-select'}),
            'patient': forms.Select(attrs={'class': 'form-select'}),
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'time': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'notes': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
        }
        labels = {
            'doctor': 'Врач',
            'patient': 'Пациент',
            'date': 'Дата',
            'time': 'Время',
            'status': 'Статус',
            'notes': 'Комментарий',
        }

    def clean(self):
        cleaned_data = super().clean()
        doctor = cleaned_data.get('doctor')
        date = cleaned_data.get('date')
        time = cleaned_data.get('time')
        instance = self.instance

        if doctor and date and time:
            # Проверяем, свободен ли слот (исключая текущую заявку)
            conflicting = Appointment.objects.filter(
                doctor=doctor,
                date=date,
                time=time,
                status__in=['scheduled', 'completed']
            ).exclude(id=instance.id).exists()

            if conflicting:
                raise forms.ValidationError('Это время уже занято другим пациентом. Выберите другое.')

            # Проверка на прошедшее время (нельзя перенести в прошлое)
            slot_datetime = datetime.combine(date, time)
            if timezone.is_naive(slot_datetime):
                slot_datetime = timezone.make_aware(slot_datetime)
            if slot_datetime < timezone.now():
                raise forms.ValidationError('Нельзя перенести заявку на прошедшее время.')

        return cleaned_data


from django import forms
from .models import Article, Category, Doctor

class ArticleCreateForm(forms.ModelForm):
    class Meta:
        model = Article
        fields = ['title', 'slug', 'author', 'category', 'short_description', 'content', 'featured_image', 'is_published']  # tags удалён
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Введите заголовок статьи'}),
            'slug': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'заголовок-статьи'}),
            'author': forms.Select(attrs={'class': 'form-select'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'short_description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Краткое описание для карточки'}),
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 10, 'placeholder': 'Основной текст статьи'}),
            'featured_image': forms.FileInput(attrs={'class': 'form-control'}),
            'is_published': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'title': 'Заголовок',
            'slug': 'URL-идентификатор',
            'author': 'Автор (врач)',
            'category': 'Категория',
            'short_description': 'Краткое описание',
            'content': 'Полный текст',
            'featured_image': 'Изображение',
            'is_published': 'Опубликовать сразу',
        }
        help_texts = {
            'slug': 'Если оставить пустым, будет сгенерирован автоматически из заголовка.',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['author'].queryset = Doctor.objects.all()
        self.fields['category'].queryset = Category.objects.all()
        # self.fields['tags'].queryset = Tag.objects.all()  <- УДАЛИТЬ ЭТУ СТРОКУ
        self.fields['category'].empty_label = '-- Выберите категорию --'
        self.fields['author'].empty_label = '-- Выберите автора --'

from .models import Comment

class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['text']
        widgets = {
            'text': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Напишите ваш комментарий к статье...'
            }),
        }
        labels = {'text': 'Ваш комментарий'}



from .models import HealthRecord

class HealthRecordForm(forms.ModelForm):
    class Meta:
        model = HealthRecord
        fields = ['date', 'weight', 'systolic', 'diastolic', 'pulse',
                  'blood_sugar', 'well_being', 'sleep_hours', 'notes']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'weight': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1'}),
            'systolic': forms.NumberInput(attrs={'class': 'form-control'}),
            'diastolic': forms.NumberInput(attrs={'class': 'form-control'}),
            'pulse': forms.NumberInput(attrs={'class': 'form-control'}),
            'blood_sugar': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1'}),
            'well_being': forms.Select(attrs={'class': 'form-select'}),
            'sleep_hours': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1'}),
            'notes': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
        }
        labels = {
            'systolic': 'Систолическое (верхнее)',
            'diastolic': 'Диастолическое (нижнее)',
            'blood_sugar': 'Сахар крови (ммоль/л)',
            'well_being': 'Самочувствие',
            'sleep_hours': 'Длительность сна (часы)',
        }