from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("candidatos", "0003_migrar_cargo_a_fk"),
    ]

    operations = [
        # 1) Renombrar el campo cargo (texto) a cargo_old
        migrations.RenameField(
            model_name="candidato",
            old_name="cargo",
            new_name="cargo_old",
        ),

        # 2) Renombrar cargo_fk (FK) al nombre definitivo cargo
        migrations.RenameField(
            model_name="candidato",
            old_name="cargo_fk",
            new_name="cargo",
        ),

        # 3) Eliminar unique_together viejo (si existía)
        migrations.AlterUniqueTogether(
            name="candidato",
            unique_together=set(),
        ),

        # 4) Asegurar que cargo (FK) no sea null
        migrations.AlterField(
            model_name="candidato",
            name="cargo",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="candidatos",
                to="candidatos.cargo",
            ),
        ),

        # 5) Eliminar el campo viejo cargo_old
        migrations.RemoveField(
            model_name="candidato",
            name="cargo_old",
        ),

        # 6) Crear constraint definitivo lista + cargo
        migrations.AddConstraint(
            model_name="candidato",
            constraint=models.UniqueConstraint(
                fields=("lista", "cargo"),
                name="unique_candidato_por_lista_y_cargo",
            ),
        ),
    ]
