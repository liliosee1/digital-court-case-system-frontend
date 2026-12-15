from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('accounts', '0002_user_approval'), ('cases', '0001_initial')]
    operations = [migrations.AddField('case', 'advocates', models.ManyToManyField(blank=True, related_name='advocate_cases', to=settings.AUTH_USER_MODEL))]
