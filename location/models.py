from django.db import models
import uuid
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _

User = get_user_model()

# Create your models here.
class Location(models.Model):
    uuid = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    business = models.ForeignKey("business.Business", related_name="locations", verbose_name=_("Business"), on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    description = models.TextField()
    location_id = models.CharField(_("Location ID"), max_length=250)
    review_url = models.URLField(_("Review URL"))
    data = models.JSONField(_("Data"),default=dict,null=True,blank=True) 
    active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name