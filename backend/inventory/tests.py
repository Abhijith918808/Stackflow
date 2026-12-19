from rest_framework.test import APITestCase

from accounts.models import Company, User

from .models import Product, Warehouse


def product_data(sku="NEW-1"):
    return {
        "sku": sku,
        "name": "Test product",
        "cost_price": "10.00",
        "selling_price": "20.00",
    }


class TenantAndRoleTests(APITestCase):
    def setUp(self):
        self.company_a = Company.objects.create(company_name="Company A")
        self.company_b = Company.objects.create(company_name="Company B")
        self.admin_a = User.objects.create_user(
            email="admin@a.test",
            password="Pass@12345",
            company=self.company_a,
            role=User.Role.ADMIN,
        )
        self.manager_a = User.objects.create_user(
            email="manager@a.test",
            password="Pass@12345",
            company=self.company_a,
            role=User.Role.MANAGER,
        )
        self.staff_a = User.objects.create_user(
            email="staff@a.test",
            password="Pass@12345",
            company=self.company_a,
            role=User.Role.STAFF,
        )
        self.product_a = Product.objects.create(
            company=self.company_a,
            sku="A-1",
            name="A product",
            cost_price=5,
            selling_price=9,
        )
        self.product_b = Product.objects.create(
            company=self.company_b,
            sku="B-1",
            name="B product",
            cost_price=5,
            selling_price=9,
        )
        self.warehouse_a = Warehouse.objects.create(
            company=self.company_a, name="A warehouse"
        )
        self.warehouse_b = Warehouse.objects.create(
            company=self.company_b, name="B warehouse"
        )

    # ---------- Lock 1: authentication ----------

    def test_unauthenticated_gets_401(self):
        response = self.client.get("/api/v1/products/")
        self.assertEqual(response.status_code, 401)

    # ---------- Lock 3: tenant isolation ----------

    def test_product_list_shows_only_own_company(self):
        self.client.force_authenticate(self.admin_a)
        response = self.client.get("/api/v1/products/")
        self.assertEqual([p["sku"] for p in response.data], ["A-1"])

    def test_other_company_product_is_404(self):
        self.client.force_authenticate(self.admin_a)
        url = f"/api/v1/products/{self.product_b.id}/"
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.patch(url, {"name": "Hacked"}).status_code, 404)
        self.assertEqual(self.client.delete(url).status_code, 404)
        self.product_b.refresh_from_db()
        self.assertEqual(self.product_b.name, "B product")

    def test_other_company_warehouse_is_404(self):
        self.client.force_authenticate(self.admin_a)
        url = f"/api/v1/warehouses/{self.warehouse_b.id}/"
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.delete(url).status_code, 404)
        self.assertTrue(Warehouse.objects.filter(id=self.warehouse_b.id).exists())

    def test_company_is_forced_from_logged_in_user(self):
        self.client.force_authenticate(self.manager_a)
        data = product_data()
        data["company"] = self.company_b.id  # a sneaky attempt
        response = self.client.post("/api/v1/products/", data)
        self.assertEqual(response.status_code, 201)
        created = Product.objects.get(sku="NEW-1")
        self.assertEqual(created.company, self.company_a)

    # ---------- Lock 2: roles ----------

    def test_staff_can_read_but_not_create_product(self):
        self.client.force_authenticate(self.staff_a)
        self.assertEqual(self.client.get("/api/v1/products/").status_code, 200)
        response = self.client.post("/api/v1/products/", product_data())
        self.assertEqual(response.status_code, 403)

    def test_staff_cannot_create_warehouse(self):
        self.client.force_authenticate(self.staff_a)
        response = self.client.post("/api/v1/warehouses/", {"name": "New one"})
        self.assertEqual(response.status_code, 403)

    def test_manager_can_create_product(self):
        self.client.force_authenticate(self.manager_a)
        response = self.client.post("/api/v1/products/", product_data())
        self.assertEqual(response.status_code, 201)

    # ---------- SKU rules per tenant ----------

    def test_duplicate_sku_in_same_company_is_400(self):
        self.client.force_authenticate(self.manager_a)
        response = self.client.post("/api/v1/products/", product_data("A-1"))
        self.assertEqual(response.status_code, 400)

    def test_same_sku_in_other_company_is_allowed(self):
        self.client.force_authenticate(self.manager_a)
        response = self.client.post("/api/v1/products/", product_data("B-1"))
        self.assertEqual(response.status_code, 201)