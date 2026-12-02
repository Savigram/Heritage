from decimal import Decimal
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase
from .models import Asset, Family, Heir, Property


class AccessTests(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("alice", password="pass12345!")
        self.b = User.objects.create_user("bob", password="pass12345!")
        self.prop = Property.objects.create(owner=self.a, title="House", price=1000, location="Aba")

    def test_login_required(self):
        r = self.client.get("/properties/")
        self.assertEqual(r.status_code, 302)

    def test_cannot_delete_others_property(self):
        self.client.login(username="bob", password="pass12345!")
        r = self.client.post(f"/properties/{self.prop.pk}/delete/")
        self.assertEqual(r.status_code, 404)
        self.assertTrue(Property.objects.filter(pk=self.prop.pk).exists())

    def test_profile_created_on_signup(self):
        self.assertTrue(hasattr(self.a, "profile"))


class HeirTests(TestCase):
    def test_percentages_cannot_exceed_100(self):
        u = User.objects.create_user("carl", password="pass12345!")
        fam = Family.objects.create(name="F", created_by=u)
        asset = Asset.objects.create(family=fam, name="Land", asset_type="land", value=500)
        Heir.objects.create(asset=asset, name="A", relationship="son", percentage=Decimal("60"))
        h = Heir(asset=asset, name="B", relationship="daughter", percentage=Decimal("50"))
        with self.assertRaises(ValidationError):
            h.full_clean()