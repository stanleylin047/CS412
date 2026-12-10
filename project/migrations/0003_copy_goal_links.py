from django.db import migrations


def copy_goal_links(apps, schema_editor):
    """Copy each existing goal's source tag to the new relationship."""
    database = schema_editor.connection.alias
    goals = apps.get_model("project", "PracticeGoal").objects.using(database)
    tags = apps.get_model("project", "LossTag").objects.using(database)

    for goal in goals.iterator():
        tag = tags.get(pk=goal.source_tag_id)
        if tag.practice_goal_id not in (None, goal.pk):
            raise ValueError(f"Loss tag {tag.pk} is already linked to a different goal.")
        tag.practice_goal_id = goal.pk
        tag.save(using=database, update_fields=["practice_goal"])


class Migration(migrations.Migration):
    dependencies = [
        ("project", "0002_losstag_practice_goal_and_more"),
    ]
    operations = [
        migrations.RunPython(copy_goal_links, migrations.RunPython.noop),
    ]
