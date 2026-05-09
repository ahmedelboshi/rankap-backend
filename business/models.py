from typing import Iterable
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password, check_password
from cloudinary_storage.storage import RawMediaCloudinaryStorage
from django.utils.text import slugify
from uuid import uuid4

User = get_user_model()



# Create your models here.
class Business(models.Model):
    uuid = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    slug=models.SlugField(_("slug"),unique=True)

    owner = models.OneToOneField(User, related_name="business", verbose_name=_("Owner"), on_delete=models.CASCADE)
    title = models.CharField(_("Title"), max_length=100, null=True, blank=True)
    description = models.TextField(_("Description"), null=True, blank=True)

    logo = models.ImageField(_("logo"), upload_to="media/business/logos",null=True)
    hero_image = models.ImageField(_("hero image"), upload_to="media/business/hero-images",null=True)
    add_at = models.DateTimeField(_("Added At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    active = models.BooleanField(_("is active"),default=True)
    def __str__(self):
        return self.title

    class Meta:
        verbose_name = _("Business")
        verbose_name_plural = _("Businesses")

    def save(self, *args, **kwargs):
        if not self.slug:
            slug= generate_business_slug(self.title)
            self.slug = slug
        super().save(*args, **kwargs)

def generate_business_slug(title):
    base_slug = slugify(title)
    slug = base_slug
    counter = 1

    while Business.objects.filter(slug=slug).exists():
        slug = f"{base_slug}_{counter}"
        counter += 1
    return slug
class Pos(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    business = models.ForeignKey(Business, related_name="pos", verbose_name=_("Business"), on_delete=models.CASCADE)
    username = models.CharField(_("username"), max_length=50)
    password = models.CharField(_("password"), max_length=128)  # Increase max length to store hashed password

    class Meta:
        unique_together = ("business", "username")
        verbose_name = _("POS")
        verbose_name_plural = _("POS")

    def __str__(self):
        return f"{self.business.title} {self.username}"

    def set_password(self, raw_password):
        """
        Set the password for the POS after hashing it.
        """
        self.password = make_password(raw_password)

    def check_password(self, raw_password):
        """
        Check if the given raw_password matches the hashed password.
        """
        return check_password(raw_password, self.password)

    def save(self, *args, **kwargs):
        # Ensure the password is hashed before saving
        # if not self.password.startswith('pbkdf2_'):  # Skip hashing if it's already hashed
        self.password = make_password(self.password)
        
        return super().save(*args, **kwargs)
    
def generate_slug():
    for b in Business.objects.all():
        base_slug=slugify(b.title)
        
class Branch(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    business = models.ForeignKey(Business, related_name="branches", verbose_name=_("Business"), on_delete=models.CASCADE)
    name = models.CharField(_("Branch Name"), max_length=100)
    slug = models.SlugField(_("Branch Slug"), max_length=100)
    address = models.TextField(_("Branch Address"), null=True, blank=True)
    active = models.BooleanField(_("Is Active"), default=True)
    class Meta:
        verbose_name = _("Branch")
        verbose_name_plural = _("Branches")

    def __str__(self):
        return f"{self.business.title} - {self.name}"