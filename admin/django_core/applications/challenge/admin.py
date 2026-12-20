from django.contrib import admin

from .forms import ChallengeForm
from .models import Attempt, Challenge, WeeklyReward


@admin.register(Challenge)
class ChallengeAdmin(admin.ModelAdmin):
    list_display = ("weekday", "position", "title", "game", "reward", "enabled")
    list_filter = ("weekday", "enabled", "game")

    form = ChallengeForm

    def save_model(self, request, obj, form, change):
        form.save_with_images(obj)


@admin.register(WeeklyReward)
class WeeklyRewardAdmin(admin.ModelAdmin):
    list_display = ("points",)

    def has_add_permission(self, request):
        return super().has_add_permission(request) and not WeeklyReward.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Attempt)
class AttemptAdmin(admin.ModelAdmin):
    list_display = ("user", "day", "game")
    list_filter = ("game", "day")
    search_fields = ("user__username",)
    exclude = ("snapshot", "state")
    readonly_fields = ("user", "day", "challenge", "game", "deadline", "result")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
