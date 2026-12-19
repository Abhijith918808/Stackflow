from rest_framework.test import APITestCase

from accounts.models import Company, User

from .models import Product, StockLevel, StockMovement, Warehouse


def stock(product, warehouse):
    level = StockLevel.objects.filter(product=product, warehouse=warehouse).first()
    return level.quantity if level else 0


class MovementTests(APITestCase):
    def setUp(self):
        self.company = Company.objects.create(company_name="Company A")
        self.other = Company.objects.create(company_name="Company B")
        self.manager = User.objects.create_user(
            email="manager@a.test", password="Pass@12345",
            company=self.company, role=User.Role.MANAGER,
        )
        self.staff = User.objects.create_user(
            email="staff@a.test", password="Pass@12345",
            company=self.company, role=User.Role.STAFF,
        )
        self.product = Product.objects.create(
            company=self.company, sku="P-1", name="Widget",
            cost_price=5, selling_price=9,
        )
        self.main = Warehouse.objects.create(company=self.company, name="Main")
        self.kochi = Warehouse.objects.create(company=self.company, name="Kochi")
        self.other_product = Product.objects.create(
            company=self.other, sku="X-1", name="Other",
            cost_price=5, selling_price=9,
        )
        self.client.force_authenticate(self.manager)

    def move(self, kind, quantity, source=None, destination=None, product=None):
        data = {
            "product": (product or self.product).id,
            "movement_type": kind,
            "quantity": quantity,
        }
        if source:
            data["from_warehouse"] = source.id
        if destination:
            data["to_warehouse"] = destination.id
        return self.client.post("/api/v1/movements/", data, format="json")

    def buy(self, quantity):
        return self.move("PURCHASE_IN", quantity, destination=self.main)

    def test_purchase_adds_stock(self):
        self.assertEqual(self.buy(100).status_code, 201)
        self.assertEqual(stock(self.product, self.main), 100)

    def test_sale_removes_stock(self):
        self.buy(100)
        response = self.move("SALE_OUT", 30, source=self.main)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(stock(self.product, self.main), 70)

    def test_negative_stock_is_rejected(self):
        self.buy(10)
        response = self.move("SALE_OUT", 50, source=self.main)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(stock(self.product, self.main), 10)
        self.assertEqual(StockMovement.objects.count(), 1)

    def test_transfer_moves_stock(self):
        self.buy(100)
        response = self.move("TRANSFER", 40, source=self.main, destination=self.kochi)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(stock(self.product, self.main), 60)
        self.assertEqual(stock(self.product, self.kochi), 40)

    def test_failed_transfer_changes_nothing(self):
        self.buy(100)
        response = self.move("TRANSFER", 500, source=self.main, destination=self.kochi)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(stock(self.product, self.main), 100)
        self.assertEqual(stock(self.product, self.kochi), 0)
        self.assertEqual(StockMovement.objects.count(), 1)

    def test_staff_can_sell_but_not_transfer(self):
        self.buy(100)
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.move("SALE_OUT", 10, source=self.main).status_code, 201)
        response = self.move("TRANSFER", 10, source=self.main, destination=self.kochi)
        self.assertEqual(response.status_code, 403)

    def test_cannot_use_another_companys_product(self):
        response = self.move("PURCHASE_IN", 5, destination=self.main, product=self.other_product)
        self.assertEqual(response.status_code, 400)