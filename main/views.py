
from django.contrib.auth import logout, login
from django.contrib.auth.models import User
from django.db.models import Q
from .forms import AdminAppointmentForm
from main.forms import RegisterForm
from main.models import PatientProfile,  Doctor, Category
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from datetime import datetime, timedelta
from .models import DoctorSchedule, Appointment
from .forms import AppointmentForm
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import redirect
from django.contrib import messages
from django.utils.text import slugify
from .forms import ArticleCreateForm



# Create your views here.
def index(request):
    latest_articles = Article.objects.filter(is_published=True).order_by('-created_at')[:6]
    categories = Category.objects.all()[:6]  # для блока категорий
    doctors_count = Doctor.objects.count()   # для счётчика врачей
    return render(request, 'index.html', {
        'latest_articles': latest_articles,
        'categories': categories,
        'doctors_count': doctors_count,
    })



def logout_view(request):
    logout(request)
    return redirect('index')


from django.db.models import Count, Q

from main.models import Category


def tape(request):
    articles = Article.objects.filter(is_published=True)
    categories = Category.objects.all()

    # Получаем выбранную категорию из GET-параметра
    category_slug = request.GET.get('category')
    if category_slug:
        articles = articles.filter(category__slug=category_slug)

    return render(request, 'tape.html', {
        'articles': articles,
        'categories': categories,
        'selected_category': category_slug
    })



def register(request):
    if request.method == "POST":
        # create a form instance and populate it with data from the request:
        form = RegisterForm(request.POST)
        # check whether it's valid:
        if form.is_valid():
            user = form.save()

            fio = request.POST['fio']
            phone = request.POST['phone']

            profile = PatientProfile()
            profile.user = user
            profile.phone = phone
            profile.fio = fio
            profile.save()

            login(request, user)
            return redirect('index')

    else:
        form = RegisterForm()

    context = {'form': form}
    return render(request, "register.html", context)




def article(request):
    # Фильтруем статьи: например, по категории "Профилактика" и опубликованные
    articles = article.objects.filter(
        is_published=True
    )
    return render(request, 'tape.html', {'articles': articles})


from django.shortcuts import render, get_object_or_404
from .models import Article

from .forms import CommentForm

def article_detail(request, slug):
    article = get_object_or_404(Article, slug=slug, is_published=True)
    comments = article.comments.filter(is_approved=True)  # только одобренные

    if request.method == 'POST' and request.user.is_authenticated:
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.article = article
            comment.author = request.user
            comment.save()
            messages.success(request, 'Ваш отзыв отправлен на модерацию и появится после проверки администратором.')
            return redirect('article_detail', slug=article.slug)
    else:
        form = CommentForm()

    return render(request, 'article_detail.html', {
        'article': article,
        'comments': comments,
        'form': form,
    })


@login_required
def doctor_list(request):
    """Список всех врачей."""
    doctors = Doctor.objects.all()
    return render(request, 'doctor_list.html', {'doctors': doctors})


@login_required
def available_slots(request, doctor_id):
    doctor = get_object_or_404(Doctor, id=doctor_id)
    schedules = DoctorSchedule.objects.filter(doctor=doctor, is_active=True)

    start_date = timezone.now().date()
    end_date = start_date + timedelta(days=7)

    slots = []
    current_date = start_date
    while current_date <= end_date:
        weekday = current_date.weekday()
        day_schedules = schedules.filter(
            Q(day_of_week=weekday) | Q(specific_date=current_date)
        )
        for sch in day_schedules:
            # Создаем datetime с часовым поясом
            slot_start = datetime.combine(current_date, sch.start_time)
            slot_end = datetime.combine(current_date, sch.end_time)

            # Делаем объекты aware (если они еще naive)
            if timezone.is_naive(slot_start):
                slot_start = timezone.make_aware(slot_start)
            if timezone.is_naive(slot_end):
                slot_end = timezone.make_aware(slot_end)

            # Генерируем слоты
            while slot_start + sch.slot_duration <= slot_end:
                is_booked = Appointment.objects.filter(
                    doctor=doctor,
                    date=current_date,
                    time=slot_start.time(),
                    status__in=['scheduled', 'completed']
                ).exists()

                # Теперь можно безопасно сравнивать с timezone.now()
                if not is_booked and slot_start > timezone.now():
                    slots.append({
                        'date': current_date,
                        'time': slot_start.time(),
                        'datetime': slot_start,
                    })
                slot_start += sch.slot_duration
        current_date += timedelta(days=1)

    slots.sort(key=lambda x: x['datetime'])
    return render(request, 'available_slots.html', {
        'doctor': doctor,
        'slots': slots,
    })

@login_required
def book_appointment(request, doctor_id):
    """Форма подтверждения записи."""
    doctor = get_object_or_404(Doctor, id=doctor_id)
    if request.method == 'POST':
        form = AppointmentForm(request.POST, doctor=doctor, patient=request.user)
        if form.is_valid():
            appointment = form.save(commit=False)
            appointment.patient = request.user
            appointment.doctor = doctor
            appointment.save()
            messages.success(request, 'Вы успешно записались на приём!')
            return redirect('my_appointments')
    else:
        date_str = request.GET.get('date')
        time_str = request.GET.get('time')
        initial = {}
        if date_str and time_str:
            initial = {'date': date_str, 'time': time_str}
        form = AppointmentForm(doctor=doctor, patient=request.user, initial=initial)
    return render(request, 'book_appointment.html', {
        'form': form,
        'doctor': doctor,
    })

@login_required
def my_appointments(request):
    """Список записей текущего пациента."""
    appointments = Appointment.objects.filter(patient=request.user).order_by('-date', '-time')
    return render(request, 'my_appointments.html', {'appointments': appointments})

@login_required
def cancel_appointment(request, appointment_id):
    """Отмена записи пациентом."""
    appointment = get_object_or_404(Appointment, id=appointment_id, patient=request.user)
    if appointment.status == 'scheduled':
        appointment.status = 'cancelled'
        appointment.save()
        messages.info(request, 'Запись отменена.')
    else:
        messages.error(request, 'Нельзя отменить запись в текущем статусе.')
    return redirect('my_appointments')




@staff_member_required
def admin_appointments(request):
    """Список всех заявок для администратора."""
    appointments = Appointment.objects.all().order_by('-date', '-time')
    return render(request, 'admin_appointments.html', {'appointments': appointments})

@staff_member_required
def admin_appointment_edit(request, appointment_id):
    """Редактирование заявки (перенос, изменение статуса)."""
    appointment = get_object_or_404(Appointment, id=appointment_id)
    if request.method == 'POST':
        form = AdminAppointmentForm(request.POST, instance=appointment)
        if form.is_valid():
            form.save()
            messages.success(request, 'Заявка успешно обновлена.')
            return redirect('admin_appointments')
    else:
        form = AdminAppointmentForm(instance=appointment)
    return render(request, 'admin_appointment_edit.html', {
        'form': form,
        'appointment': appointment,
    })

@staff_member_required
def admin_appointment_cancel(request, appointment_id):
    """Отмена заявки администратором."""
    appointment = get_object_or_404(Appointment, id=appointment_id)
    if appointment.status == 'scheduled':
        appointment.status = 'cancelled'
        appointment.save()
        messages.info(request, 'Заявка отменена.')
    else:
        messages.error(request, 'Нельзя отменить заявку в текущем статусе.')
    return redirect('admin_appointments')

def category_detail(request, slug):
    category = get_object_or_404(Category, slug=slug)
    articles = Article.objects.filter(category=category, is_published=True)
    return render(request, 'category_detail.html', {
        'category': category,
        'articles': articles,
    })


@staff_member_required
def article_create(request):
    if request.method == 'POST':
        form = ArticleCreateForm(request.POST, request.FILES)
        if form.is_valid():
            article = form.save(commit=False)
            # Если slug не заполнен, генерируем из title
            if not article.slug:
                article.slug = slugify(article.title)
            article.save()
            # Сохраняем связи ManyToMany (теги)
            form.save_m2m()
            messages.success(request, 'Статья успешно создана!')
            return redirect('article_detail', slug=article.slug)
    else:
        form = ArticleCreateForm()
    return render(request, 'article_create.html', {'form': form})



from django.contrib.admin.views.decorators import staff_member_required
from .models import Comment
from django.shortcuts import get_object_or_404, redirect

@staff_member_required
def moderate_comments(request):
    """Страница модерации отзывов"""
    comments = Comment.objects.all().order_by('-created_at')
    return render(request, 'moderate_comments.html', {'comments': comments})

@staff_member_required
def approve_comment(request, comment_id):
    """Одобрение отзыва"""
    comment = get_object_or_404(Comment, id=comment_id)
    comment.is_approved = True
    comment.save()
    messages.success(request, f'Отзыв от {comment.author.username} одобрен.')
    return redirect('moderate_comments')

@staff_member_required
def delete_comment(request, comment_id):
    """Удаление отзыва"""
    comment = get_object_or_404(Comment, id=comment_id)
    author = comment.author.username
    comment.delete()
    messages.success(request, f'Отзыв от {author} удалён.')
    return redirect('moderate_comments')


from .models import HealthRecord
from .forms import HealthRecordForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse


@login_required
def health_diary(request):
    """Дневник здоровья: список записей + форма добавления"""
    records = HealthRecord.objects.filter(patient=request.user).order_by('-date')

    if request.method == 'POST':
        form = HealthRecordForm(request.POST)
        if form.is_valid():
            record = form.save(commit=False)
            record.patient = request.user
            # Если запись на эту дату уже есть – обновляем
            existing = HealthRecord.objects.filter(patient=request.user, date=record.date).first()
            if existing:
                # копируем поля из формы в существующую запись
                for field in ['weight', 'systolic', 'diastolic', 'pulse', 'blood_sugar',
                              'well_being', 'sleep_hours', 'notes']:
                    setattr(existing, field, getattr(record, field))
                existing.save()
                messages.success(request, f'Запись за {record.date} обновлена.')
            else:
                record.save()
                messages.success(request, f'Запись за {record.date} добавлена.')
            return redirect('health_diary')
    else:
        form = HealthRecordForm()

    # Для графиков передадим данные за последние 30 дней
    from datetime import timedelta
    last_month = timezone.now().date() - timedelta(days=30)
    recent_records = records.filter(date__gte=last_month).order_by('date')

    # Подготовим данные для Chart.js
    dates = [r.date.strftime('%d.%m') for r in recent_records]
    weights = [float(r.weight) if r.weight else None for r in recent_records]
    systolic_list = [r.systolic if r.systolic else None for r in recent_records]
    diastolic_list = [r.diastolic if r.diastolic else None for r in recent_records]
    pulse_list = [r.pulse if r.pulse else None for r in recent_records]
    sugar_list = [float(r.blood_sugar) if r.blood_sugar else None for r in recent_records]

    context = {
        'records': records,
        'form': form,
        'dates': dates,
        'weights': weights,
        'systolic_list': systolic_list,
        'diastolic_list': diastolic_list,
        'pulse_list': pulse_list,
        'sugar_list': sugar_list,
    }
    return render(request, 'health_diary.html', context)


@login_required
def health_record_delete(request, record_id):
    """Удалить запись дневника"""
    record = get_object_or_404(HealthRecord, id=record_id, patient=request.user)
    date = record.date
    record.delete()
    messages.info(request, f'Запись за {date} удалена.')
    return redirect('health_diary')





@staff_member_required
def admin_dashboard(request):
    # 1. Общие метрики
    total_patients = User.objects.filter(is_staff=False, is_superuser=False).count()
    total_doctors = Doctor.objects.count()
    total_appointments = Appointment.objects.count()
    total_articles = Article.objects.filter(is_published=True).count()

    # 2. Статусы записей для круговой диаграммы
    status_stats = Appointment.objects.values('status').annotate(count=Count('status'))
    status_labels = dict(Appointment.STATUS_CHOICES)
    # Формируем списки для передачи в шаблон
    status_labels_list = [status_labels[item['status']] for item in status_stats]
    status_counts_list = [item['count'] for item in status_stats]

    # 3. Динамика записей за последние 30 дней
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=30)

    appointments_by_day = Appointment.objects.filter(
        date__gte=start_date,
        date__lte=end_date
    ).extra(
        select={'day': "strftime('%%Y-%%m-%%d', date)"}
    ).values('day').annotate(count=Count('id')).order_by('day')

    chart_dates = []
    chart_counts = []
    for item in appointments_by_day:
        chart_dates.append(item['day'][5:10])  # 'MM-DD'
        chart_counts.append(item['count'])

    # 4. Популярные статьи (по количеству комментариев)
    popular_articles = Article.objects.filter(
        is_published=True
    ).annotate(
        comments_count=Count('comments')
    ).filter(
        comments_count__gt=0
    ).order_by('-comments_count')[:5]

    # 5. Загруженность врачей
    busy_doctors = Doctor.objects.annotate(
        appointment_count=Count('appointments', filter=Q(appointments__status='scheduled'))
    ).filter(
        appointment_count__gt=0
    ).order_by('-appointment_count')[:5]

    context = {
        'total_patients': total_patients,
        'total_doctors': total_doctors,
        'total_appointments': total_appointments,
        'total_articles': total_articles,
        'status_labels_list': status_labels_list,
        'status_counts_list': status_counts_list,
        'chart_dates': chart_dates,
        'chart_counts': chart_counts,
        'popular_articles': popular_articles,
        'busy_doctors': busy_doctors,
    }
    return render(request, 'admin_dashboard.html', context)
