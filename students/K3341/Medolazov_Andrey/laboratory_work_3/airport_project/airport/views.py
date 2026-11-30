from django.db import transaction
from django.db.models import Count, F, FloatField, Q
from django.db.models.functions import Cast
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    Aircraft, AircraftType, Airline, Airport, Crew, CrewMember, Employee, Employment,
    Flight, FlightClearance, Route, TransitStop,
)
from .serializers import (
    AircraftSerializer, AircraftTypeSerializer, AirlineSerializer, AirportSerializer,
    CrewMemberSerializer, CrewSerializer, EmployeeSerializer, FlightClearanceSerializer,
    FlightSerializer, RouteSerializer, TransitStopSerializer, EmploymentSerializer,
)


class AtomicModelViewSet(viewsets.ModelViewSet):
    def get_object(self):
        if self.request.method not in ['GET', 'HEAD', 'OPTIONS']:
            queryset = self.filter_queryset(self.get_queryset()).select_for_update(of=('self',))
            obj = get_object_or_404(queryset, pk=self.kwargs['pk'])
            self.check_object_permissions(self.request, obj)
            return obj
        return super().get_object()

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)


class AirlineViewSet(AtomicModelViewSet):
    queryset = Airline.objects.all()
    serializer_class = AirlineSerializer
    search_fields = ['name', 'code']
    ordering_fields = ['id', 'name']


class AircraftTypeViewSet(AtomicModelViewSet):
    queryset = AircraftType.objects.all()
    serializer_class = AircraftTypeSerializer
    search_fields = ['name', 'manufacturer']
    ordering_fields = ['id', 'name', 'speed']


class AircraftViewSet(AtomicModelViewSet):
    queryset = Aircraft.objects.select_related('aircraft_type', 'airline')
    serializer_class = AircraftSerializer
    search_fields = ['registration', 'aircraft_type__name']
    ordering_fields = ['id', 'registration']

    def get_queryset(self):
        queryset = super().get_queryset()
        params = AircraftFilter(data=self.request.query_params)
        params.is_valid(raise_exception=True)
        return queryset.filter(**params.validated_data)


class AircraftFilter(serializers.Serializer):
    airline_id = serializers.IntegerField(required=False, min_value=1)
    status = serializers.ChoiceField(choices=Aircraft.STATUSES, required=False)


class AirportViewSet(AtomicModelViewSet):
    queryset = Airport.objects.all()
    serializer_class = AirportSerializer
    search_fields = ['code', 'city', 'name']
    ordering_fields = ['id', 'code', 'city']


class RouteViewSet(AtomicModelViewSet):
    queryset = Route.objects.select_related('origin', 'destination')
    serializer_class = RouteSerializer
    search_fields = ['origin__code', 'destination__code', 'origin__city', 'destination__city']
    ordering_fields = ['id', 'distance']


class EmployeeViewSet(AtomicModelViewSet):
    queryset = Employee.objects.select_related('user').prefetch_related('employments')
    serializer_class = EmployeeSerializer
    permission_classes = [IsAdminUser]
    search_fields = ['full_name', 'user__username']
    ordering_fields = ['id', 'full_name']

    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def me(self, request):
        employee = get_object_or_404(self.get_queryset(), user=request.user)
        return Response(self.get_serializer(employee).data)

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def dismiss(self, request, pk=None):
        employee = Employee.objects.select_for_update().get(pk=self.get_object().pk)
        data = DismissSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        day = data.validated_data.get('dismissed_at', timezone.localdate())
        employment = employee.employments.filter(hired_at__lte=day, dismissed_at__isnull=True).first()
        if not employment:
            raise serializers.ValidationError('У сотрудника нет открытого трудового периода на эту дату.')
        serializer = EmploymentSerializer(employment, data={'dismissed_at': day}, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class DismissSerializer(serializers.Serializer):
    dismissed_at = serializers.DateField(required=False)


class EmploymentViewSet(AtomicModelViewSet):
    queryset = Employment.objects.select_related('employee', 'airline')
    serializer_class = EmploymentSerializer
    permission_classes = [IsAdminUser]

    def perform_destroy(self, instance):
        if instance.dismissed_at or Flight.objects.filter(crew__employees=instance.employee).exists():
            raise serializers.ValidationError('Историю трудоустройства удалять нельзя.')
        instance.delete()


class CrewViewSet(AtomicModelViewSet):
    queryset = Crew.objects.prefetch_related(
        'employees__user', 'employees__employments',
        'memberships__employee__user', 'memberships__employee__employments',
    )
    serializer_class = CrewSerializer
    permission_classes = [IsAdminUser]
    search_fields = ['name']
    ordering_fields = ['id', 'name']


class CrewMemberViewSet(AtomicModelViewSet):
    queryset = CrewMember.objects.select_related('employee__user', 'crew').prefetch_related('employee__employments')
    serializer_class = CrewMemberSerializer
    permission_classes = [IsAdminUser]

    def perform_destroy(self, instance):
        Crew.objects.select_for_update().get(pk=instance.crew_id)
        if instance.crew.flights.filter(status__in=['departed', 'completed']).exists():
            raise serializers.ValidationError('Нельзя менять состав экипажа выполненного рейса.')
        if instance.employee.clearances.filter(flight__crew=instance.crew).exists():
            raise serializers.ValidationError('Сначала удалите допуски сотрудника для этого экипажа.')
        instance.delete()


class FlightViewSet(AtomicModelViewSet):
    queryset = Flight.objects.select_related(
        'route__origin', 'route__destination', 'aircraft__aircraft_type', 'aircraft__airline', 'crew',
    ).prefetch_related(
        'stops__airport', 'clearances', 'crew__employees__user', 'crew__employees__employments',
        'crew__memberships__employee__user', 'crew__memberships__employee__employments',
    )
    serializer_class = FlightSerializer
    permission_classes = [IsAdminUser]
    search_fields = ['number', 'route__origin__code', 'route__destination__code']
    ordering_fields = ['id', 'departure', 'arrival', 'tickets_sold']

    def get_queryset(self):
        queryset = super().get_queryset()
        params = FlightFilter(data=self.request.query_params)
        params.is_valid(raise_exception=True)
        return queryset.filter(**params.validated_data)

    def perform_destroy(self, instance):
        flight = Flight.objects.select_for_update().get(pk=instance.pk)
        if flight.status not in ['planned', 'cancelled']:
            raise serializers.ValidationError('Удалить можно только запланированный или отменённый рейс.')
        flight.delete()

    @action(detail=True, methods=['post'], url_path='dispatch', url_name='dispatch')
    @transaction.atomic
    def dispatch_flight(self, request, pk=None):
        flight = Flight.objects.select_for_update().get(pk=self.get_object().pk)
        Aircraft.objects.select_for_update().get(pk=flight.aircraft_id)
        Crew.objects.select_for_update().get(pk=flight.crew_id)
        if flight.status != 'planned':
            raise serializers.ValidationError('Вылет возможен только для запланированного рейса.')
        if flight.aircraft.status != 'ready':
            raise serializers.ValidationError('Самолёт находится в ремонте.')
        members = list(flight.crew.memberships.select_related('employee'))
        roles = {member.role for member in members}
        if not {'captain', 'copilot', 'navigator', 'attendant'} <= roles:
            raise serializers.ValidationError('Нужны командир, второй пилот, штурман и бортпроводник.')
        approved = set(flight.clearances.filter(approved=True).values_list('employee_id', flat=True))
        for member in members:
            employee = member.employee
            day = timezone.localtime(flight.departure).date()
            if not employee.employments.filter(hired_at__lte=day).filter(Q(dismissed_at__isnull=True) | Q(dismissed_at__gt=day)).exists():
                raise serializers.ValidationError(f'Сотрудник {employee.full_name} не работает на дату рейса.')
            if employee.pk not in approved:
                raise serializers.ValidationError(f'Нет допуска: {employee.full_name}.')
        flight.status = 'departed'
        flight.save(update_fields=['status'])
        return Response(self.get_serializer(flight).data)

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def complete(self, request, pk=None):
        flight = Flight.objects.select_for_update().get(pk=self.get_object().pk)
        if flight.status != 'departed':
            raise serializers.ValidationError('Завершить можно только вылетевший рейс.')
        flight.status = 'completed'
        flight.save(update_fields=['status'])
        return Response(self.get_serializer(flight).data)

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def cancel(self, request, pk=None):
        flight = Flight.objects.select_for_update().get(pk=self.get_object().pk)
        if flight.status != 'planned':
            raise serializers.ValidationError('Отменить можно только запланированный рейс.')
        flight.status = 'cancelled'
        flight.save(update_fields=['status'])
        return Response(self.get_serializer(flight).data)


class FlightFilter(serializers.Serializer):
    route_id = serializers.IntegerField(required=False, min_value=1)
    aircraft_id = serializers.IntegerField(required=False, min_value=1)
    status = serializers.ChoiceField(choices=Flight.STATUSES, required=False)


class TransitStopViewSet(AtomicModelViewSet):
    queryset = TransitStop.objects.select_related('airport', 'flight__route')
    serializer_class = TransitStopSerializer
    permission_classes = [IsAdminUser]

    def perform_destroy(self, instance):
        flight = Flight.objects.select_for_update().get(pk=instance.flight_id)
        if flight.status != 'planned':
            raise serializers.ValidationError('Посадки можно менять только до вылета.')
        instance.delete()


class FlightClearanceViewSet(AtomicModelViewSet):
    queryset = FlightClearance.objects.select_related('flight', 'employee')
    serializer_class = FlightClearanceSerializer
    permission_classes = [IsAdminUser]

    def perform_destroy(self, instance):
        flight = Flight.objects.select_for_update().get(pk=instance.flight_id)
        if flight.status != 'planned':
            raise serializers.ValidationError('Допуски можно менять только до вылета.')
        instance.delete()


class PopularTypeParams(serializers.Serializer):
    route_id = serializers.IntegerField(min_value=1)


class OccupancyParams(serializers.Serializer):
    threshold = serializers.FloatField(min_value=0, max_value=100)

    def validate_threshold(self, value):
        import math

        if not math.isfinite(value):
            raise serializers.ValidationError('Нужен конечный процент от 0 до 100.')
        return value


class AirlineParams(serializers.Serializer):
    airline_id = serializers.IntegerField(required=False, min_value=1)


class PopularTypeView(APIView):
    def get(self, request):
        params = PopularTypeParams(data=request.query_params)
        params.is_valid(raise_exception=True)
        route = get_object_or_404(Route, pk=params.validated_data['route_id'])
        counts = list(Flight.objects.filter(route=route).exclude(status='cancelled').values(
            'aircraft__aircraft_type_id', 'aircraft__aircraft_type__name',
        ).annotate(flights_count=Count('id')).order_by('-flights_count', 'aircraft__aircraft_type_id'))
        winners = [row for row in counts if row['flights_count'] == counts[0]['flights_count']] if counts else []
        return Response({'route_id': route.pk, 'results': winners})


class LowOccupancyView(APIView):
    def get(self, request):
        params = OccupancyParams(data=request.query_params)
        params.is_valid(raise_exception=True)
        threshold = params.validated_data['threshold']
        routes = Route.objects.filter(flights__in=Flight.objects.exclude(status='cancelled').annotate(
            occupancy=Cast(F('tickets_sold'), FloatField()) * 100 / F('aircraft__seats'),
        ).filter(occupancy__lt=threshold)).select_related('origin', 'destination').distinct()
        return Response({'threshold': threshold, 'results': RouteSerializer(routes, many=True).data})


class FreeSeatsView(APIView):
    def get(self, request, pk):
        flight = get_object_or_404(Flight.objects.select_related('aircraft__aircraft_type'), pk=pk)
        seats = flight.aircraft.seats
        return Response({
            'flight_id': flight.pk, 'number': flight.number, 'status': flight.status,
            'seats': seats, 'tickets_sold': flight.tickets_sold,
            'free_seats': seats - flight.tickets_sold,
            'available': flight.status == 'planned' and flight.tickets_sold < seats,
        })


class MaintenanceView(APIView):
    def get(self, request):
        params = AirlineParams(data=request.query_params)
        params.is_valid(raise_exception=True)
        queryset = Aircraft.objects.filter(status='maintenance')
        if 'airline_id' in params.validated_data:
            airline = get_object_or_404(Airline, pk=params.validated_data['airline_id'])
            queryset = queryset.filter(airline=airline)
        return Response({'count': queryset.count()})


class EmployeeCountView(APIView):
    def get(self, request):
        today = timezone.localdate()
        rows = Airline.objects.annotate(employees_count=Count(
            'employments__employee', filter=Q(employments__hired_at__lte=today) & (
                Q(employments__dismissed_at__isnull=True) | Q(employments__dismissed_at__gt=today)
            ), distinct=True,
        )).values('id', 'name', 'employees_count')
        return Response(list(rows))


class FleetReportView(APIView):
    def get(self, request):
        owner = get_object_or_404(Airline, is_airport_owner=True)
        types = AircraftType.objects.filter(aircraft__airline=owner).annotate(
            aircraft_count=Count('aircraft'),
        ).order_by('name')
        results = []
        for aircraft_type in types:
            row = AircraftTypeSerializer(aircraft_type).data
            row['aircraft_count'] = aircraft_type.aircraft_count
            row['aircraft'] = list(owner.aircraft.filter(aircraft_type=aircraft_type).values('id', 'registration', 'seats', 'status'))
            results.append(row)
        return Response({
            'airline': AirlineSerializer(owner).data,
            'total_aircraft': owner.aircraft.count(), 'types': results,
        })
