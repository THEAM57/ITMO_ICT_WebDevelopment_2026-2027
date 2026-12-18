from django.contrib import admin

from .models import Car, License, Owner, Ownership

admin.site.register([Car, License, Owner, Ownership])
