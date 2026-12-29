from django.db import migrations, models
import django.db.models.deletion


def match_legacy_cities(apps, schema_editor):
    Gallery = apps.get_model("app_gallery", "Gallery")
    City = apps.get_model("app_setting", "City")
    alias = schema_editor.connection.alias
    for gallery in Gallery.objects.using(alias).exclude(location__isnull=True).exclude(location="").iterator():
        name = gallery.location.strip()
        cities = City.objects.using(alias).filter(name=name)
        if gallery.province_id:
            cities = cities.filter(province_id=gallery.province_id)
        matches = list(cities.values_list("id", "province_id")[:2])
        if len(matches) == 1:
            city_id, province_id = matches[0]
            Gallery.objects.using(alias).filter(pk=gallery.pk).update(city_id=city_id, province_id=province_id)


class Migration(migrations.Migration):
    atomic = False
    
    dependencies = [
        ("app_gallery", "0004_gallery_user_nature"),
        ("app_setting", "0003_province_city"),
    ]
    operations = [
        migrations.AddField(
            model_name="gallery", name="city",
            field=models.ForeignKey(
                to="app_setting.city", on_delete=django.db.models.deletion.SET_NULL,
                null=True, blank=True, related_name="gallery_posts", verbose_name="شهر",
            ),
        ),
        migrations.RunPython(match_legacy_cities, migrations.RunPython.noop),
    ]
