from rest_framework import viewsets
from accounts.permssions import IsCompanyMember, IsManagerOrReadOnly,IsAdminOrManager
from .models import Product, StockLevel, StockMovement, Warehouse
from rest_framework.exceptions import PermissionDenied
from accounts.models import User
from .serializers import (
    ProductSerializer,
    StockLevelSerializer,
    StockMovementSerializer,
    WarehouseSerializer,
)
from decimal import Decimal

from django.db.models import F, Sum
from django.db.models.functions import Coalesce
from rest_framework.response import Response
from rest_framework.views import APIView


class WarehouseViewSet(viewsets.ModelViewSet):
    serializer_class = WarehouseSerializer
    permission_classes = [IsCompanyMember, IsManagerOrReadOnly]

    def get_queryset(self):
        return Warehouse.objects.filter(company=self.request.user.company)

    def perform_create(self, serializer):
        serializer.save(company=self.request.user.company)


class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer
    permission_classes = [IsCompanyMember, IsManagerOrReadOnly]

    def get_queryset(self):
        return Product.objects.filter(company=self.request.user.company)

    def perform_create(self, serializer):
        serializer.save(company=self.request.user.company)

class StockMovementViewSet(viewsets.ModelViewSet):
    serializer_class = StockMovementSerializer
    permission_classes = [IsCompanyMember]
    http_method_names = ["get", "post", "head", "options"]  # ledger: no edit/delete

    def get_queryset(self):
        return StockMovement.objects.filter(company=self.request.user.company)

    def perform_create(self, serializer):
        kind = serializer.validated_data["movement_type"]
        if (
            self.request.user.role == User.Role.STAFF
            and kind == StockMovement.Type.TRANSFER
        ):
            raise PermissionDenied("Staff can only record stock in and out.")
        serializer.save()


class StockLevelViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = StockLevelSerializer
    permission_classes = [IsCompanyMember]

    def get_queryset(self):
        queryset = StockLevel.objects.filter(product__company=self.request.user.company)
        warehouse_id = self.request.query_params.get("warehouse")
        if warehouse_id and warehouse_id.isdigit():
            queryset = queryset.filter(warehouse_id=warehouse_id)
        return queryset

class LowStockView(APIView):
    permission_classes = [IsCompanyMember, IsAdminOrManager]

    def get(self, request):
        products = (
            Product.objects.filter(company=request.user.company, is_active=True)
            .annotate(total_stock=Coalesce(Sum("stock_levels__quantity"), 0))
            .filter(total_stock__lte=F("reorder_level"))
        )
        data = [
            {
                "id": p.id,
                "sku": p.sku,
                "name": p.name,
                "total_stock": p.total_stock,
                "reorder_level": p.reorder_level,
            }
            for p in products
        ]
        return Response(data)


class ValuationView(APIView):
    permission_classes = [IsCompanyMember, IsAdminOrManager]

    def get(self, request):
        products = Product.objects.filter(company=request.user.company).annotate(
            total_stock=Coalesce(Sum("stock_levels__quantity"), 0)
        )
        items = []
        total = Decimal("0")
        for p in products:
            value = p.total_stock * p.cost_price
            total += value
            items.append(
                {
                    "sku": p.sku,
                    "name": p.name,
                    "total_stock": p.total_stock,
                    "cost_price": str(p.cost_price),
                    "value": str(value),
                }
            )
        return Response({"items": items, "total_value": str(total)})