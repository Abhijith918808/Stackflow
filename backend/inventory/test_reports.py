from rest_framework.test import APITestCase

from accounts.models import Company, User

from .models import Product, StockLevel, Warehouse


class ReportTests(APITestCase):
    def setUp(self):
        self.company = Company.objects.create(company_name="Company A")
        self.other = Company.objects.create(company_name="Company B")
        self.manager = User.objects.create_user(
            email="m@a.test", password="Pass@12345",
            company=self.company, role=User.Role.MANAGER,
        )
        self.staff = User.objects.create_user(
            email="s@a.test", password="Pass@12345",
            company=self.company, role=User.Role.STAFF,
        )
        warehouse = Warehouse.objects.create(company=self.company, name="Main")
        self.low = Product.objects.create(
            company=self.company, sku="LOW", name="Low item",
            cost_price=10, selling_price=15, reorder_level=20,
        )
        self.fine = Product.objects.create(
            company=self.company, sku="OK", name="Fine item",
            cost_price=10, selling_price=15, reorder_level=5,
        )
        StockLevel.objects.create(product=self.low, warehouse=warehouse, quantity=5)
        StockLevel.objects.create(product=self.fine, warehouse=warehouse, quantity=100)
        Product.objects.create(
            company=self.other, sku="B-1", name="Other",
            cost_price=1, selling_price=2, reorder_level=10,
        )

    def test_low_stock_lists_only_low_products_of_own_company(self):
        self.client.force_authenticate(self.manager)
        response = self.client.get("/api/v1/reports/low-stock/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([p["sku"] for p in response.data], ["LOW"])

    def test_valuation_total(self):
        self.client.force_authenticate(self.manager)
        response = self.client.get("/api/v1/reports/valuation/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total_value"], "1050.00")

    def test_staff_cannot_view_reports(self):
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.get("/api/v1/reports/low-stock/").status_code, 403)