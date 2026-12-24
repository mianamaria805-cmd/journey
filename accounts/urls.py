from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('login/', views.CustomLoginView.as_view(), name='login'),
    path('logout/', views.logout_view, name='logout'),
    #path('register/', views.register_student, name='register'),
    path('password-change/', views.CustomPasswordChangeView.as_view(), name='password_change'),
]