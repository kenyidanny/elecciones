from django.db import migrations


def forwards(apps, schema_editor):
    Cargo = apps.get_model("candidatos", "Cargo")
    Candidato = apps.get_model("candidatos", "Candidato")

    rector, _ = Cargo.objects.get_or_create(nombre="Rector", defaults={"activo": True})
    vicer, _ = Cargo.objects.get_or_create(nombre="Vicerrector", defaults={"activo": True})

    for c in Candidato.objects.all():
        if c.cargo == "RECTOR":
            c.cargo_fk = rector
            c.save(update_fields=["cargo_fk"])
        elif c.cargo == "VICERRECTOR":
            c.cargo_fk = vicer
            c.save(update_fields=["cargo_fk"])


class Migration(migrations.Migration):

    dependencies = [
        ("candidatos", "0002_cargo_candidato_cargo_fk"),  # <-- cambia esto por la migración anterior real
    ]

    operations = [
        migrations.RunPython(forwards, migrations.RunPython.noop),
    ]
