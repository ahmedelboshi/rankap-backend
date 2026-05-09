from django.db import models
import uuid
from django.conf import settings

# Create your models here.

def get_image_upload_path(instance, prefix, filename):
    return f'{prefix}/{instance.business.slug}/{filename}'

def category_image_upload_path(instance, filename):
    return get_image_upload_path(instance, 'category_images', filename)

def product_image_upload_path(instance, filename):
    return get_image_upload_path(instance, 'product_images', filename)

class Category(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    business = models.ForeignKey('business.Business', on_delete=models.CASCADE, related_name='categories')
    
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255)
    image = models.ImageField(upload_to=category_image_upload_path, blank=True, null=True)

    def __str__(self):
        return self.name

class Product(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    business = models.ForeignKey('business.Business', on_delete=models.CASCADE, related_name='products')
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255)
    description = models.TextField(blank=True, null=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    ingredients = models.TextField(blank=True, null=True)
    image = models.ImageField(upload_to=product_image_upload_path, blank=True, null=True)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name='products')
    
    def __str__(self):
        return self.name
    
class BranchProduct(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    branch = models.ForeignKey('business.Branch', on_delete=models.CASCADE, related_name='branch_products')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='branch_products')
    price = models.DecimalField(max_digits=10, decimal_places=2)
    active = models.BooleanField(default=True)
    
    class Meta:
        unique_together = ('branch', 'product')

    def __str__(self):
        return f"{self.branch.name} - {self.product.name}"
    

def create_order(branch, client, branch_products, cost_details, total_price, shipping_address=None, order_type='pickup', status='pending', notes=None):
    items = []
    for item in branch_products:
        if isinstance(item, (list, tuple)) and len(item) >= 2:
            bp_obj, qty = item[0], int(item[1])
        else:
            bp_obj = item
            qty = 1

        items.append({
            "name": bp_obj.product.name,
            "quantity": qty,
            "price": str(bp_obj.price),
        })

    order_details = {"items": items}


    order = Order.objects.create(
        branch=branch,
        client=client,
        order_details=order_details,
        total_price=total_price,
        cost_details=cost_details,
        address=shipping_address,
        order_type=order_type,
        status=status,
        notes=notes,
    )
    return order

class ClientShippingAddress(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    client = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='shipping_addresses')
    address =models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)
    last_use_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.client.name} - {self.address}"

class Order(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order_types = (
        ('delivery', 'Delivery'),
        ('pickup', 'Pickup'),
    )
    order_type = models.CharField(max_length=20, choices=order_types, default='pickup')
    # Order status/state
    ORDER_STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('preparing', 'Preparing'),
        ('ready_for_pickup', 'Ready for pickup'),
        ('out_for_delivery', 'Out for delivery'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
        ('refunded', 'Refunded'),
    )
    status = models.CharField(max_length=32, choices=ORDER_STATUS_CHOICES, default='pending')
    branch = models.ForeignKey('business.Branch', on_delete=models.CASCADE, related_name='orders')
    client = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='orders')
    order_details = models.JSONField()
    cost_details = models.JSONField()
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    address = models.ForeignKey(ClientShippingAddress, on_delete=models.SET_NULL, null=True, related_name='orders')
    # Optional free-text notes for the order (client or admin)
    notes = models.TextField(blank=True, null=True)
    
    def __str__(self):
        return f"Order {self.pk} by {self.client.name} at {self.created_at}"
    
    def order_summary(self):
        summary = f"Order Summary for Order {self.pk}:\n"
        for item in self.order_details.get('items', []):
            summary += f"- {item['name']} x {item['quantity']} @ {item['price']} each\n"
        summary += f"Total Price: {self.total_price}\n"
        return summary

