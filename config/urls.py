from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path
from django.views.generic import RedirectView

from apps.accounts.views import register
from apps.inspections.video import upload_video, video_file, video_status
from apps.inspections.views import demo

urlpatterns = [
    path('admin/', admin.site.urls),
    path('demo/', demo, name='demo'),
    path('demo/video/', upload_video, name='upload_video'),
    path('demo/video/status/', video_status, name='video_status'),
    path('demo/video/file/', video_file, name='video_file'),
    path('login/', auth_views.LoginView.as_view(), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('register/', register, name='register'),
    path('deals/', include('apps.deals.urls')),
    path('', RedirectView.as_view(pattern_name='deals:list')),
]