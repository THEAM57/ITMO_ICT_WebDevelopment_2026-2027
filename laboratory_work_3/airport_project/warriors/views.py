from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Profession, Skill, SkillOfWarrior, Warrior
from .serializers import (
    ProfessionSerializer, SkillOfWarriorSerializer, SkillSerializer,
    WarriorProfessionSerializer, WarriorSerializer, WarriorSkillSerializer,
)


class SkillListCreateView(APIView):
    def get(self, request):
        return Response(SkillSerializer(Skill.objects.all(), many=True).data)

    def post(self, request):
        serializer = SkillSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ProfessionListCreateView(generics.ListCreateAPIView):
    queryset = Profession.objects.all()
    serializer_class = ProfessionSerializer


class ProfessionDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Profession.objects.all()
    serializer_class = ProfessionSerializer


class WarriorListCreateView(generics.ListCreateAPIView):
    queryset = Warrior.objects.select_related('profession').prefetch_related('skills', 'skill_levels__skill')
    serializer_class = WarriorSerializer


class WarriorDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Warrior.objects.select_related('profession').prefetch_related('skills', 'skill_levels__skill')
    serializer_class = WarriorSerializer


class WarriorProfessionsView(generics.ListAPIView):
    queryset = Warrior.objects.select_related('profession')
    serializer_class = WarriorProfessionSerializer


class WarriorSkillsView(generics.ListAPIView):
    queryset = Warrior.objects.prefetch_related('skills', 'skill_levels__skill')
    serializer_class = WarriorSkillSerializer


class SkillLevelListCreateView(generics.ListCreateAPIView):
    queryset = SkillOfWarrior.objects.select_related('skill')
    serializer_class = SkillOfWarriorSerializer


class SkillLevelDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = SkillOfWarrior.objects.select_related('skill')
    serializer_class = SkillOfWarriorSerializer
