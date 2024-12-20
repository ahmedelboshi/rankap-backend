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
    uuid = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    slug=models.SlugField(_("slug"),default="hi")
    points_count = models.IntegerField(_("Points Count"))
    title = models.CharField(_("Title"), max_length=100)
    description = models.TextField(_("Description"))
    business = models.ForeignKey("business.Business", related_name="gifts", on_delete=models.CASCADE, verbose_name=_("Business"))

    image = models.ImageField(_("gift image"), upload_to="gifts/" ,storage=RawMediaCloudinaryStorage())
    
    active = models.BooleanField(_("Active"),default=True)
    created = models.DateTimeField(_("Create"), auto_now=False, auto_now_add=True)
    class Meta:
        verbose_name = _("Business Point Gift")
        verbose_name_plural = _("Business Point Gifts")
        # order=['created']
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
    redeem_code = models.CharField(_("redeem_code"), max_length=12)
    campaign = models.ForeignKey("marketing.Campaign", related_name="points_request",on_delete=models.CASCADE,null=True,blank=True, verbose_name=_("Campaign"))
    business = models.ForeignKey("business.Business", related_name="points_request", on_delete=models.CASCADE)
    points = models.PositiveIntegerField(_("points"),default=1)
    comment = models.TextField(_("comment"),null=True, blank=True)
    used = models.BooleanField(_("used"),default=False)
    valid_from = models.DateTimeField(_("valid from"), auto_now_add=True)
    valid_to = models.DateTimeField(_("valid to"), null=True, blank=True) 

    def save(self, *args, **kwargs):
        print(self.redeem_code)
        if not self.redeem_code:
            self.redeem_code = generate_point_request_redeem_code()
        return super().save(*args, **kwargs)

    def get_client_absolute_url(self):
        return reverse("model_detail", kwargs={"pk": self.pk})
    
    def __str__(self):
        return f"{self.business} {self.points}"

def generate_point_request_redeem_code():
    while True:
        redeem_code = str(uuid4()).replace("-" ,"").replace("P","").replace("0","O").upper()[:9]
         
        if not PointsRequest.objects.filter(redeem_code=redeem_code):
            return redeem_code

class Voucher(models.Model):
    uuid = models.UUIDField(_("uuid"),primary_key=True, default=uuid4, editable=False)
    lead_point = models.ForeignKey("marketing.LeadPoints", related_name="vouchers", verbose_name=_("lead"), on_delete=models.CASCADE)
    valid_from = models.DateTimeField(_("Valid From"), auto_now=False, auto_now_add=False ,null=True, blank=True)
    valid_to = models.DateTimeField(_("Valid To"), auto_now=False, auto_now_add=False,null=True, blank=True)
    used = models.BooleanField(_("Used"), default=False)
    used_at = models.DateTimeField(_("Used At"), null=True, blank=True)
    gift = models.ForeignKey("marketing.BusinessPointGifts", related_name= "vouchers",verbose_name=_("gifts"), on_delete=models.CASCADE)
    redeem_code = models.CharField(_("Redeem Code"),max_length=12, null=True, blank=True)
    earned_at = models.DateTimeField(_("Earned At"), auto_now_add=True)



    def save(self, *args, **kwargs):
        if not self.redeem_code:
            self.redeem_code=generate_voucher_redeem_code(self.lead_point.business)
        super().save(*args, **kwargs)


    class Meta:
        verbose_name = _("Voucher")
        verbose_name_plural = _("Vouchers")
        ordering = ["lead_point","redeem_code"]
    


    def __str__(self) -> str:
        return f"{self.lead_point.lead.user.name} {self.gift.title}"
    
def generate_voucher_redeem_code(business):
    for i in range(100):
        code = str(uuid4()).replace("-" ,"").replace("P","").replace("0","O").upper()[:5]
        redeem_code = code
        
        if not Voucher.objects.filter(redeem_code=redeem_code,lead_point__business=business):
            return redeem_code
        
def generate_voucher_redeem_code2(business):
    for i in range(100):
        numbers = [str(randint(0,9)) for i in range(6)]
        redeem_code = "".join(numbers)
        
        if not Voucher.objects.filter(redeem_code=redeem_code,lead_point__business=business):
            return redeem_code
        
# class Offer(models.Model):
#     title = models.CharField(_("title"), max_length=100)
#     description = models.TextField(_("description"))
#     image = models.ImageField(_("image"), upload_to="offers/")
#     business = models.ForeignKey("business.Business", related_name="offers", on_delete=models.CASCADE, verbose_name=_("business"))
#     price_before = models.PositiveSmallIntegerField(_("price before"))
#     price_after = models.PositiveSmallIntegerField(_("price after"))

#     valid_from = models.DateTimeField(_("valid from"), auto_now=False, auto_now_add=False)
#     valid_to = models.DateTimeField(_("valid to"), auto_now=False, auto_now_add=False)

#     created_at = models.DateTimeField(_("created at"), auto_now_add=True)
#     updated_at = models.DateTimeField(_("updated at"), auto_now=True)

#     class Meta:
#         verbose_name = _("Offer")
#         verbose_name_plural = _("Offers")