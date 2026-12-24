from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.contrib import messages
from django.shortcuts import render, redirect
from django.urls import reverse_lazy
from .forms import StudentRegistrationForm, CustomPasswordChangeForm


class CustomLoginView(LoginView):
    template_name = 'accounts/login.html'


@login_required
def logout_view(request):
    logout(request)
    return redirect('home')


def register_student(request):
    """Пункт 5: ученик регистрируется с данными, полученными на почту."""
    if request.method == 'POST':
        form = StudentRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Регистрация успешна. Смените пароль для конфиденциальности.')
            return redirect('journal:password_change')
    else:
        form = StudentRegistrationForm()
    return render(request, 'accounts/register.html', {'form': form})


class CustomPasswordChangeView(PasswordChangeView):
    template_name = 'accounts/password_change.html'
    form_class = CustomPasswordChangeForm
    success_url = reverse_lazy('journal:redirect_dashboard')

    def form_valid(self, form):
        response = super().form_valid(form)
        self.request.user.must_change_password = False
        self.request.user.save()
        messages.success(self.request, 'Пароль успешно изменён.')
        return response