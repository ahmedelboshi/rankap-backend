from django.urls import reverse
from django.test import override_settings
from rest_framework.test import APITestCase, APIRequestFactory
from rest_framework import status
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta

from marketing.models import Lead, LeadPoints, BusinessPointGifts, Voucher, PointsRequest
from business.models import Business, Branch
from shop.models import Category, Product, BranchProduct
from client.marketing_views import BranchProductsView


@override_settings(MEDIA_FULL_URL="http://testserver/media")
class MarketingViewsTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        # lead user
        self.user = User.objects.create_user(phone="10000000000", password="pass", name="User")
        self.lead = Lead.objects.create(user=self.user)

        # business owner and business
        self.owner = User.objects.create_user(phone="20000000000", password="pass", name="Owner")
        self.business = Business.objects.create(owner=self.owner, title="Test Business", slug="test-business", active=True)
        self.branch = Branch.objects.create(business=self.business, name="Main Branch", slug="main", active=True)

        # authenticate client as lead user
        self.client.force_authenticate(user=self.user)
        self.factory = APIRequestFactory()

    def test_lead_points_list_view(self):
        lp = LeadPoints.objects.create(lead=self.lead, business=self.business, points=15)
        url = reverse('lead-points-list')
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data), 1)
        self.assertEqual(resp.data[0]['points'], 15)

    def test_business_detail_view(self):
        gift = BusinessPointGifts.objects.create(business=self.business, points_count=5, title='Gift1', description='desc', image='gifts/img.jpg', active=True, slug='gift1')
        lp = LeadPoints.objects.create(lead=self.lead, business=self.business, points=10)
        Voucher.objects.create(lead_point=lp, gift=gift, redeem_code='ABC123', used=False)

        url = reverse('business-detail', kwargs={'slug': self.business.slug})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.data
        self.assertIn('business', data)
        self.assertIn('gifts', data)
        self.assertIn('vouchers', data)
        self.assertIn('lead_point', data)

    def test_branch_products_view(self):
        category = Category.objects.create(business=self.business, name='Cat', slug='cat')
        product = Product.objects.create(business=self.business, name='Prod1', slug='prod1', price=10.00, description='desc', category=category)
        BranchProduct.objects.create(branch=self.branch, product=product, price=9.00, active=True)

        request = self.factory.get('/')
        response = BranchProductsView.as_view()(request, business_slug=self.business.slug, branch_slug=self.branch.slug)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        result = response.data
        # find our category in result
        found = False
        for c in result:
            if c.get('category', {}).get('pk') == category.pk:
                found = True
                self.assertEqual(len(c.get('product', [])), 1)
        self.assertTrue(found)

    def test_lead_point_detail_view(self):
        lp = LeadPoints.objects.create(lead=self.lead, business=self.business, points=7)
        url = reverse('lead-point-detail', kwargs={'pk': lp.pk})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn('business', resp.data)
        self.assertIn('gifts', resp.data)
        self.assertIn('points', resp.data)

    def test_claim_gift_view(self):
        gift = BusinessPointGifts.objects.create(business=self.business, points_count=3, title='G', description='d', image='gifts/g.jpg', active=True, slug='g')
        lp = LeadPoints.objects.create(lead=self.lead, business=self.business, points=5)

        url = reverse('claim-gift', kwargs={'business_slug': self.business.slug, 'gift_pk': gift.pk})
        resp = self.client.post(url)
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertIn('voucher', resp.data)
        self.assertIn('lead_point', resp.data)
        lp.refresh_from_db()
        self.assertEqual(lp.points, 2)

    def test_redeem_points_view(self):
        redeem_code = 'REDEEM1'
        pr = PointsRequest.objects.create(redeem_code=redeem_code, business=self.business, points=4, used=False, valid_from=timezone.now() - timedelta(days=1), valid_to=timezone.now() + timedelta(days=1))
        url = reverse('redeem-code')
        resp = self.client.post(url, data={'redeem_code': redeem_code})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        pr.refresh_from_db()
        self.assertTrue(pr.used)
        # lead point should exist and have points
        lp = LeadPoints.objects.get(lead=self.lead, business=self.business)
        self.assertEqual(lp.points, 4)

    def test_voucher_list_view(self):
        gift = BusinessPointGifts.objects.create(business=self.business, points_count=2, title='G2', description='d2', image='gifts/g2.jpg', active=True, slug='g2')
        lp = LeadPoints.objects.create(lead=self.lead, business=self.business, points=5)
        Voucher.objects.create(lead_point=lp, gift=gift, redeem_code='V1', used=False)

        url = reverse('voucher-list')
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertTrue(len(resp.data) >= 1)

    def test_order_create_view(self):
        # create product and branch product
        category = Category.objects.create(business=self.business, name='CatOrder', slug='cat-order')
        product = Product.objects.create(business=self.business, name='OrderProd', slug='order-prod', price=5.00, description='desc', category=category)
        bp = BranchProduct.objects.create(branch=self.branch, product=product, price=4.50, active=True)

        url = reverse('order-create')
        payload = {
            'branch_pk': str(self.branch.pk),
            'items': [
                {'branch_product_id': str(bp.pk), 'quantity': 2}
            ],
            'order_type': 'pickup'
        }
        resp = self.client.post(url, data=payload, format='json')
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertIn('id', resp.data)
        from shop.models import Order
        order = Order.objects.get(pk=resp.data['id'])
        self.assertEqual(str(order.total_price), resp.data['total_price'])
