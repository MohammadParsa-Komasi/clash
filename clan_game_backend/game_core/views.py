# game_core/views.py
import json
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.utils import timezone
from datetime import timedelta
from .models import PlayerProfile, Building
from .config import (BUILDING_CATALOG, WALL_CONFIG, MAP_WIDTH, MAP_HEIGHT,
                     get_max_building_level, BASE_GENERATION)


# ── Helpers ──────────────────────────────────────────────────────────────

def get_building_size(building_type):
    """Return pixel size for a building type (walls are smaller)."""
    if building_type == 'wall':
        return WALL_CONFIG['size']
    cat = BUILDING_CATALOG.get(building_type, {})
    return cat.get('size', 60)


def check_building_status(building):
    """Complete upgrade if finish time has passed."""
    if building.is_upgrading and building.upgrade_finish_time:
        if timezone.now() >= building.upgrade_finish_time:
            building.is_upgrading = False
            building.upgrade_finish_time = None
            building.level += 1
            building.save()
    return building


def calculate_producer_output(building):
    """
    Calculate resources produced by a producer building since last collection.
    Uses elapsed time × production_rate. Server-side only.
    Returns (resources_earned, minutes_elapsed).
    """
    config = BUILDING_CATALOG.get(building.building_type, {})
    if not config.get('producer', False):
        return 0, 0

    now = timezone.now()
    if building.last_resource_generated is None:
        building.last_resource_generated = building.created_at

    elapsed = (now - building.last_resource_generated).total_seconds()
    if elapsed <= 0:
        return 0, 0

    rate = config.get('production_rate', {}).get(building.level, 0)
    capacity = config.get('storage_capacity', {}).get(building.level, 0)

    # Resources produced = rate per hour × elapsed hours, capped at capacity
    produced = int(rate * (elapsed / 3600.0))
    stored = building.stored_resources + produced
    earned = min(stored, capacity) - \
        building.stored_resources  # can't exceed cap
    earned = max(earned, 0)

    return earned, int(elapsed / 60)


def collect_all_producers(profile):
    """
    Server-side: collect resources from all producer buildings.
    Updates stored_resources and adds to player gold/elixir.
    """
    producers = Building.objects.filter(
        player=profile,
        building_type__in=['gold_mine', 'elixir_pump']
    )

    total_gold = 0
    total_elixir = 0

    for building in producers:
        config = BUILDING_CATALOG.get(building.building_type, {})
        if not config.get('producer'):
            continue

        resource = config.get('resource', 'gold')
        earned, minutes = calculate_producer_output(building)

        if earned > 0:
            if resource == 'gold':
                total_gold += earned
            else:
                total_elixir += earned
            building.stored_resources = max(
                0, building.stored_resources - earned)
            building.last_resource_generated = timezone.now()
            building.save()

    if total_gold > 0 or total_elixir > 0:
        profile.gold += total_gold
        profile.elixir += total_elixir
        profile.save()

    return total_gold, total_elixir


def calculate_elapsed_generation(profile):
    """
    Fallback base resource generation based on elapsed time.
    Called on game load. Uses TH level base rates.
    """
    now = timezone.now()
    if profile.last_gold_generation is None:
        profile.last_gold_generation = now
    if profile.last_elixir_generation is None:
        profile.last_elixir_generation = now

    gold_elapsed = (now - profile.last_gold_generation).total_seconds()
    elixir_elapsed = (now - profile.last_elixir_generation).total_seconds()

    th_level = profile.town_hall_level
    base = BASE_GENERATION.get(th_level, BASE_GENERATION[1])

    gold_earned = int(base['gold'] * (gold_elapsed / 3600.0))
    elixir_earned = int(base['elixir'] * (elixir_elapsed / 3600.0))

    gold_earned = max(0, min(gold_earned, 999999))
    elixir_earned = max(0, min(elixir_earned, 999999))

    if gold_earned > 0 or elixir_earned > 0:
        profile.gold += gold_earned
        profile.elixir += elixir_earned
        profile.last_gold_generation = now
        profile.last_elixir_generation = now
        profile.save()

    return gold_earned, elixir_earned


def serialize_building(b):
    config = BUILDING_CATALOG.get(b.building_type, {})
    size = get_building_size(b.building_type)

    # Calculate remaining upgrade time
    remaining_seconds = 0
    if b.is_upgrading and b.upgrade_finish_time:
        delta = b.upgrade_finish_time - timezone.now()
        remaining_seconds = max(0, int(delta.total_seconds()))

    # Calculate stored resources for producers
    stored = b.stored_resources if config.get('producer') else 0

    return {
        'id': b.id,
        'type': b.building_type,
        'level': b.level,
        'x': b.x_position,
        'y': b.y_position,
        'is_upgrading': b.is_upgrading,
        'finish_time': b.upgrade_finish_time.isoformat() if b.upgrade_finish_time else None,
        'remaining_upgrade_seconds': remaining_seconds,
        'size': size,
        'stored_resources': stored,
    }


# ── Views ────────────────────────────────────────────────────────────────

@login_required
def game_index(request):
    profile, created = PlayerProfile.objects.get_or_create(
        user=request.user
    )

    create_initial_village(profile)

    # Update building statuses
    buildings = Building.objects.filter(player=profile)
    for b in buildings:
        check_building_status(b)

    # Server-side resource collection from producers
    collect_all_producers(profile)

    # Base elapsed-time resource generation
    calculate_elapsed_generation(profile)

    profile.refresh_from_db()

    # Re-fetch after updates
    buildings = Building.objects.filter(player=profile)

    catalog_for_template = dict(BUILDING_CATALOG)
    catalog_for_template['wall'] = WALL_CONFIG

    context = {
        'player_profile': profile,
        'buildings': buildings,
        'catalog_json': json.dumps(catalog_for_template),
        'map_width': MAP_WIDTH,
        'map_height': MAP_HEIGHT,
    }
    return render(request, 'game_core/game_index.html', context)


@transaction.atomic
def create_initial_village(profile):

    town_halls = list(
        Building.objects.filter(
            player=profile,
            building_type="town_hall"
        ).order_by("id")
    )

    if not town_halls:
        return Building.objects.create(
            player=profile,
            building_type="town_hall",
            level=profile.town_hall_level,
            x_position=50.0,
            y_position=50.0,
            last_resource_generated=timezone.now()
        )

    town_hall = town_halls[0]

    # Remove accidental duplicate Town Halls
    if len(town_halls) > 1:
        Building.objects.filter(
            id__in=[b.id for b in town_halls[1:]]
        ).delete()

    # Keep Town Hall in the center
    if town_hall.x_position != 50.0 or town_hall.y_position != 50.0:
        town_hall.x_position = 50.0
        town_hall.y_position = 50.0
        town_hall.save(
            update_fields=["x_position", "y_position"]
        )

    return town_hall


@require_POST
@login_required
def build_building(request):
    try:
        data = json.loads(request.body)
        building_type = data.get('type')
        x_pos = float(data.get('x'))
        y_pos = float(data.get('y'))
    except (json.JSONDecodeError, TypeError, ValueError):
        return JsonResponse({'status': 'error', 'message': 'Invalid request data'})

    profile = request.user.playerprofile

    # Validate building type
    if building_type == 'wall':
        config = WALL_CONFIG
    elif building_type in BUILDING_CATALOG:
        config = BUILDING_CATALOG[building_type]
    else:
        return JsonResponse({'status': 'error', 'message': 'نوع ساختمان نامعتبر'})

    # Town Hall: cannot build new
    if building_type == 'town_hall':
        return JsonResponse({'status': 'error', 'message': 'تالار شهر را نمیتوان ساخت'})

    current_th_level = profile.town_hall_level

    # Check max count
    current_count = Building.objects.filter(
        player=profile, building_type=building_type
    ).count()
    max_allowed = config.get('max_count', {}).get(current_th_level, 0)

    if current_count >= max_allowed:
        return JsonResponse({'status': 'error', 'message': 'حد اکثر این ساختمان رسیده است'})

    # Check costs
    cost_gold = config.get('build_cost', {}).get('gold', 0)
    cost_elixir = config.get('build_cost', {}).get('elixir', 0)

    with transaction.atomic():
        profile = PlayerProfile.objects.select_for_update().get(pk=profile.pk)

        if profile.gold < cost_gold or profile.elixir < cost_elixir:
            return JsonResponse({'status': 'error', 'message': 'منابع کافی ندارید'})

        profile.gold -= cost_gold
        profile.elixir -= cost_elixir
        profile.save()

        now = timezone.now()
        new_building = Building.objects.create(
            player=profile,
            building_type=building_type,
            level=1,
            x_position=x_pos,
            y_position=y_pos,
            last_resource_generated=now,
        )

    return JsonResponse({
        'status': 'success',
        'building_id': new_building.id,
        'resources': {'gold': profile.gold, 'elixir': profile.elixir}
    })


@require_POST
@login_required
def upgrade_building(request, building_id):
    profile = request.user.playerprofile

    try:
        building = Building.objects.get(pk=building_id, player=profile)
    except Building.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'ساختمان یافت نشد'})

    if building.is_upgrading:
        return JsonResponse({'status': 'error', 'message': 'در حال ارتقا است'})

    # Check max level based on Town Hall
    max_level = get_max_building_level(
        building.building_type, profile.town_hall_level)
    if building.level >= max_level:
        return JsonResponse({'status': 'error', 'message': 'بیشترین سطح رسیده (وابسته به تالار شهر)'})

    building_type = building.building_type
    next_level = building.level + 1

    # Get upgrade cost and duration
    if building_type == 'town_hall':
        th_config = BUILDING_CATALOG['town_hall']
        if next_level not in th_config['upgrade_costs']:
            return JsonResponse({'status': 'error', 'message': 'بیشترین سطح تالار شهر'})
        upgrade_info = th_config['upgrade_costs'][next_level]
    else:
        cat = BUILDING_CATALOG.get(building_type, {})
        upgrade_costs = cat.get('upgrade_costs', {})
        if next_level not in upgrade_costs:
            return JsonResponse({'status': 'error', 'message': 'امکان ارتقا وجود ندارد'})
        upgrade_info = upgrade_costs[next_level]

    cost_gold = upgrade_info.get('gold', 0)
    cost_elixir = upgrade_info.get('elixir', 0)
    duration = upgrade_info.get('duration', 0)

    with transaction.atomic():
        profile = PlayerProfile.objects.select_for_update().get(pk=profile.pk)
        if profile.gold < cost_gold or profile.elixir < cost_elixir:
            return JsonResponse({'status': 'error', 'message': 'منابع کافی ندارید'})

        profile.gold -= cost_gold
        profile.elixir -= cost_elixir
        profile.save()

        building.is_upgrading = True
        building.upgrade_finish_time = timezone.now() + timedelta(seconds=duration)
        building.save()

        # Update Town Hall level if this IS the Town Hall
        if building_type == 'town_hall':
            profile.town_hall_level = building.level + 1
            profile.save()

    remaining = int((building.upgrade_finish_time -
                    timezone.now()).total_seconds())

    return JsonResponse({
        'status': 'success',
        'finish_time': building.upgrade_finish_time.isoformat(),
        'remaining_upgrade_seconds': remaining,
    })


@require_POST
@login_required
def collect_resources(request):
    """Manual collection trigger - server validates elapsed time."""
    profile = request.user.playerprofile

    gold_earned, elixir_earned = collect_all_producers(profile)
    base_gold, base_elixir = calculate_elapsed_generation(profile)

    total_gold = gold_earned + base_gold
    total_elixir = elixir_earned + base_elixir

    return JsonResponse({
        'status': 'success',
        'collected': {'gold': total_gold, 'elixir': total_elixir},
        'resources': {'gold': profile.gold, 'elixir': profile.elixir}
    })
