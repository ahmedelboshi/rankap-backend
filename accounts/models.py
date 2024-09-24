from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
    Group,
)
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
import uuid


class CustomUserManager(BaseUserManager):
    """Custom manager to handle the creation of users and superusers."""

    def create_user(self, phone, password=None, **extra_fields):
        """Create and return a regular user with a phone and password."""
        if not phone:
            raise ValueError(_("The Phone number must be set"))
        user = self.model(phone=phone, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)

        # Automatically add to the "staff" group
        staff_group, created = Group.objects.get_or_create(name="staff")
        user.groups.add(staff_group)

        return user

    def create_superuser(self, phone, password=None, **extra_fields):
        """Create and return a superuser with phone, password, and admin privileges."""
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError(_("Superuser must have is_staff=True."))
        if extra_fields.get("is_superuser") is not True:
            raise ValueError(_("Superuser must have is_superuser=True."))

        return self.create_user(phone, password, **extra_fields)


class CustomUser(AbstractBaseUser, PermissionsMixin):
    """Custom user model that uses phone number instead of username or email."""

    # uuid = models.UUIDField(
    #     unique=True, editable=False, primary_key=True, default=uuid.uuid4
    # )
    # username = models.CharField(_("username"), max_length=150, blank=True)
    phone = models.CharField(_("phone number"), max_length=15, unique=True)
    email = models.EmailField(_("email address"), blank=True, null=True)
    name = models.CharField(_("name"), max_length=30, blank=True)
    is_active = models.BooleanField(_("active"), default=True)
    is_staff = models.BooleanField(_("staff status"), default=False)
    date_joined = models.DateTimeField(_("date joined"), default=timezone.now)

    objects = CustomUserManager()

    USERNAME_FIELD = "phone"
    REQUIRED_FIELDS = ["name"]

    class Meta:
        verbose_name = _("user")
        verbose_name_plural = _("users")

    def __str__(self):
        return self.phone
