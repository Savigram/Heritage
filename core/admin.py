from django.contrib import admin
from .models import Profile, Property, InsurancePolicy, Beneficiary, Family, Asset, Heir

@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "price", "status", "created_at")
    list_filter = ("status", "property_type")
    search_fields = ("title", "location", "owner__username")

@admin.register(InsurancePolicy)
class PolicyAdmin(admin.ModelAdmin):
    list_display = ("provider", "policy_number", "user", "coverage_amount", "end_date")
    search_fields = ("provider", "policy_number", "user__username")

@admin.register(Family)
class FamilyAdmin(admin.ModelAdmin):
    list_display = ("name", "created_by")
    filter_horizontal = ("members",)

@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = ("name", "family", "asset_type", "value")

admin.site.register([Profile, Beneficiary, Heir])

from .models import Category, FamilyProfile, Holding


class HoldingInline(admin.TabularInline):
    model = Holding
    extra = 1


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("title", "icon", "order")
    list_editable = ("order",)
    inlines = [HoldingInline]


@admin.register(Holding)
class HoldingAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "value", "status", "updated_at")
    list_filter = ("category", "status")
    search_fields = ("name", "detail")


@admin.register(FamilyProfile)
class FamilyProfileAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return not FamilyProfile.objects.exists()  # only one allowed