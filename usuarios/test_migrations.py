from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase


class RutFormattingMigrationTests(TransactionTestCase):
    migrate_from = ("usuarios", "0003_alter_usuario_options")
    migrate_to = ("usuarios", "0004_normalizar_rut_puntuado")

    def setUp(self):
        executor = MigrationExecutor(connection)
        executor.migrate([self.migrate_from])
        old_apps = executor.loader.project_state([self.migrate_from]).apps
        usuario_model = old_apps.get_model("usuarios", "Usuario")
        usuario_model.objects.create(
            username="rut-migration-test",
            password="unused",
            rut="30000000-2",
        )

        executor = MigrationExecutor(connection)
        executor.migrate([self.migrate_to])
        migrated_apps = executor.loader.project_state([self.migrate_to]).apps
        self.usuario_model = migrated_apps.get_model("usuarios", "Usuario")

    def tearDown(self):
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())
        super().tearDown()

    def test_migration_converts_existing_rut_to_canonical_format(self):
        usuario = self.usuario_model.objects.get(username="rut-migration-test")

        self.assertEqual(usuario.rut, "30.000.000-2")
