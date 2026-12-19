from rest_framework import serializers
from .models import User,Company
from django.contrib.auth import password_validation

class SignupSerializer(serializers.Serializer):

   company_name = serializers.CharField(max_length=100)
   email=serializers.EmailField()
   password=serializers.CharField(write_only=True)
   first_name=serializers.CharField(max_length=150,allow_blank=True,required=False)
   last_name=serializers.CharField(max_length=150,allow_blank=True,required=False)

   def validate_company_name(self,value):
      if Company.objects.filter(company_name__iexact=value).exists():
         raise serializers.ValidationError("Company Name Already Exists")
      return value

   def validate_email(self,value):
         if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("email Already Exists")
         return value

   def validate_password(self,value):
       password_validation.validate_password(value)
       return value

class MeSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(
        source="company.company_name", read_only=True, allow_null=True
    )

    class Meta:
        model = User
        fields = ["id", "email", "first_name", "last_name", "role", "company_name"]