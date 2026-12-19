from django.shortcuts import render
from django.db import transaction
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import User,Company
from .serializers import SignupSerializer,MeSerializer

class SignUpView(APIView):
    permission_classes=[AllowAny]

    def post(self,request):
        serializer=SignupSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data=serializer.validated_data

        with transaction.atomic():
            company=Company.objects.create(company_name=data["company_name"])
            user=User.objects.create_user(
                email=data["email"],
                password=data["password"],
                first_name=data.get("first_name",""),
                last_name=data.get("last_name",""),
                company=company,
                role=User.Role.ADMIN
            )
        return Response(
                {
                    "email":user.email,
                    "role":user.role,
                    "company":user.company.company_name
                },
                status=status.HTTP_201_CREATED,
            )

class MeView(APIView):
    def get(self, request):
        serializer = MeSerializer(request.user)
        return Response(serializer.data)