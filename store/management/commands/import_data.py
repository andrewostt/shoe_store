import calendar
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from openpyxl import load_workbook

from store.models import (
    Category,
    Manufacturer,
    Order,
    OrderItem,
    OrderStatus,
    PickupPoint,
    Product,
    Profile,
    Role,
    Supplier,
    Unit,
)


def excel_date(value):
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        value = value.strip()
        # Expected format like "30.02.2025"
        if "." in value:
            try:
                return datetime.strptime(value, "%d.%m.%Y").date()
            except ValueError:
                try:
                    day_s, month_s, year_s = value.split(".")
                    day = int(day_s)
                    month = int(month_s)
                    year = int(year_s)
                    last_day = calendar.monthrange(year, month)[1]
                    day = min(day, last_day)
                    return date(year, month, day)
                except Exception:
                    return None
    base = date(1899, 12, 30)
    return base + timedelta(days=int(value))


def iter_rows(path):
    wb = load_workbook(path, data_only=True)
    ws = wb.active
    for row in ws.iter_rows(values_only=True):
        yield [cell.strip() if isinstance(cell, str) else cell for cell in row]


class Command(BaseCommand):
    help = "Import initial data from provided xlsx files"

    def add_arguments(self, parser):
        parser.add_argument("--data-dir", required=True)

    def handle(self, *args, **options):
        data_dir = Path(options["data_dir"])

        # Users
        users_path = data_dir / "user_import.xlsx"
        rows = list(iter_rows(users_path))
        for row in rows[1:]:
            if not row or not row[0]:
                continue
            role_name, full_name, login, password = row[:4]
            role, _ = Role.objects.get_or_create(name=role_name)
            user, created = User.objects.get_or_create(
                username=login, defaults={"first_name": full_name}
            )
            if created:
                user.set_password(password)
                user.save()
            Profile.objects.get_or_create(
                user=user, defaults={"role": role, "full_name": full_name}
            )

        # Products
        products_path = data_dir / "Tovar.xlsx"
        rows = list(iter_rows(products_path))
        for r in rows[1:]:
            if not r or not r[0]:
                continue
            (
                sku,
                name,
                unit_name,
                price,
                supplier_name,
                manufacturer_name,
                category_name,
                discount,
                stock,
                desc,
                image,
            ) = r
            unit, _ = Unit.objects.get_or_create(name=str(unit_name))
            supplier, _ = Supplier.objects.get_or_create(name=str(supplier_name))
            manufacturer, _ = Manufacturer.objects.get_or_create(
                name=str(manufacturer_name)
            )
            category, _ = Category.objects.get_or_create(name=str(category_name))

            Product.objects.update_or_create(
                sku=str(sku),
                defaults={
                    "name": str(name),
                    "unit": unit,
                    "price": Decimal(str(price)),
                    "supplier": supplier,
                    "manufacturer": manufacturer,
                    "category": category,
                    "discount": int(discount),
                    "stock": int(stock),
                    "description": str(desc) if desc else "",
                    "image": str(image) if image else "",
                },
            )

        # Pickup points
        points_path = data_dir / "Пункты выдачи_import.xlsx"
        rows = list(iter_rows(points_path))
        for r in rows:
            if r and r[0]:
                PickupPoint.objects.get_or_create(address=str(r[0]))

        # Build name -> user map (prefer clients)
        name_to_user = {}
        client_role = Role.objects.filter(name="Авторизированный клиент").first()
        for profile in Profile.objects.select_related("user", "role"):
            name = profile.full_name
            if name not in name_to_user:
                name_to_user[name] = profile.user
            if client_role and profile.role_id == client_role.id:
                name_to_user[name] = profile.user

        # Orders
        orders_path = data_dir / "Заказ_import.xlsx"
        rows = list(iter_rows(orders_path))
        for r in rows[1:]:
            if not r or not r[0]:
                continue
            (
                number,
                items_str,
                order_date,
                delivery_date,
                pickup_id,
                customer_name,
                code,
                status_name,
            ) = r[:8]
            status_name = (status_name or "").strip()
            status, _ = OrderStatus.objects.get_or_create(name=status_name or "Новый")
            customer = name_to_user.get(str(customer_name))
            if customer is None:
                username = f"client_{number}"
                customer = User.objects.create_user(
                    username=username,
                    password="change_me",
                    first_name=str(customer_name),
                )
                role, _ = Role.objects.get_or_create(name="Авторизированный клиент")
                Profile.objects.get_or_create(
                    user=customer,
                    defaults={"role": role, "full_name": str(customer_name)},
                )
                name_to_user[str(customer_name)] = customer

            order_obj, _ = Order.objects.update_or_create(
                number=int(number),
                defaults={
                    "order_date": excel_date(order_date),
                    "delivery_date": excel_date(delivery_date),
                    "pickup_point_id": int(pickup_id),
                    "customer": customer,
                    "code": str(code),
                    "status": status,
                },
            )

            if items_str:
                tokens = [t.strip() for t in str(items_str).split(",") if t.strip()]
                for i in range(0, len(tokens), 2):
                    sku = tokens[i]
                    qty = int(tokens[i + 1])
                    product = Product.objects.filter(sku=sku).first()
                    if product:
                        OrderItem.objects.update_or_create(
                            order=order_obj,
                            product=product,
                            defaults={"quantity": qty},
                        )
