# game_core/config.py
"""
Game configuration: Building catalog, walls, producers, map dimensions.
"""

# Map dimensions in pixels (larger playable area)
MAP_WIDTH = 3000
MAP_HEIGHT = 3000

# Wall configuration
WALL_CONFIG = {
    'name_fa': 'دیوار',
    'type': 'wall',
    'build_cost': {'gold': 50, 'elixir': 0},
    'size': 20,
    'max_count': {1: 50, 2: 80, 3: 120},
}

BUILDING_CATALOG = {
    'town_hall': {
        'name_fa': 'تالار شهر',
        'type': 'town_hall',
        'max_count': {1: 1, 2: 1, 3: 1},
        'upgrade_costs': {
            2: {'gold': 1000, 'elixir': 0, 'duration': 3600, 'th_req': 2},
            3: {'gold': 5000, 'elixir': 500, 'duration': 14400, 'th_req': 3},
        },
        'size': 80,
    },
    'cannon': {
        'name_fa': 'توپخانه',
        'type': 'cannon',
        'max_count': {1: 2, 2: 3, 3: 5},
        'build_cost': {'gold': 250, 'elixir': 0},
        'upgrade_costs': {
            2: {'gold': 500, 'elixir': 0, 'duration': 1800},
            3: {'gold': 1500, 'elixir': 0, 'duration': 3600},
            4: {'gold': 4000, 'elixir': 200, 'duration': 7200},
            5: {'gold': 10000, 'elixir': 500, 'duration': 14400},
        },
        'size': 60,
    },
    'archer_tower': {
        'name_fa': 'برج کماندار',
        'type': 'archer_tower',
        'max_count': {1: 2, 2: 3, 3: 5},
        'build_cost': {'gold': 1000, 'elixir': 0},
        'upgrade_costs': {
            2: {'gold': 2000, 'elixir': 0, 'duration': 3600},
            3: {'gold': 5000, 'elixir': 200, 'duration': 7200},
            4: {'gold': 12000, 'elixir': 500, 'duration': 14400},
            5: {'gold': 25000, 'elixir': 1000, 'duration': 28800},
        },
        'size': 50,
    },
    'gold_mine': {
        'name_fa': 'معدن طلا',
        'type': 'gold_mine',
        'max_count': {1: 3, 2: 4, 3: 6},
        'build_cost': {'gold': 300, 'elixir': 0},
        'upgrade_costs': {
            2: {'gold': 600, 'elixir': 0, 'duration': 2400},
            3: {'gold': 1800, 'elixir': 0, 'duration': 4800},
            4: {'gold': 5000, 'elixir': 300, 'duration': 9600},
            5: {'gold': 12000, 'elixir': 800, 'duration': 19200},
        },
        'size': 55,
        'producer': True,
        'resource': 'gold',
        'production_rate': {1: 10, 2: 25, 3: 50, 4: 100, 5: 200},
        'storage_capacity': {1: 1000, 2: 2500, 3: 5000, 4: 10000, 5: 20000},
    },
    'elixir_pump': {
        'name_fa': 'پمپ اکسیر',
        'type': 'elixir_pump',
        'max_count': {1: 2, 2: 3, 3: 5},
        'build_cost': {'gold': 0, 'elixir': 300},
        'upgrade_costs': {
            2: {'gold': 800, 'elixir': 0, 'duration': 3600},
            3: {'gold': 2400, 'elixir': 200, 'duration': 7200},
            4: {'gold': 6000, 'elixir': 500, 'duration': 14400},
            5: {'gold': 15000, 'elixir': 1500, 'duration': 28800},
        },
        'size': 55,
        'producer': True,
        'resource': 'elixir',
        'production_rate': {1: 8, 2: 20, 3: 40, 4: 80, 5: 160},
        'storage_capacity': {1: 800, 2: 2000, 3: 4000, 4: 8000, 5: 16000},
    },
}

ALL_BUILDING_TYPES = list(BUILDING_CATALOG.keys()) + ['wall']


def get_max_building_level(building_type, current_th_level):
    """Calculate max level for a building based on Town Hall level.
    Town Hall itself is capped at level 3.
    Other buildings: max upgrade level from catalog, but capped at TH-based limit.
    """
    if building_type == 'town_hall':
        return min(current_th_level + 1, 3)
    if building_type == 'wall':
        return current_th_level + 2
    config = BUILDING_CATALOG.get(building_type, {})
    upgrade_costs = config.get('upgrade_costs', {})
    max_catalog_level = max(upgrade_costs.keys()) if upgrade_costs else 1
    # TH-gated cap: e.g. TH1 allows level 2, TH2 allows level 3, etc.
    th_cap = current_th_level + 1
    return min(max_catalog_level, th_cap)


TH_RESOURCES = {
    1: {'gold': 5000, 'elixir': 0},
    2: {'gold': 20000, 'elixir': 500},
    3: {'gold': 50000, 'elixir': 2000},
}

BASE_GENERATION = {
    1: {'gold': 20, 'elixir': 0},
    2: {'gold': 50, 'elixir': 10},
    3: {'gold': 100, 'elixir': 30},
}
