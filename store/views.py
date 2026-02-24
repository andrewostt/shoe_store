from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.db.models import Q
from django.shortcuts import redirect, render

from .models import Product, Profile, Supplier


def login_view(request):
    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            return redirect("product_list")
    else:
        form = AuthenticationForm(request)

    return render(request, "store/login.html", {"form": form})


def logout_view(request):
    logout(request)
    return redirect("login")


def product_list(request):
    products = (
        Product.objects.select_related("category", "supplier", "manufacturer", "unit")
        .all()
        .order_by("id")
    )
    profile = None
    role_name = "Гость"
    is_manager = False
    is_admin = False
    if request.user.is_authenticated:
        profile = (
            Profile.objects.select_related("role").filter(user=request.user).first()
        )
        if profile:
            role_name = profile.role.name
            is_admin = role_name == "Администратор"
            is_manager = role_name in ("Менеджер", "Администратор")

    q = request.GET.get("q", "").strip()
    supplier_id = request.GET.get("supplier", "").strip()
    sort = request.GET.get("sort", "").strip()

    suppliers = Supplier.objects.order_by("name")
    if is_manager:
        if q:
            products = products.filter(
                Q(name__icontains=q)
                | Q(sku__icontains=q)
                | Q(description__icontains=q)
                | Q(category__name__icontains=q)
                | Q(manufacturer__name__icontains=q)
                | Q(supplier__name__icontains=q)
                | Q(unit__name__icontains=q)
            )
        if supplier_id and supplier_id != "all":
            products = products.filter(supplier_id=supplier_id)
        if sort == "stock_asc":
            products = products.order_by("stock")
        elif sort == "stock_desc":
            products = products.order_by("-stock")

    return render(
        request,
        "store/product_list.html",
        {
            "products": products,
            "profile": profile,
            "role_name": role_name,
            "is_manager": is_manager,
            "is_admin": is_admin,
            "suppliers": suppliers,
            "q": q,
            "supplier_id": supplier_id or "all",
            "sort": sort,
        },
    )
