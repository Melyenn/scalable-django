from rest_framework import serializers

from .models import Product
from .services import generate_pdf_summary


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ["id", "name", "price", "description", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]
    
    def validate(self, attrs):
        if attrs.get("price", 0) < 0:
            raise serializers.ValidationError({"price": "Price must be positive"})
        return attrs
    
    def validate_name(self, value):
        if len(value) < 2:
            raise serializers.ValidationError("Name must be at least 2 characters")
        return value
   
    def _process_pdf_and_summarize(self, validated_data):
        pdf_path = validated_data.get("description")
        if pdf_path:
            try:
                summary = generate_pdf_summary(pdf_path)
                validated_data["description"] = summary
            except Exception as e:
                raise serializers.ValidationError({"description": f"Failed to process PDF: {str(e)}"})

    def create(self, validated_data):
        self._process_pdf_and_summarize(validated_data)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        self._process_pdf_and_summarize(validated_data)
        return super().update(instance, validated_data)


