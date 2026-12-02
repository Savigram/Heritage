import os

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render

from .models import (Asset, Category, Family, FamilyProfile, Holding,
                     InsurancePolicy, Property)

from datetime import timedelta

from django.db.models import Sum
from django.utils import timezone

from .models import (Asset, Category, Family, FamilyProfile, Holding,
                     InsurancePolicy, Property)
# ---------- SIGNUP ----------
def signup(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip()
        p1 = request.POST.get("password1", "")
        p2 = request.POST.get("password2", "")

        error = None
        if not username or not p1:
            error = "Username and password are required."
        elif p1 != p2:
            error = "Passwords do not match."
        elif User.objects.filter(username__iexact=username).exists():
            error = "That username is already taken."
        else:
            try:
                validate_password(p1)
            except ValidationError as e:
                error = " ".join(e.messages)

        if error:
            messages.error(request, error)
            return render(request, "registration/signup.html",
                          {"username": username, "email": email})

        user = User.objects.create_user(username=username, email=email, password=p1)
        login(request, user)
        return redirect("dashboard")

    return render(request, "registration/signup.html")


# ---------- DASHBOARD ----------
@login_required
def dashboard(request):
    profile = FamilyProfile.objects.first() or FamilyProfile(name="Our Family")
    latest = Holding.objects.order_by("-updated_at").first()

    family = {
        "name": profile.name,
        "note": profile.note,
        "updated": latest.updated_at.strftime("%B %Y") if latest else "not yet",
    }

    total = 0
    expected = 0
    count = 0
    sections = []

    for cat in Category.objects.prefetch_related("holdings"):
        items = list(cat.holdings.all())
        sec_total = 0
        for h in items:
            count += 1
            value = h.value or 0
            if h.status == "expected":
                expected += value
            else:
                sec_total += value
        total += sec_total
        sections.append({
            "title": cat.title,
            "icon": cat.icon,
            "items": items,
            "total": sec_total,
        })

    return render(request, "dashboard.html", {
        "family": family,
        "sections": sections,
        "currency": profile.currency,
        "total": total,
        "expected": expected,
        "item_count": count,
    })


# ---------- READ-ONLY PAGES ----------
@login_required
def property_list(request):
    return render(request, "realestate/list.html",
                  {"properties": Property.objects.all()})


@login_required
def policy_list(request):
    return render(request, "insurance/list.html",
                  {"policies": InsurancePolicy.objects.all()})


@login_required
def policy_detail(request, pk):
    policy = get_object_or_404(InsurancePolicy, pk=pk)
    return render(request, "insurance/detail.html", {"policy": policy})


@login_required
def family_list(request):
    return render(request, "inheritance/families.html",
                  {"families": Family.objects.all()})


@login_required
def family_detail(request, pk):
    family = get_object_or_404(Family, pk=pk)
    return render(request, "inheritance/family_detail.html",
                  {"family": family, "assets": family.assets.all()})


@login_required
def asset_detail(request, pk):
    asset = get_object_or_404(Asset, pk=pk)
    return render(request, "inheritance/asset_detail.html", {"asset": asset})


@login_required
def asset_document(request, pk):
    asset = get_object_or_404(Asset, pk=pk)
    if not asset.document:
        raise Http404("No document.")
    return FileResponse(asset.document.open("rb"),
                        filename=os.path.basename(asset.document.name))


# ---------- PROFILE ----------
@login_required
def profile(request):
    return render(request, "profile.html")

@login_required
def dashboard(request):
    today = timezone.localdate()
    profile = FamilyProfile.objects.first() or FamilyProfile(name="Our Family")
    latest = Holding.objects.order_by("-updated_at").first()

    family = {
        "name": profile.name,
        "note": profile.note,
        "updated": latest.updated_at.strftime("%B %Y") if latest else "not yet",
    }

    # Main holdings (Categories and Holdings)
    total = 0
    expected = 0
    count = 0
    sections = []
    for cat in Category.objects.prefetch_related("holdings"):
        items = list(cat.holdings.all())
        sec_total = 0
        for h in items:
            count += 1
            value = h.value or 0
            if h.status == "expected":
                expected += value
            else:
                sec_total += value
        total += sec_total
        sections.append({"title": cat.title, "icon": cat.icon,
                         "items": items, "total": sec_total})

    # Other records added in the admin
    properties = Property.objects.all()
    policies = InsurancePolicy.objects.prefetch_related("beneficiaries")
    families = Family.objects.prefetch_related("assets__heirs")

    return render(request, "dashboard.html", {
        "family": family,
        "currency": profile.currency,
        "sections": sections,
        "total": total,
        "expected": expected,
        "item_count": count,

        "properties": properties,
        "property_total": properties.aggregate(t=Sum("price"))["t"] or 0,
        "policies": policies,
        "coverage_total": policies.aggregate(t=Sum("coverage_amount"))["t"] or 0,
        "families": families,
        "asset_total": Asset.objects.aggregate(t=Sum("value"))["t"] or 0,

        # for the bell dot in base.html
        "expiring": policies.filter(end_date__gte=today,
                                    end_date__lte=today + timedelta(days=60)),
        "expired": policies.filter(end_date__lt=today).count(),
    })


@login_required
def dashboard(request):
    return render(request, "dashboard.html")