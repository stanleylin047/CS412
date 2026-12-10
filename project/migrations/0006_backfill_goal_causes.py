from django.db import migrations
from django.db.models import Q


def backfill_goal_causes(apps, schema_editor):
    """Fill missing goal causes when all linked tags agree."""
    database = schema_editor.connection.alias
    goals = apps.get_model("project", "PracticeGoal").objects.using(database)
    tags = apps.get_model("project", "LossTag").objects.using(database)

    for goal in goals.filter(Q(cause__isnull=True) | Q(cause="")).iterator():
        causes = list(
            tags.filter(practice_goal_id=goal.pk)
            .order_by()
            .values_list("cause", flat=True)
            .distinct()
        )
        if len(causes) == 1:
            goal.cause = causes[0]
            goal.save(using=database, update_fields=["cause"])


class Migration(migrations.Migration):
    dependencies = [
        ("project", "0005_practicegoal_cause"),
    ]
    operations = [
        migrations.RunPython(backfill_goal_causes, migrations.RunPython.noop),
    ]
