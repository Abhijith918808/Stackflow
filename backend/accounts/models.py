from django.db import models
from django.contrib.auth.models import AbstractUser,BaseUserManager

class Company(models.Model):
    company_name = models.CharField(max_length=100,unique=True)
    allow_negative_stock= models.BooleanField(default=False)
    created_at= models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.company_name


class Manageuser(BaseUserManager):
    use_in_migrations=True
    def create_user(self,email,password=None,**extra_fields):
        if not email:
            raise ValueError("Email is Required")
        email=self.normalize_email(email)
        user=self.model(email=email,**extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    def create_superuser(self,email,password=None,**extra_fields):
        extra_fields.setdefault("is_staff",True)
        extra_fields.setdefault("is_superuser",True)
        extra_fields.setdefault("role","admin")
        return self.create_user(email,password,**extra_fields)

class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN="admin","Admin"
        MANAGER="manager","Manager"
        STAFF="staff","Staff"

    username=None
    email=models.EmailField(unique=True)
    company=models.ForeignKey(
            Company,on_delete=models.CASCADE,related_name="users",null=True,blank=True,
        )
    role=models.CharField(max_length=10,choices=Role.choices,default=Role.STAFF)

    USERNAME_FIELD="email"
    REQUIRED_FIELDS=[]
    objects=Manageuser()
    def __str__(self):
            return self.email