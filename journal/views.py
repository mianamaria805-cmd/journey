from datetime import date, timedelta, time
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.db.models import Q
from django.http import HttpResponse
from django.template.loader import render_to_string
from accounts.models import User
from django.db import transaction
from accounts.utils import create_user_and_send_credentials
from .models import (
    Group, Subject, ScheduleEntry, Grade, Attendance,
    Homework, HomeworkSubmission, Debt, Appeal, TeacherProfile,
    HomeSection, HomeItem,
)
from .forms import (
    GradeForm, HomeworkForm, AttendanceForm, AppealForm,
    ScheduleEntryForm, HomeworkSubmissionForm, DebtForm,
    HomeItemForm,
)


def weekday_name(num):
    names = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота', 'Воскресенье']
    return names[num] if 0 <= num < 7 else ''


def weekday_to_django_weekday(num):
    return num + 2 if num < 6 else 1


def group_schedule_by_day(entries):
    days = [
        (0, 'Понедельник'), (1, 'Вторник'), (2, 'Среда'),
        (3, 'Четверг'), (4, 'Пятница'), (5, 'Суббота'),
    ]
    grouped = {}
    for day_num, day_name in days:
        day_entries = [e for e in entries if e.day == day_num]
        if day_entries:
            grouped[day_name] = sorted(day_entries, key=lambda x: x.start_time)
    return grouped


def home(request):
    sections = list(HomeSection.objects.prefetch_related('items').all())
    if not sections:
        defaults = [
            ('schedule', 'Учебное расписание', True),
            ('banner', 'Баннер', False),
            ('documents', 'Документы', False),
            ('events', 'Мероприятия', False),
            ('exams', 'Экзамены', False),
        ]
        for slug, title, is_sched in defaults:
            HomeSection.objects.get_or_create(slug=slug, defaults={'title': title, 'is_schedule': is_sched})
        sections = list(HomeSection.objects.prefetch_related('items').all())

    # если раздел banner ещё не создан — создадим
    banner_section = HomeSection.objects.filter(slug='banner').prefetch_related('items').first()
    if not banner_section:
        banner_section = HomeSection.objects.create(slug='banner', title='Баннер', is_schedule=False)

    # на главной баннер не выводим в списке аккордеонов
    sections_without_banner = [s for s in sections if s.slug != 'banner']

    schedule_by_day = {}
    for s in sections_without_banner:
        if s.is_schedule:
            schedule_by_day[s.id] = group_schedule_by_day(
                ScheduleEntry.objects.all().select_related('group', 'subject', 'teacher')
            )

    return render(request, 'home.html', {
        'sections': sections_without_banner,
        'schedule_by_day': schedule_by_day,
        'banner_items': banner_section.items.all(),
    })
@login_required
def redirect_dashboard(request):
    if request.user.role == 'student':
        return redirect('journal:student_dashboard')
    if request.user.role == 'teacher':
        return redirect('journal:teacher_dashboard')
    return redirect('journal:admin_dashboard')


# ---------- УЧЕНИК ----------

@login_required
def student_dashboard(request):
    if request.user.role != 'student':
        return redirect('journal:redirect_dashboard')
    user = request.user
    today = timezone.now().weekday()
    schedule = ScheduleEntry.objects.filter(group=user.group, day=today).select_related('subject', 'teacher')
    grades = Grade.objects.filter(student=user).select_related('subject', 'teacher')[:20]
    debts = Debt.objects.filter(student=user, is_closed=False).select_related('subject')
    homeworks = Homework.objects.filter(students=user).select_related('subject', 'teacher')
    teachers = User.objects.filter(role='teacher', teacher_profile__groups=user.group).distinct()
    subjects = Subject.objects.filter(scheduleentry__group=user.group).distinct()
    appeal_form = AppealForm()
    return render(request, 'journal/student_dashboard.html', {
        'schedule': schedule, 'grades': grades, 'debts': debts,
        'homeworks': homeworks, 'teachers': teachers, 'subjects': subjects,
        'appeal_form': appeal_form,
    })


@login_required
def student_journal(request):
    if request.user.role != 'student':
        return redirect('journal:redirect_dashboard')
    user = request.user

    subjects = list(Subject.objects.filter(scheduleentry__group=user.group).distinct().order_by('name'))
    grades_qs = Grade.objects.filter(student=user).select_related('subject')
    attendance_qs = Attendance.objects.filter(student=user).select_related('schedule_entry__subject')

    existing_ids = {s.id for s in subjects}
    for g in grades_qs:
        if g.subject_id not in existing_ids:
            subjects.append(g.subject)
            existing_ids.add(g.subject_id)
    for a in attendance_qs:
        subj = a.schedule_entry.subject
        if subj.id not in existing_ids:
            subjects.append(subj)
            existing_ids.add(subj.id)

    subjects.sort(key=lambda s: s.name)

    dates_set = set()
    for g in grades_qs:
        dates_set.add(g.date)
    for a in attendance_qs:
        dates_set.add(a.date)
    dates = sorted(dates_set)

    rows = []
    for subj in subjects:
        cells = []
        for d in dates:
            grade_val = None
            for g in grades_qs:
                if g.subject_id == subj.id and g.date == d:
                    grade_val = g.value
                    break
            att_val = None
            for a in attendance_qs:
                if a.schedule_entry.subject_id == subj.id and a.date == d:
                    att_val = a.status
                    break
            cells.append({'date': d, 'grade': grade_val, 'att': att_val})
        rows.append({'subject': subj, 'cells': cells})

    return render(request, 'journal/student_journal.html', {
        'subjects': subjects,
        'dates': dates,
        'rows': rows,
    })


@login_required
def student_debts(request):
    if request.user.role != 'student':
        return redirect('journal:redirect_dashboard')
    debts = Debt.objects.filter(student=request.user).select_related('subject')
    return render(request, 'journal/debts.html', {'debts': debts})


@login_required
def student_homeworks(request):
    if request.user.role != 'student':
        return redirect('journal:redirect_dashboard')
    homeworks = Homework.objects.filter(students=request.user).select_related('subject', 'teacher')
    submissions = {s.homework_id: s for s in HomeworkSubmission.objects.filter(student=request.user)}

    hw_list = []
    for h in homeworks:
        hw_list.append({
            'homework': h,
            'submission': submissions.get(h.id),
        })

    return render(request, 'journal/homework_list.html', {
        'hw_list': hw_list,
    })


@login_required
def submit_homework(request, homework_id):
    if request.user.role != 'student':
        return redirect('journal:redirect_dashboard')
    homework = get_object_or_404(Homework, id=homework_id, students=request.user)
    existing = HomeworkSubmission.objects.filter(homework=homework, student=request.user).first()
    if request.method == 'POST':
        form = HomeworkSubmissionForm(request.POST, request.FILES, instance=existing)
        if form.is_valid():
            submission = form.save(commit=False)
            submission.homework = homework
            submission.student = request.user
            submission.save()
            messages.success(request, 'Ответ отправлен.')
            return redirect('journal:student_homeworks')
    else:
        form = HomeworkSubmissionForm(instance=existing)
    return render(request, 'journal/homework_submit.html', {
        'homework': homework, 'form': form, 'existing': existing,
    })


@login_required
def student_teachers_subjects(request):
    if request.user.role != 'student':
        return redirect('journal:redirect_dashboard')
    teachers = User.objects.filter(role='teacher', teacher_profile__groups=request.user.group).distinct()
    subjects = Subject.objects.filter(scheduleentry__group=request.user.group).distinct()
    return render(request, 'journal/teachers_subjects.html', {'teachers': teachers, 'subjects': subjects})


@login_required
def create_appeal(request):
    if request.method == 'POST' and request.user.role == 'student':
        form = AppealForm(request.POST)
        if form.is_valid():
            appeal = form.save(commit=False)
            appeal.student = request.user
            appeal.save()
            messages.success(request, 'Обращение отправлено администратору.')
    return redirect('journal:student_dashboard')


# ---------- УЧИТЕЛЬ ----------

@login_required
def teacher_dashboard(request):
    if request.user.role != 'teacher':
        return redirect('journal:redirect_dashboard')
    profile = request.user.teacher_profile
    today = timezone.now().weekday()
    schedule = ScheduleEntry.objects.filter(teacher=request.user, day=today).select_related('group', 'subject')
    groups = profile.groups.all()
    return render(request, 'journal/teacher_dashboard.html', {
        'schedule': schedule, 'groups': groups,
    })


@login_required
def teacher_journal_select(request):
    if request.user.role != 'teacher':
        return redirect('journal:redirect_dashboard')
    groups = request.user.teacher_profile.groups.all()
    entries = ScheduleEntry.objects.filter(
        teacher=request.user
    ).select_related('group', 'subject').order_by('day', 'start_time')
    return render(request, 'journal/teacher_journal_select.html', {
        'groups': groups, 'entries': entries,
    })


@login_required
def teacher_journal(request, entry_id):
    if request.user.role != 'teacher':
        return redirect('journal:redirect_dashboard')
    entry = get_object_or_404(ScheduleEntry, id=entry_id, teacher=request.user)
    students = list(User.objects.filter(role='student', group=entry.group).order_by('last_name', 'first_name'))

    today = date.today()
    dates = []
    d = today
    while len(dates) < 10:
        if d.weekday() == entry.day:
            dates.append(d)
        d -= timedelta(days=1)
    dates = sorted(dates)

    if request.method == 'POST':
        with transaction.atomic():
            for st in students:
                for d in dates:
                    date_key = d.strftime('%Y-%m-%d')
                    val = request.POST.get(f'cell_{st.id}_{date_key}', '')

                    if val in ('2', '3', '4', '5'):
                        Grade.objects.update_or_create(
                            student=st, subject=entry.subject, teacher=request.user,
                            date=d,
                            defaults={'value': int(val), 'comment': ''}
                        )
                        Attendance.objects.filter(student=st, schedule_entry=entry, date=d).delete()
                    elif val in ('present', 'absent', 'late'):
                        Attendance.objects.update_or_create(
                            student=st, schedule_entry=entry, date=d,
                            defaults={'status': val}
                        )
                        Grade.objects.filter(
                            student=st, subject=entry.subject, teacher=request.user, date=d
                        ).delete()
                    else:
                        Grade.objects.filter(
                            student=st, subject=entry.subject, teacher=request.user, date=d
                        ).delete()
                        Attendance.objects.filter(student=st, schedule_entry=entry, date=d).delete()

        messages.success(request, 'Журнал сохранён.')
        return redirect('journal:teacher_journal', entry_id=entry.id)
    grades_qs = Grade.objects.filter(
        subject=entry.subject, teacher=request.user,
        student__in=students, date__in=dates
    )
    att_qs = Attendance.objects.filter(
        schedule_entry=entry, student__in=students, date__in=dates
    )

    rows = []
    for st in students:
        cells = []
        for d in dates:
            val = ''
            for g in grades_qs:
                if g.student_id == st.id and g.date == d:
                    val = str(g.value)
                    break
            if not val:
                for a in att_qs:
                    if a.student_id == st.id and a.date == d:
                        val = a.status
                        break
            cells.append({'date': d, 'value': val})
        rows.append({'student': st, 'cells': cells})

    return render(request, 'journal/journal_detail.html', {
        'entry': entry,
        'dates': dates,
        'rows': rows,
    })


@login_required
def teacher_add_grade(request):
    if request.user.role != 'teacher':
        return redirect('journal:redirect_dashboard')
    if request.method == 'POST':
        form = GradeForm(request.POST, teacher=request.user)
        if form.is_valid():
            grade = form.save(commit=False)
            grade.teacher = request.user
            grade.save()
            messages.success(request, 'Оценка выставлена.')
            return redirect('journal:teacher_dashboard')
    else:
        form = GradeForm(teacher=request.user)
    return render(request, 'journal/journal_detail.html', {'form': form})


@login_required
def teacher_create_homework(request):
    if request.user.role != 'teacher':
        return redirect('journal:redirect_dashboard')
    if request.method == 'POST':
        form = HomeworkForm(request.POST, request.FILES, teacher=request.user)
        if form.is_valid():
            hw = form.save(commit=False)
            hw.teacher = request.user
            hw.save()
            form.save_m2m()
            messages.success(request, 'Задание выдано.')
            return redirect('journal:teacher_dashboard')
    else:
        form = HomeworkForm(teacher=request.user)
    return render(request, 'journal/homework_create.html', {'form': form})


@login_required
def teacher_homework_submissions(request, homework_id):
    if request.user.role != 'teacher':
        return redirect('journal:redirect_dashboard')
    hw = get_object_or_404(Homework, id=homework_id, teacher=request.user)
    submissions = hw.submissions.select_related('student').all()
    return render(request, 'journal/homework_submissions.html', {
        'homework': hw, 'submissions': submissions,
    })


@login_required
def teacher_homeworks(request):
    if request.user.role != 'teacher':
        return redirect('journal:redirect_dashboard')
    homeworks = Homework.objects.filter(teacher=request.user).select_related(
        'group', 'subject'
    ).prefetch_related('submissions', 'students')

    hw_list = []
    for hw in homeworks:
        total_students = hw.students.count()
        submitted_count = hw.submissions.count()
        hw_list.append({
            'homework': hw,
            'total_students': total_students,
            'submitted_count': submitted_count,
        })

    return render(request, 'journal/teacher_homeworks.html', {'hw_list': hw_list})


@login_required
def teacher_debts(request):
    if request.user.role != 'teacher':
        return redirect('journal:redirect_dashboard')

    teacher = request.user
    groups = teacher.teacher_profile.groups.all()
    subjects = teacher.teacher_profile.subjects.all()

    group_id = request.GET.get('group')
    debts = Debt.objects.filter(
        subject__in=subjects,
        student__group__in=groups,
    ).select_related('student', 'subject').order_by('-created_at')

    if group_id:
        debts = debts.filter(student__group_id=group_id)

    if request.method == 'POST':
        form = DebtForm(request.POST, teacher=teacher)
        if form.is_valid():
            form.save()
            messages.success(request, 'Задолженность добавлена.')
            return redirect('journal:teacher_debts')
    else:
        form = DebtForm(teacher=teacher)

    return render(request, 'journal/teacher_debts.html', {
        'form': form,
        'debts': debts,
        'groups': groups,
        'selected_group': group_id or '',
    })


@login_required
def teacher_close_debt(request, debt_id):
    if request.user.role != 'teacher':
        return redirect('journal:redirect_dashboard')
    debt = get_object_or_404(Debt, id=debt_id)
    if debt.subject not in request.user.teacher_profile.subjects.all():
        messages.error(request, 'Нет доступа к этой задолженности.')
        return redirect('journal:teacher_debts')
    debt.is_closed = True
    debt.save()
    messages.success(request, 'Задолженность закрыта.')
    return redirect('journal:teacher_debts')


@login_required
def teacher_delete_debt(request, debt_id):
    if request.user.role != 'teacher':
        return redirect('journal:redirect_dashboard')
    debt = get_object_or_404(Debt, id=debt_id)
    if debt.subject not in request.user.teacher_profile.subjects.all():
        messages.error(request, 'Нет доступа к этой задолженности.')
        return redirect('journal:teacher_debts')
    debt.delete()
    messages.success(request, 'Задолженность удалена.')
    return redirect('journal:teacher_debts')


# ---------- АДМИН ----------

def is_admin(user):
    return user.is_authenticated and user.role == 'admin'


@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    return render(request, 'journal/admin_dashboard.html', {
        'groups': Group.objects.all(),
        'subjects': Subject.objects.all(),
        'students': User.objects.filter(role='student'),
        'teachers': User.objects.filter(role='teacher'),
    })

@login_required
@user_passes_test(is_admin)
def admin_home_content(request):
    for slug, title, is_sched in [
        ('schedule', 'Учебное расписание', True),
        ('banner', 'Баннер', False),
        ('documents', 'Документы', False),
        ('events', 'Мероприятия', False),
        ('exams', 'Экзамены', False),
    ]:
        HomeSection.objects.get_or_create(slug=slug, defaults={'title': title, 'is_schedule': is_sched})
    sections = HomeSection.objects.all()
    if request.method == 'POST':
        form = HomeItemForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Запись добавлена на главную.')
            return redirect('journal:admin_home_content')
    else:
        form = HomeItemForm()

    items = HomeItem.objects.select_related('section').all()
    return render(request, 'journal/home_content.html', {
        'form': form,
        'sections': sections,
        'items': items,
    })


@login_required
@user_passes_test(is_admin)
def admin_home_item_delete(request, item_id):
    item = get_object_or_404(HomeItem, id=item_id)
    item.delete()
    messages.success(request, 'Запись удалена.')
    return redirect('journal:admin_home_content')



@login_required
@user_passes_test(is_admin)
def admin_create_schedule(request):
    if request.method == 'POST':
        form = ScheduleEntryForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            day = cd['day']
            start = cd['start_time']
            end = cd['end_time']
            group = cd['group']
            teacher = cd['teacher']
            room = (cd.get('room') or '').strip()

            conflicts = []

            # 1. Пересечение по времени у группы
            group_conflict = ScheduleEntry.objects.filter(
                day=day, group=group,
                start_time__lt=end, end_time__gt=start
            ).select_related('subject')
            for c in group_conflict:
                conflicts.append(
                    f"У группы {group.name} уже есть пара {c.start_time.strftime('%H:%M')}–"
                    f"{c.end_time.strftime('%H:%M')} ({c.subject})"
                )

            # 2. Пересечение по времени у преподавателя
            teacher_conflict = ScheduleEntry.objects.filter(
                day=day, teacher=teacher,
                start_time__lt=end, end_time__gt=start
            ).select_related('group', 'subject')
            for c in teacher_conflict:
                conflicts.append(
                    f"У преподавателя {teacher.short_name()} уже есть пара "
                    f"{c.start_time.strftime('%H:%M')}–{c.end_time.strftime('%H:%M')} "
                    f"({c.group}, {c.subject})"
                )

            # 3. Пересечение по аудитории
            if room:
                room_conflict = ScheduleEntry.objects.filter(
                    day=day, room=room,
                    start_time__lt=end, end_time__gt=start
                ).select_related('group', 'subject', 'teacher')
                for c in room_conflict:
                    conflicts.append(
                        f"Аудитория {room} занята в это время: {c.group}, {c.subject}, "
                        f"{c.teacher.short_name()} "
                        f"({c.start_time.strftime('%H:%M')}–{c.end_time.strftime('%H:%M')})"
                    )

            if conflicts:
                for msg in conflicts:
                    messages.error(request, msg)
                messages.error(request, 'Пара не добавлена из-за конфликта в расписании.')
            else:
                form.save()
                messages.success(request, 'Пара добавлена в расписание.')
                return redirect('journal:admin_create_schedule')
    else:
        form = ScheduleEntryForm()
    entries = ScheduleEntry.objects.all().select_related('group', 'subject', 'teacher')
    return render(request, 'journal/schedule.html', {'form': form, 'entries': entries})


@login_required
@user_passes_test(is_admin)
def admin_expel_student(request, student_id):
    student = get_object_or_404(User, id=student_id, role='student')
    student.delete()
    messages.success(request, 'Ученик отчислен.')
    return redirect('journal:admin_dashboard')


@login_required
@user_passes_test(is_admin)
def admin_attendance(request):
    students = User.objects.filter(role='student').order_by('last_name', 'first_name')
    student_id = request.GET.get('student')
    filter_type = request.GET.get('filter_type', 'month')
    filter_value = request.GET.get('filter_value', '')
    filter_day = request.GET.get('filter_day', '')
    selected_student = None
    days_list = []
    if student_id:
        selected_student = User.objects.filter(id=student_id, role='student').first()
        if selected_student:
            qs = Attendance.objects.filter(student=selected_student).select_related(
                'schedule_entry', 'schedule_entry__subject', 'schedule_entry__teacher'
            ).order_by('-date', 'schedule_entry__start_time')
            if filter_type == 'day' and filter_day != '':
                weekday = int(filter_day)
                qs = qs.filter(date__week_day=weekday_to_django_weekday(weekday))
            elif filter_type == 'month' and filter_value:
                year, month = map(int, filter_value.split('-'))
                qs = qs.filter(date__year=year, date__month=month)
            records_by_date = {}
            for r in qs:
                records_by_date.setdefault(r.date, []).append(r)
            # даты от новых к старым
            for d in sorted(records_by_date.keys(), reverse=True):
                days_list.append({
                    'date': d,
                    'weekday': weekday_name(d.weekday()),
                    'records': records_by_date[d],
                })
    context = {
        'students': students,
        'selected_student': selected_student,
        'days': days_list,
        'filter_type': filter_type,
        'filter_value': filter_value,
        'filter_day': filter_day,
        'days_of_week': [
            (0, 'Понедельник'), (1, 'Вторник'), (2, 'Среда'),
            (3, 'Четверг'), (4, 'Пятница'), (5, 'Суббота'),
        ],
        'current_month': timezone.now().strftime('%Y-%m'),
    }
    return render(request, 'journal/attendance.html', context)
@login_required
@user_passes_test(is_admin)
def admin_credentials(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        patronymic = request.POST.get('patronymic', '')
        role = request.POST.get('role', 'student')
        group_id = request.POST.get('group')
        group = Group.objects.filter(id=group_id).first() if group_id else None
        if email and first_name and last_name:
            create_user_and_send_credentials(email, first_name, last_name, patronymic, role, group)
            messages.success(request, f'Данные отправлены на {email}.')
        else:
            messages.error(request, 'Заполните обязательные поля.')
    return render(request, 'journal/credentials.html', {
        'groups': Group.objects.all(),
        'users': User.objects.all(),
    })


@login_required
@user_passes_test(is_admin)
def admin_messages(request):
    appeals = Appeal.objects.select_related('student').all()
    if request.method == 'POST':
        appeal_id = request.POST.get('appeal_id')
        comment = request.POST.get('admin_comment', '')
        appeal = get_object_or_404(Appeal, id=appeal_id)
        appeal.admin_comment = comment
        appeal.is_reviewed = True
        appeal.save()
        messages.success(request, 'Обращение рассмотрено.')
    return render(request, 'journal/messages.html', {'appeals': appeals})


@login_required
@user_passes_test(is_admin)
def admin_documents(request):
    """Вкладка выходных документов: поиск и выбор ученика."""
    students = User.objects.filter(role='student').order_by('last_name', 'first_name')
    query = request.GET.get('q', '').strip()
    if query:
        students = students.filter(
            Q(last_name__icontains=query) |
            Q(first_name__icontains=query) |
            Q(patronymic__icontains=query) |
            Q(group__name__icontains=query)
        )
    return render(request, 'journal/documents.html', {
        'students': students,
        'query': query,
    })


@login_required
@user_passes_test(is_admin)
def admin_document_view(request, student_id, doc_type):
    student = get_object_or_404(User, id=student_id, role='student')

    grades = Grade.objects.filter(student=student).select_related('subject')
    att = Attendance.objects.filter(student=student)

    by_subject = {}
    for g in grades:
        s = by_subject.setdefault(g.subject.name, {'values': [], 'count': 0})
        s['values'].append(g.value)
        s['count'] += 1

    subject_stats = []
    for name, info in by_subject.items():
        avg = sum(info['values']) / len(info['values']) if info['values'] else 0
        subject_stats.append({
            'subject': name,
            'avg': round(avg, 2),
            'count': info['count'],
        })
    subject_stats.sort(key=lambda x: x['subject'])

    att_stats = {
        'present': att.filter(status='present').count(),
        'absent': att.filter(status='absent').count(),
        'late': att.filter(status='late').count(),
        'total': att.count(),
    }

    events_section = HomeSection.objects.filter(slug='events').first()
    events = list(events_section.items.all()) if events_section else []

    all_values = [g.value for g in grades]
    overall_avg = round(sum(all_values) / len(all_values), 2) if all_values else 0

    html = render_to_string('journal/document_doc.html', {
        'student': student,
        'doc_type': doc_type,
        'subject_stats': subject_stats,
        'att_stats': att_stats,
        'events': events,
        'overall_avg': overall_avg,
        'today': date.today(),
    })

    response = HttpResponse(html, content_type='application/msword')
    response['Content-Disposition'] = (
        f'attachment; filename="document_{student.id}_{doc_type}.doc"'
    )
    return response

@login_required
@user_passes_test(is_admin)
def admin_home_item_edit(request, item_id):
    """Редактирование существующей записи раздела (включая баннер)."""
    item = get_object_or_404(HomeItem, id=item_id)
    if request.method == 'POST':
        form = HomeItemForm(request.POST, request.FILES, instance=item)
        if form.is_valid():
            form.save()
            messages.success(request, 'Запись обновлена.')
            return redirect('journal:admin_home_content')
    else:
        form = HomeItemForm(instance=item)
    return render(request, 'journal/home_item_edit.html', {
        'form': form,
        'item': item,
    })