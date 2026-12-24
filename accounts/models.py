from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLE_CHOICES = (
        ('student', 'Ученик'),
        ('teacher', 'Учитель'),
        ('admin', 'Администратор'),
    )
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='student')
    patronymic = models.CharField('Отчество', max_length=100, blank=True)
    email = models.EmailField('Email', unique=True)
    first_name = models.CharField('Имя', max_length=100)
    last_name = models.CharField('Фамилия', max_length=100)
    must_change_password = models.BooleanField(default=False)
    group = models.ForeignKey(
        'journal.Group', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='students'
    )

    REQUIRED_FIELDS = ['email', 'first_name', 'last_name', 'role']

    def full_name(self):
        """Пункт 8: полное имя или инициалы."""
        return f"{self.last_name} {self.first_name} {self.patronymic}".strip()

    def short_name(self):
        initials = ''
        if self.first_name:
            initials += f"{self.first_name[0]}."
        if self.patronymic:
            initials += f"{self.patronymic[0]}."
        return f"{self.last_name} {initials}".strip()

    def save(self, *args, **kwargs):
        if self.role == 'admin':
            self.is_staff = True
            self.is_superuser = True
        super().save(*args, **kwargs)