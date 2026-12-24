import random
import string
from django.core.mail import send_mail
from django.conf import settings
from .models import User


def generate_password(length=10):
    alphabet = string.ascii_letters + string.digits
    return ''.join(random.choice(alphabet) for _ in range(length))


def create_user_and_send_credentials(email, first_name, last_name, patronymic, role, group=None):
    """Пункт 4: админ выдаёт логин и пароль и отправляет на почту."""
    password = generate_password()
    user = User(
        username=email,
        email=email,
        first_name=first_name,
        last_name=last_name,
        patronymic=patronymic,
        role=role,
        group=group,
        must_change_password=(role == 'student'),
    )
    user.set_password(password)
    user.save()

    subject = 'Доступ к электронному журналу'
    message = (
        f"Здравствуйте, {first_name}!\n\n"
        f"Ваш логин: {email}\n"
        f"Ваш пароль: {password}\n\n"
        f"Войдите в личный кабинет: {settings.LOGIN_URL}"
    )
    send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [email], fail_silently=True)
    return user