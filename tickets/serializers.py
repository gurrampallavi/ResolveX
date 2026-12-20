from rest_framework import serializers
from .models import Complaint


class ComplaintSerializer(serializers.ModelSerializer):
    class Meta:
        model = Complaint
        fields = [
            'id',
            'subject',
            'description',
            'category',
            'priority',
            'status',
        ]
        read_only_fields = ['id', 'status']