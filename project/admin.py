from django.contrib import admin
from .models import LossTag, Match, PracticeGoal, PracticeResult

# Register your models here.
admin.site.register([Match, LossTag, PracticeResult])


@admin.register(PracticeGoal)
class PracticeGoalAdmin(admin.ModelAdmin):
    readonly_fields = ("origin",)

    def has_add_permission(self, request):
        return False
