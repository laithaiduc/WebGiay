from django.db import migrations


def seed(apps, schema_editor):
    users = apps.get_model("auth", "User")
    closet = apps.get_model("closet", "Closet")
    closet.objects.bulk_create([closet(user_id=pk) for pk in users.objects.values_list("pk", flat=True)],
                               ignore_conflicts=True, batch_size=500)


class Migration(migrations.Migration):
    dependencies = [("closet", "0001_initial")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
