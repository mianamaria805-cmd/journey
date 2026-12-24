from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from journal import views as journal_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', journal_views.home, name='home'),
    path('accounts/', include('accounts.urls', namespace='accounts')),
    path('journal/', include('journal.urls', namespace='journal')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)