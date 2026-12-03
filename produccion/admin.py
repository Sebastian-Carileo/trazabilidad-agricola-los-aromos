from django.contrib import admin

from .models import UnidadMedida, Cultivo, Siembra, Cosecha

admin.site.register(UnidadMedida)
admin.site.register(Cultivo)
admin.site.register(Siembra)
admin.site.register(Cosecha)
