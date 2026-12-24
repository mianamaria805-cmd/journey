from django.db import models
from django.conf import settings


class Group(models.Model):
    name = models.CharField('Группа', max_length=50, unique=True)

    class Meta:
        verbose_name = 'Группа'
        verbose_name_plural = 'Группы'

    def __str__(self):
        return self.name


class Subject(models.Model):
    name = models.CharField('Предмет', max_length=100, unique=True)

    class Meta:
        verbose_name = 'Предмет'
        verbose_name_plural = 'Предметы'

    def __str__(self):
        return self.name


class TeacherProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='teacher_profile')
    subjects = models.ManyToManyField(Subject, blank=True, related_name='teachers')
    groups = models.ManyToManyField(Group, blank=True, related_name='teachers')

    def __str__(self):
        return self.user.full_name()


class ScheduleEntry(models.Model):
    DAY_CHOICES = [
        (0, 'Понедельник'), (1, 'Вторник'), (2, 'Среда'),
        (3, 'Четверг'), (4, 'Пятница'), (5, 'Суббота'),
    ]
    day = models.IntegerField('День недели', choices=DAY_CHOICES)
    start_time = models.TimeField('Начало')
    end_time = models.TimeField('Конец')
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name='schedule')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    teacher = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='schedule')
    room = models.CharField('Аудитория', max_length=20, blank=True)

    class Meta:
        ordering = ['day', 'start_time']
        verbose_name = 'Пара'
        verbose_name_plural = 'Расписание'

    def __str__(self):
        return f"{self.get_day_display()} {self.start_time} — {self.group} — {self.subject}"


class Grade(models.Model):
    GRADE_CHOICES = [(i, str(i)) for i in range(2, 6)]
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='grades')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    teacher = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='given_grades')
    value = models.IntegerField('Оценка', choices=GRADE_CHOICES)
    date = models.DateField('Дата')
    comment = models.CharField('Комментарий', max_length=200, blank=True)

    class Meta:
        ordering = ['-date']
        verbose_name = 'Оценка'
        verbose_name_plural = 'Оценки'


class Attendance(models.Model):
    STATUS_CHOICES = (
        ('present', '+'),
        ('absent', 'Н'),
        ('late', 'Н/Б'),
    )
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='attendance')
    schedule_entry = models.ForeignKey(ScheduleEntry, on_delete=models.CASCADE, related_name='attendance')
    date = models.DateField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='present')

    class Meta:
        unique_together = ('student', 'schedule_entry', 'date')
        verbose_name = 'Посещаемость'
        verbose_name_plural = 'Посещаемость'


class Homework(models.Model):
    SUBMISSION_CHOICES = (
        ('file', 'Сдать файлом'),
        ('oral', 'Ответить письменно на паре'),
    )
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='homeworks_given'
    )
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name='homeworks')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    students = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='homeworks_received'
    )
    title = models.CharField('Заголовок', max_length=200)
    description = models.TextField('Описание', blank=True)
    file = models.FileField('Файл от преподавателя', upload_to='homework/', blank=True, null=True)
    due_date = models.DateField('Срок сдачи', null=True, blank=True)
    submission_type = models.CharField(
        'Способ сдачи', max_length=10,
        choices=SUBMISSION_CHOICES, default='file'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Домашнее задание'
        verbose_name_plural = 'Домашние задания'


class HomeworkSubmission(models.Model):
    homework = models.ForeignKey(Homework, on_delete=models.CASCADE, related_name='submissions')
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='homework_submissions')
    file = models.FileField('Файл ответа', upload_to='homework_answers/')
    comment = models.CharField('Комментарий', max_length=300, blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('homework', 'student')
        verbose_name = 'Ответ на ДЗ'
        verbose_name_plural = 'Ответы на ДЗ'


class Debt(models.Model):
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='debts')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    description = models.CharField('Описание', max_length=200, blank=True)
    is_closed = models.BooleanField('Закрыта', default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Задолженность'
        verbose_name_plural = 'Задолженности'


class Appeal(models.Model):
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='appeals')
    message = models.TextField('Сообщение')
    created_at = models.DateTimeField(auto_now_add=True)
    is_reviewed = models.BooleanField('Рассмотрено', default=False)
    admin_comment = models.TextField('Комментарий администратора', blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Обращение'
        verbose_name_plural = 'Обращения'

class HomeSection(models.Model):
    SLUG_CHOICES = (
        ('schedule', 'Учебное расписание'),
        ('documents', 'Документы'),
        ('events', 'Мероприятия'),
        ('exams', 'Экзамены'),
    )
    slug = models.CharField('Код раздела', max_length=30, choices=SLUG_CHOICES, unique=True)
    title = models.CharField('Название', max_length=100)
    is_schedule = models.BooleanField('Показывать расписание', default=False)

    class Meta:
        verbose_name = 'Раздел главной'
        verbose_name_plural = 'Разделы главной'

    def __str__(self):
        return self.title


class HomeItem(models.Model):
    section = models.ForeignKey(HomeSection, on_delete=models.CASCADE, related_name='items')
    title = models.CharField('Заголовок', max_length=200, blank=True)
    text = models.TextField('Текст', blank=True)
    file = models.FileField('Файл', upload_to='home_files/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Запись раздела'
        verbose_name_plural = 'Записи разделов'

    def __str__(self):
        return self.title or f'Запись #{self.id}'