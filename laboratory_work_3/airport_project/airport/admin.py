from django.contrib import admin

from .models import (
    Aircraft, AircraftType, Airline, Airport, Crew, CrewMember, Employee,
    Flight, FlightClearance, Route, TransitStop, Employment,
)


class AirportReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Airline)
class AirlineAdmin(AirportReadOnlyAdmin):
    list_display = ['name', 'code', 'is_airport_owner']
    search_fields = ['name', 'code']


@admin.register(Aircraft)
class AircraftAdmin(AirportReadOnlyAdmin):
    list_display = ['registration', 'aircraft_type', 'airline', 'status']
    list_filter = ['airline', 'aircraft_type', 'status']
    search_fields = ['registration']


@admin.register(Employee)
class EmployeeAdmin(AirportReadOnlyAdmin):
    list_display = ['full_name', 'user', 'birth_date']
    list_filter = ['employments__airline']
    search_fields = ['full_name']


class CrewMemberInline(admin.TabularInline):
    model = CrewMember
    extra = 0
    readonly_fields = ['employee', 'role']
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Crew)
class CrewAdmin(AirportReadOnlyAdmin):
    inlines = [CrewMemberInline]


class TransitStopInline(admin.TabularInline):
    model = TransitStop
    extra = 0
    readonly_fields = ['airport', 'position', 'arrival', 'departure']
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


class FlightClearanceInline(admin.TabularInline):
    model = FlightClearance
    extra = 0
    readonly_fields = ['employee', 'approved', 'checked_at', 'note']
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Flight)
class FlightAdmin(AirportReadOnlyAdmin):
    list_display = ['number', 'route', 'aircraft', 'departure', 'arrival', 'tickets_sold', 'status']
    list_filter = ['status', 'aircraft__airline']
    search_fields = ['number', 'aircraft__registration']
    inlines = [TransitStopInline, FlightClearanceInline]
    readonly_fields = ['status']


admin.site.register([AircraftType, Airport, Route, CrewMember, TransitStop, FlightClearance, Employment], AirportReadOnlyAdmin)
admin.site.site_header = 'Аэропорт. ЛР3'
