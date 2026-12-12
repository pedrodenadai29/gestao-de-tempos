from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path, re_path

from core.views import DirectLoginView, login_transition, protected_import_file

urlpatterns = [
    path('admin/', admin.site.urls),
    path('login/', DirectLoginView.as_view(), name='login'),
    path('login/transicao/', login_transition, name='login_transition'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('', include('core.urls')),
    re_path(r'^media/(?P<path>.*)$', protected_import_file, name='protected_import_file'),
]
