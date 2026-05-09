from django.urls import reverse
from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model

from shop.models import ClientShippingAddress


class ShippingAddressTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.user1 = User.objects.create_user(phone="30000000000", password="pass", name="User1")
        self.user2 = User.objects.create_user(phone="40000000000", password="pass", name="User2")
        self.client.force_authenticate(user=self.user1)

    def test_create_and_list_addresses(self):
        url = reverse('shipping-address-list')
        payload = {'address': {'line1': '123 Main St', 'city': 'TestCity'}}
        resp = self.client.post(url, data=payload, format='json')
        self.assertEqual(resp.status_code, 201)
        self.assertTrue(ClientShippingAddress.objects.filter(client=self.user1).exists())

        # create an address for other user directly
        ClientShippingAddress.objects.create(client=self.user2, address={'line1': 'Other'})

        # list should return only current user's addresses
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.data), 1)

    def test_cannot_access_other_user_address(self):
        addr2 = ClientShippingAddress.objects.create(client=self.user2, address={'a': 'b'})
        url = reverse('shipping-address-detail', kwargs={'pk': addr2.pk})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 404)

    def test_retrieve_updates_last_use(self):
        addr = ClientShippingAddress.objects.create(client=self.user1, address={'a': 'b'})
        url = reverse('shipping-address-detail', kwargs={'pk': addr.pk})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        addr.refresh_from_db()
        self.assertIsNotNone(addr.last_use_at)

    def test_update_and_delete(self):
        addr = ClientShippingAddress.objects.create(client=self.user1, address={'a': 'b'})
        url = reverse('shipping-address-detail', kwargs={'pk': addr.pk})
        resp = self.client.patch(url, data={'address': {'line1': 'New'}}, format='json')
        self.assertEqual(resp.status_code, 200)
        addr.refresh_from_db()
        self.assertEqual(addr.address.get('line1'), 'New')

        resp = self.client.delete(url)
        self.assertEqual(resp.status_code, 204)
        self.assertFalse(ClientShippingAddress.objects.filter(pk=addr.pk).exists())
