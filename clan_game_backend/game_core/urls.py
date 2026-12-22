from django.urls import path
from . import views

urlpatterns = [
    path("", views.game_index, name="game_index"),
    path("build/", views.build_building, name="build_building"),
    path(
        "upgrade/<int:building_id>/",
        views.upgrade_building,
        name="upgrade_building",
    ),
    path("produce-resources/", views.collect_resources, name="produce_resources"),
]
