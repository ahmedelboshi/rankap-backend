from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from uuid import uuid4
from django.urls import reverse
from cloudinary_storage.storage import RawMediaCloudinaryStorage
from random import randint


User = get_user_model()

    
class Campaign(models.Model):
    uuid = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    title = models.CharField(_("Title"), max_length=50)
    verify_review = models.BooleanField(_("Should Verify Review before sending code"), default=False)
    location = models.ForeignKey("location.Location",null=True, blank=True, on_delete=models.SET_NULL, verbose_name=_("Location"))

    business = models.ForeignKey("business.Business", related_name="campaigns", verbose_name=_("business"), on_delete=models.CASCADE)

    start_date = models.DateTimeField(_("Start Date"), null=True, blank=True)
    end_date = models.DateTimeField(_("End Date"), null=True, blank=True)
    leads = models.ManyToManyField(User, related_name="leads", verbose_name=_("Leads"))

   


    class Meta:
        ordering = ["uuid"]
        verbose_name = _("Campaign")
        verbose_name_plural = _("Campaigns")


    def save(self, *args, **kwargs):
        # validate
        # Todo test this
        if self.location and (self.location.business != self.business):
            raise ValidationError(_("location is not belong to business"))
        if not self.pk:
            pass
        
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    

class Lead(models.Model):
    uuid = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True)
    name = models.CharField(_("Name"), max_length=100, null=True, blank=True)
    email = models.EmailField(_("Email"), null=True, blank=True)
    whatsapp = models.CharField(_("WhatsApp"), max_length=20, null=True, blank=True,unique=True)
    phone_number = models.CharField(_("Phone Number"), max_length=20, null=True, blank=True)
    add_at = models.DateTimeField(_("Added At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)

    def __str__(self):
        if self.user:
            return self.user.phone
        return str(self.phone_number)

    class Meta:
        ordering = ['whatsapp']
        verbose_name = _("Lead")
        verbose_name_plural = _("Leads")



class LeadPoints(models.Model):
    uuid = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, verbose_name=_("Lead"))
    business = models.ForeignKey("business.Business", on_delete=models.CASCADE, verbose_name=_("Business"))
    points = models.IntegerField(_("Points"))
    add_at = models.DateTimeField(_("Added At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)

    def __str__(self):
        return str(self.lead.uuid)
    
    class Meta:
        unique_together = ('lead', 'business')
        ordering = ['lead']
        verbose_name = _("Lead Points")
        verbose_name_plural = _("Lead Points")

class BusinessPointGifts(models.Model):
    points_count = models.IntegerField(_("Points Count"))
    title = models.CharField(_("Title"), max_length=100)
    description = models.TextField(_("Description"))
    business = models.ForeignKey("business.Business", related_name="gifts", on_delete=models.CASCADE, verbose_name=_("Business"))

    image = models.ImageField(_("gift image"), upload_to="gifts/" ,storage=RawMediaCloudinaryStorage())
    
    active = models.BooleanField(_("active"),default=True)

    class Meta:
        unique_together = ('business', 'points_count')
        verbose_name = _("Business Point Gift")
        verbose_name_plural = _("Business Point Gifts")

    def __str__(self):
        return self.title

class TransactionLogs(models.Model):
    uuid = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, verbose_name=_("Lead"))
    business = models.ForeignKey("business.Business", on_delete=models.CASCADE, verbose_name=_("Business"))

    description = models.TextField(_("Description"))
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)

    def __str__(self):
        return f"{self.lead.uuid} {self.business.title} {self.description[:10]}"
    
    class Meta:
        ordering = ['-created_at', 'lead']
        verbose_name = _("Transaction Log")
        verbose_name_plural = _("Transaction Logs")



class PointsRequest(models.Model):
    uuid = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    campaign = models.ForeignKey("marketing.Campaign", related_name="points_request",on_delete=models.CASCADE, verbose_name=_("Campaign"))

    amount = models.PositiveIntegerField(_("amount"),default=1)
    comment = models.TextField(_("comment"),null=True, blank=True)
    used = models.BooleanField(_("used"),default=False)
    start_date = models.DateTimeField(_("Start Date"), null=True, blank=True)
    end_date = models.DateTimeField(_("End Date"), null=True, blank=True)

    def get_client_absolute_url(self):
        return reverse("model_detail", kwargs={"pk": self.pk})
    
    def __str__(self):
        return f"{self.campaign.title} {self.amount}"

class Voucher(models.Model):
    uuid = models.UUIDField(_("uuid"),primary_key=True, default=uuid4, editable=False)
    lead_point = models.ForeignKey("marketing.LeadPoints", related_name="vouchers", verbose_name=_("lead"), on_delete=models.CASCADE)
    valid_from = models.DateTimeField(_("Valid From"), auto_now=False, auto_now_add=False ,null=True, blank=True)
    valid_to = models.DateTimeField(_("Valid To"), auto_now=False, auto_now_add=False,null=True, blank=True)
    used = models.BooleanField(_("Used"), default=False)
    used_at = models.DateTimeField(_("Used At"), null=True, blank=True)
    gift = models.ForeignKey("marketing.BusinessPointGifts", related_name= "vouchers",verbose_name=_("gifts"), on_delete=models.CASCADE)
    redeem_code = models.PositiveIntegerField(_("Redeem Code"), null=True, blank=True)

    def generate_redeem_code(self):
        business = self.lead_point.business
        for i in range(10):
            code = randint(100000000, 999999999)
            self.redeem_code = str(code)
            try:
                self.objects.get(redeem_code=self.redeem_code,business=business)
            except self.model.DoesNotExist:
                break
        self.save()
        # validate redeem code not used in business before

    class Meta:
        verbose_name = _("Voucher")
        verbose_name_plural = _("Vouchers")
        ordering = ["lead_point","redeem_code"]


    def __str__(self) -> str:
        return f"{self.lead_point.lead.name} {self.gift.title}"