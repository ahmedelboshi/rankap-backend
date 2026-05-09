# Migrating integer PKs to UUID primary keys

This document outlines a safe, minimal-risk approach to migrate existing integer AutoField primary keys to UUID primary keys for Django models in-place.

WARNING: changing primary keys is a breaking operation. Backup your database and test thoroughly in a staging environment before applying to production.

High-level approaches

- Safe approach (recommended): Add new UUID columns, populate them, add new UUID-based foreign keys on related models, backfill, switch application code to use the new UUIDs, then remove the old integer columns.
- Riskier approach: Try to alter the primary key column in-place. This is database-specific and can be error-prone; avoid unless you know your DB supports it and you have tested it.

Recommended step-by-step (per model)

1. Backup

- Dump the database or snapshot it. Example for SQLite: copy the file. For Postgres: `pg_dump`.

2. Add a nullable UUID column

- Edit the model and add a UUIDField (temporary name), do NOT set `primary_key=True` yet. Example:

```py
# shop/models.py
import uuid
class Category(models.Model):
    # keep existing integer PK for now
    uuid_tmp = models.UUIDField(null=True, unique=True, editable=False)
    ...
```

- Run `python manage.py makemigrations` and `python manage.py migrate`.

3. Create a data migration to populate the UUIDs

- Create an empty migration: `python manage.py makemigrations --empty shop` and edit it to populate `uuid_tmp`:

```py
from django.db import migrations
import uuid

def populate_uuids(apps, schema_editor):
    Category = apps.get_model('shop', 'Category')
    for obj in Category.objects.all():
        if not obj.uuid_tmp:
            obj.uuid_tmp = uuid.uuid4()
            obj.save(update_fields=['uuid_tmp'])

class Migration(migrations.Migration):
    dependencies = [
        ('shop', '000X_previous_migration'),
    ]

    operations = [
        migrations.RunPython(populate_uuids, reverse_code=migrations.RunPython.noop),
    ]
```

- Apply the migration: `python manage.py migrate`.

4. Make `uuid_tmp` non-null and set default for new rows

- Change the field to `uuid_tmp = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)` and run `makemigrations` / `migrate`.

5. Add UUID-based FK columns on related models and backfill

- For every model that had a `ForeignKey` to the integer PK, add a new `ForeignKey` field (e.g., `category_uuid`) that points to the same model using `to_field='uuid_tmp'` or point to the same model and later swap to be primary. Example:

```py
class Product(models.Model):
    category = models.ForeignKey('shop.Category', on_delete=models.SET_NULL, null=True, related_name='products')  # existing
    category_uuid = models.ForeignKey('shop.Category', on_delete=models.SET_NULL, null=True, related_name='+', to_field='uuid_tmp')
```

- Migrate, then write another data migration to set `category_uuid` for each Product by looking up the related category and copying the uuid.

6. Switch application code to use UUID fields

- Update serializers, viewsets, API clients, and frontend code to accept and use UUID values.
- Deploy the code changes that read the new UUID fields (but keep integer-based fields intact until final swap).

7. (Optional) Make the UUID the primary key

- Once all code uses UUIDs and the UUID columns are populated and used by related FKs, you can perform the final swap.

There are two sub-approaches for the final swap:

A) Rename/remove strategy (safer but requires more migrations):
   - Create new tables/models with UUID primary keys and copy rows from the old tables to the new ones, preserving relations.
   - Update FKs to point to new tables.
   - Drop old tables and rename new tables.

B) Alter-in-place (DB-specific):
   - Attempt to alter the primary key column to UUID; this often requires dropping FK constraints, altering tables, and recreating constraints. This is risky and DB-specific (Postgres may allow `ALTER TABLE ... ALTER COLUMN` and sequence drops, but it's advanced).

8. Clean up

- After validating on staging and production, remove old integer PK columns and temporary fields, and delete the helper migrations if desired.

Notes and tips

- Tests: update and run unit and integration tests after each migration step.
- API compatibility: update API contracts and frontends to accept UUIDs (strings). If you have third-party integrations, coordinate deployments.
- Admin and fixtures: update any fixtures to use UUIDs or keep supporting integer fixtures temporarily.
- For small projects or if you can tolerate downtime, it may be simpler to export, recreate tables with UUID PKs, and re-import data.

Example data migration snippet (populate UUIDs):

```py
from django.db import migrations
import uuid

def populate_uuids(apps, schema_editor):
    Model = apps.get_model('shop', 'Category')
    for obj in Model.objects.all():
        if not getattr(obj, 'uuid_tmp', None):
            obj.uuid_tmp = uuid.uuid4()
            obj.save(update_fields=['uuid_tmp'])

class Migration(migrations.Migration):
    dependencies = [('shop', '000X_previous')]
    operations = [migrations.RunPython(populate_uuids, reverse_code=migrations.RunPython.noop)]
```

When to ask for help

- If you want, I can:
  - Generate the initial `makemigrations` for the model edits we've done.
  - Create the skeleton empty data migration file for a specific app (e.g., `shop`) that populates UUIDs.
  - Draft the concrete FK backfill migration for a pair of related models.

Proceed carefully and tell me whether you want automated migration files created now for the changed models (`shop`, `business`, `accounts`).
