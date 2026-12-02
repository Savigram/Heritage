from decimal import Decimal

from django.conf import settings
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.files.storage import FileSystemStorage
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Sum
from django.db.models.signals import post_save
from django.dispatch import receiver

MONEY = [MinValueValidator(Decimal("0"))]
PERCENT = [MinValueValidator(Decimal("0.01")), MaxValueValidator(Decimal("100"))]


def private_storage():
    return FileSystemStorage(location=settings.PRIVATE_ROOT)


class Profile(models.Model):
    ROLE_CHOICES = [("client", "Client"), ("agent", "Agent")]
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    phone = models.CharField(max_length=20, blank=True)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default="client")

    def __str__(self):
        return self.user.username


@receiver(post_save, sender=User)
def create_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)


class Property(models.Model):
    TYPE_CHOICES = [("house", "House"), ("land", "Land"), ("apartment", "Apartment"), ("commercial", "Commercial")]
    STATUS_CHOICES = [("sale", "For Sale"), ("rent", "For Rent"), ("sold", "Sold")]
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="properties")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=14, decimal_places=2, validators=MONEY)
    location = models.CharField(max_length=255)
    property_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default="house")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="sale")
    image = models.ImageField(upload_to="properties/", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "properties"

    def __str__(self):
        return self.title


class InsurancePolicy(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="policies")
    policy_type = models.CharField(max_length=50)
    provider = models.CharField(max_length=150)
    policy_number = models.CharField(max_length=100)
    premium = models.DecimalField(max_digits=12, decimal_places=2, validators=MONEY)
    coverage_amount = models.DecimalField(max_digits=14, decimal_places=2, validators=MONEY)
    start_date = models.DateField()
    end_date = models.DateField()

    class Meta:
        ordering = ["-start_date"]
        constraints = [
            models.UniqueConstraint(fields=["user", "policy_number"], name="unique_policy_per_user"),
        ]

    def clean(self):
        if self.start_date and self.end_date and self.end_date <= self.start_date:
            raise ValidationError("End date must be after the start date.")

    def __str__(self):
        return f"{self.provider} - {self.policy_number}"


class SharedPercentage(models.Model):
    """Base for Beneficiary and Heir: total for one parent can't pass 100%."""
    name = models.CharField(max_length=150)
    relationship = models.CharField(max_length=50)
    percentage = models.DecimalField(max_digits=5, decimal_places=2, validators=PERCENT)

    parent_field = None  # set in subclasses

    class Meta:
        abstract = True

    def clean(self):
        parent_id = getattr(self, f"{self.parent_field}_id")
        if parent_id and self.percentage is not None:
            siblings = type(self).objects.filter(**{self.parent_field: parent_id}).exclude(pk=self.pk)
            used = siblings.aggregate(t=Sum("percentage"))["t"] or 0
            if used + self.percentage > 100:
                raise ValidationError(f"Total would exceed 100% (currently {used}%).")

    def __str__(self):
        return f"{self.name} ({self.percentage}%)"


class Beneficiary(SharedPercentage):
    parent_field = "policy"
    policy = models.ForeignKey(InsurancePolicy, on_delete=models.CASCADE, related_name="beneficiaries")


class Family(models.Model):
    name = models.CharField(max_length=150)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="families_created")
    members = models.ManyToManyField(User, related_name="families", blank=True)

    class Meta:
        verbose_name_plural = "families"

    def __str__(self):
        return self.name


class Asset(models.Model):
    family = models.ForeignKey(Family, on_delete=models.CASCADE, related_name="assets")
    name = models.CharField(max_length=150)
    asset_type = models.CharField(max_length=50)
    value = models.DecimalField(max_digits=14, decimal_places=2, validators=MONEY)
    description = models.TextField(blank=True)
    document = models.FileField(upload_to="documents/", storage=private_storage, blank=True)

    def __str__(self):
        return self.name


class Heir(SharedPercentage):
    parent_field = "asset"
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name="heirs")
    conditions = models.TextField(blank=True)


    class FamilyProfile(models.Model):
        name = models.CharField(max_length=150, default="Our Family")
        currency = models.CharField(max_length=5, default="₦")
        note = models.CharField(
        max_length=255, blank=True,
        default="Figures are entered by the family administrator for awareness only.",
    )

    class Meta:
        verbose_name = "family profile"

    def __str__(self):
        return self.name


class Category(models.Model):
    title = models.CharField(max_length=100)
    icon = models.CharField(max_length=8, blank=True, default="📁", help_text="One emoji")
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "title"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.title


class Holding(models.Model):
    STATUS_CHOICES = [
        ("owned", "Owned"),
        ("active", "Active"),
        ("expected", "Expected"),
        ("pending", "Pending"),
    ]
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="holdings")
    name = models.CharField(max_length=150)
    detail = models.CharField(max_length=255, blank=True)
    value = models.DecimalField(max_digits=16, decimal_places=2, null=True, blank=True,
                                help_text="Leave empty if there is no figure")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="owned",
                              help_text="'Expected' items are not counted in the total")
    order = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["order", "name"]

    def __str__(self):
        return self.name

class FamilyProfile(models.Model):
    name = models.CharField(max_length=150, default="Our Family")
    currency = models.CharField(max_length=5, default="$")
    note = models.CharField(
        max_length=255, blank=True,
        default="Figures are entered by the family administrator for awareness only.",
    )

    class Meta:
        verbose_name = "family profile"

    def __str__(self):
        return self.name


class Category(models.Model):
    title = models.CharField(max_length=100)
    icon = models.CharField(max_length=8, blank=True, default="📁", help_text="One emoji")
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "title"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.title


class Holding(models.Model):
    STATUS_CHOICES = [
        ("owned", "Owned"),
        ("active", "Active"),
        ("expected", "Expected"),
        ("pending", "Pending"),
    ]
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="holdings")
    name = models.CharField(max_length=150)
    detail = models.CharField(max_length=255, blank=True)
    value = models.DecimalField(max_digits=16, decimal_places=2, null=True, blank=True,
                                help_text="Leave empty if there is no figure")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="owned",
                              help_text="'Expected' items are not counted in the total")
    order = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["order", "name"]

    def __str__(self):
        return self.name

    @property
    def badge_class(self):
        if self.status == "expected":
            return "border-gold/40 bg-gold/10 text-gold"
        return "border-emerald-400/40 bg-emerald-400/10 text-emerald-300"