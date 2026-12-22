from django.utils import timezone
from datetime import timedelta
from .models import PlayerProfile, Building


def update_player_resources(player):
    """
    این تابع باید هر بار که بازیکن وارد بازی می‌شود صدا زده شود
    تا منابع (طلا و اکسیر) بر اساس زمان سپری شده اضافه شوند.
    """
    # در نسخه واقعی، ما باید زمان آخرین ورود را هم ذخیره می‌کردیم.
    # فعلاً برای ساده‌سازی، فرض می‌کنیم هر دقیقه مقدار مشخصی اضافه می‌شود.
    pass


def check_building_completion(building):
    """
    بررسی می‌کند آیا زمان ساخت ساختمان تمام شده یا خیر.
    """
    if building.is_upgrading and building.upgrade_finish_time:
        if timezone.now() >= building.upgrade_finish_time:
            # زمان تمام شده! سطح ساختمان را بالا ببر
            building.level += 1
            building.is_upgrading = False
            building.upgrade_finish_time = None
            building.save()
            return True
    return False


def start_upgrade(building, duration_minutes):
    """
    شروع فرآیند ارتقا برای یک ساختمان
    """
    building.is_upgrading = True
    building.upgrade_finish_time = timezone.now() + timedelta(minutes=duration_minutes)
    building.save()
