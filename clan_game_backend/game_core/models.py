
from django.db import models, transaction
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator


class PlayerProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="player_profile"
    )

    town_hall_level = models.PositiveIntegerField(
        default=1,
        validators=[
            MinValueValidator(1),
            MaxValueValidator(10)
        ]
    )

    gold = models.BigIntegerField(default=5000)
    elixir = models.BigIntegerField(default=0)
    clan_name = models.CharField(max_length=50, blank=True)

    last_resource_update = models.DateTimeField(
        default=timezone.now
    )

    last_gold_generation = models.DateTimeField(
        null=True,
        blank=True
    )

    last_elixir_generation = models.DateTimeField(
        null=True,
        blank=True
    )

    def __str__(self):
        return self.user.username

    class Meta:
        verbose_name = "Player Profile"
        verbose_name_plural = "Player Profiles"


class Building(models.Model):

    BUILDING_TYPES = [
        ("town_hall", "Town Hall"),
        ("builder_hut", "Builder Hut"),

        ("gold_mine", "Gold Mine"),
        ("gold_storage", "Gold Storage"),

        ("elixir_pump", "Elixir Pump"),
        ("elixir_storage", "Elixir Storage"),

        ("cannon", "Cannon"),
        ("archer_tower", "Archer Tower"),
        ("wizard_tower", "Wizard Tower"),
        ("air_defense", "Air Defense"),
        ("mortar", "Mortar"),
        ("hidden_tesla", "Hidden Tesla"),

        ("wall", "Wall"),
        ("bomb", "Bomb"),
        ("spring_trap", "Spring Trap"),

        ("barracks", "Barracks"),
        ("army_camp", "Army Camp"),
        ("clan_castle", "Clan Castle"),
        ("laboratory", "Laboratory"),
    ]

    player = models.ForeignKey(
        PlayerProfile,
        on_delete=models.CASCADE,
        related_name="buildings"
    )

    building_type = models.CharField(
        max_length=32,
        choices=BUILDING_TYPES
    )

    level = models.PositiveIntegerField(default=1)

    x_position = models.FloatField(
        default=50.0,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(100)
        ]
    )

    y_position = models.FloatField(
        default=50.0,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(100)
        ]
    )

    is_upgrading = models.BooleanField(default=False)

    upgrade_finish_time = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    last_resource_generated = models.DateTimeField(
        null=True,
        blank=True
    )

    stored_resources = models.BigIntegerField(default=0)

    def __str__(self):
        return (
            f"{self.get_building_type_display()} "
            f"Level {self.level} "
            f"({self.player.user.username})"
        )

    class Meta:
        ordering = ["created_at"]
        verbose_name = "Building"
        verbose_name_plural = "Buildings"


@transaction.atomic
def create_initial_village(player):

    town_hall, created = Building.objects.get_or_create(
        player=player,
        building_type="town_hall",
        defaults={
            "level": player.town_hall_level,
            "x_position": 50.0,
            "y_position": 50.0,
        }
    )

    return town_hall
