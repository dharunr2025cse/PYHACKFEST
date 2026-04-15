from django.urls import path
from . import views

urlpatterns = [
    path('', views.unified_dashboard, name='overview'),
]
