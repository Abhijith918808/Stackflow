from rest_framework.routers import DefaultRouter
from django.urls import path
from .views import (
    ProductViewSet,
    StockLevelViewSet,
    StockMovementViewSet,
    WarehouseViewSet,LowStockView,ValuationView)

router = DefaultRouter()
router.register("products", ProductViewSet, basename="product")
router.register("warehouses", WarehouseViewSet, basename="warehouse")
router.register("movements", StockMovementViewSet, basename="movement")
router.register("stock-levels", StockLevelViewSet, basename="stock-level")

urlpatterns = [
    path("reports/low-stock/", LowStockView.as_view(), name="report-low-stock"),
    path("reports/valuation/", ValuationView.as_view(), name="report-valuation"),
] + router.urls