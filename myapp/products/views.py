import os

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Product
from .serializers import ProductSerializer

SERVER_ID = os.getenv("APP_NAME", "unknown")


class ProductListCreateView(APIView):
    """
    POST /products 
    """
    def post(self, request):
        serializer = ProductSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                {
                    "success": False,
                    "error": serializer.errors,
                    "processed_by": SERVER_ID,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        
        product = serializer.save()

        return Response(
            {
                "success": True,
                "data": ProductSerializer(product).data,
                "processed_by": SERVER_ID,
            },
            status=status.HTTP_201_CREATED,
        )
    
    """
    GET  /products
    """
    def get(self, request):
        products = Product.objects.all().order_by("-created_at")
        serializer = ProductSerializer(products, many=True)

        return Response(
            {
                "success": True,
                "data": serializer.data,
                "processed_by": SERVER_ID,
            }
        )


class ProductDetailView(APIView):
    def get(self, request, product_id):
        try:
            product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "error": "Product not found",
                    "processed_by": SERVER_ID,
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = ProductSerializer(product)
        return Response(
            {
                "success": True,
                "data": serializer.data,
                "processed_by": SERVER_ID,
            }
        )

    def patch(self, request, product_id):
        return self._update(request, product_id, partial=True)

    def _update(self, request, product_id, partial):
        try:
            product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "error": "Product not found",
                    "processed_by": SERVER_ID,
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = ProductSerializer(product, data=request.data, partial=partial)

        if not serializer.is_valid():
            return Response(
                {
                    "success": False,
                    "error": serializer.errors,
                    "processed_by": SERVER_ID,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        product = serializer.save()

        return Response(
            {
                "success": True,
                "data": ProductSerializer(product).data,
                "processed_by": SERVER_ID,
            }
        )

    def delete(self, request, product_id):
        try:
            product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "error": "Product not found",
                    "processed_by": SERVER_ID,
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        product.delete()

        return Response(
            {
                "success": True,
                "message": "Product deleted successfully",
                "processed_by": SERVER_ID,
            }
        )

