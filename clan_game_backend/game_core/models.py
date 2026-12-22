# game_core/models.py
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import datetime


class PlayerProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    town_hall_level = models.PositiveIntegerField(default=1)
    gold = models.BigIntegerField(default=5000)
    elixir = models.BigIntegerField(default=0)
    clan_name = models.CharField(max_length=50, blank=True)

    # Server-side resource generation tracking
    last_resource_update = models.DateTimeField(auto_now=True)
    last_gold_generation = models.DateTimeField(null=True, blank=True)
    last_elixir_generation = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.user.username


class Building(models.Model):
    BUILDING_TYPES = [
        ('town_hall', 'Town Hall'),
        ('cannon', 'Cannon'),
        ('archer_tower', 'Archer Tower'),
        ('gold_mine', 'Gold Mine'),
        ('elixir_pump', 'Elixir Pump'),
        ('wall', 'Wall'),
    ]

    player = models.ForeignKey(
        PlayerProfile, on_delete=models.CASCADE, related_name='buildings')
    building_type = models.CharField(max_length=20, choices=BUILDING_TYPES)
    level = models.PositiveIntegerField(default=1)

    # Position (percentages 0-100)
    x_position = models.FloatField(default=50.0)
    y_position = models.FloatField(default=50.0)

    is_upgrading = models.BooleanField(default=False)
    upgrade_finish_time = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    # Server-side producer tracking
    last_resource_generated = models.DateTimeField(null=True, blank=True)
    stored_resources = models.BigIntegerField(
        default=0)  # Resources waiting to be collected

    def __str__(self):
        return f"{self.building_type} Lvl{self.level} ({self.player.user.username})"
