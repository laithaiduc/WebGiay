from django.contrib.auth.decorators import login_required
from django.urls import path
from . import views

urlpatterns = [
    path("", login_required(views.room), name="closet"),
    path("community/", views.explore, name="explore"),
    path("room/<uuid:key>/", views.room, name="showroom"),
    path("room/<uuid:key>/look/<uuid:look>/", views.room, name="shared_look"),
    path("room/<uuid:key>/<slug:action>/", views.social, name="social"),
    path("photo/<int:pk>/", views.photo, name="closet_photo"),
    path("wrapped/<int:year>/", views.wrapped, name="wrapped"),
    path("receive/<int:pk>/", views.confirm, name="receive"),
    path("action/<slug:action>/", views.mutate, name="closet_action"),
]
