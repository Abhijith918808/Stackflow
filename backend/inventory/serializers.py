from rest_framework import serializers

from .models import Product, StockLevel, StockMovement, Warehouse
from django.db import transaction




class WarehouseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Warehouse
        fields = ["id", "name"]
        read_only_fields = ["id"]

    def validate_name(self, value):
        company = self.context["request"].user.company
        existing = Warehouse.objects.filter(company=company, name__iexact=value)
        if self.instance:
            existing = existing.exclude(pk=self.instance.pk)
        if existing.exists():
            raise serializers.ValidationError(
                "A warehouse with this name already exists."
            )
        return value


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = [
            "id",
            "sku",
            "name",
            "category",
            "unit_of_measure",
            "cost_price",
            "selling_price",
            "reorder_level",
            "is_active",
        ]
        read_only_fields = ["id"]

    def validate_sku(self, value):
        company = self.context["request"].user.company
        existing = Product.objects.filter(company=company, sku__iexact=value)
        if self.instance:
            existing = existing.exclude(pk=self.instance.pk)
        if existing.exists():
            raise serializers.ValidationError("This SKU already exists in your company.")
        return value

class StockMovementSerializer(serializers.ModelSerializer):
    class Meta:
        model = StockMovement
        fields = [
            "id",
            "product",
            "movement_type",
            "from_warehouse",
            "to_warehouse",
            "quantity",
            "unit_cost",
            "reference_number",
            "note",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def validate(self, attrs):
        user = self.context["request"].user
        kind = attrs["movement_type"]
        source = attrs.get("from_warehouse")
        destination = attrs.get("to_warehouse")
        Type = StockMovement.Type

        # everything must belong to the caller's company
        for item in (attrs["product"], source, destination):
            if item is not None and item.company_id != user.company_id:
                raise serializers.ValidationError(
                    "Product or warehouse not found in your company."
                )

        # each type needs the right warehouses
        if kind == Type.PURCHASE_IN and (destination is None or source is not None):
            raise serializers.ValidationError(
                "PURCHASE_IN needs only a to_warehouse."
            )
        if kind == Type.SALE_OUT and (source is None or destination is not None):
            raise serializers.ValidationError("SALE_OUT needs only a from_warehouse.")
        if kind == Type.TRANSFER:
            if source is None or destination is None:
                raise serializers.ValidationError(
                    "TRANSFER needs from_warehouse and to_warehouse."
                )
            if source == destination:
                raise serializers.ValidationError(
                    "Source and destination must be different."
                )
        return attrs

    def create(self, validated_data):
        user = self.context["request"].user
        product = validated_data["product"]
        source = validated_data.get("from_warehouse")
        destination = validated_data.get("to_warehouse")
        quantity = validated_data["quantity"]

        with transaction.atomic():
            if source:
                level, _ = StockLevel.objects.select_for_update().get_or_create(
                    product=product, warehouse=source
                )
                if level.quantity < quantity and not user.company.allow_negative_stock:
                    raise serializers.ValidationError(
                        {
                            "quantity": f"Not enough stock in {source.name}: "
                            f"have {level.quantity}, need {quantity}."
                        }
                    )
                level.quantity -= quantity
                level.save()

            if destination:
                level, _ = StockLevel.objects.get_or_create(
                    product=product, warehouse=destination
                )
                level.quantity += quantity
                level.save()

            return StockMovement.objects.create(
                company=user.company, created_by=user, **validated_data
            )


class StockLevelSerializer(serializers.ModelSerializer):
    product_sku = serializers.CharField(source="product.sku", read_only=True)
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)

    class Meta:
        model = StockLevel
        fields = ["id", "product", "product_sku", "warehouse", "warehouse_name", "quantity"]