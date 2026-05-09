# serializers.py

from rest_framework import serializers
from marketing.models import Lead, LeadPoints, BusinessPointGifts

class LeadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lead
        fields = ['id', 'name', 'phone_number']

class LeadPointsSerializer(serializers.ModelSerializer):
    lead = LeadSerializer()

    class Meta:
        model = LeadPoints
        fields = ['lead', 'points']

class BusinessPointGiftsSerializer(serializers.ModelSerializer):
    class Meta:
        model = BusinessPointGifts
        fields = ['uuid', 'title', 'description', 'points_count']
        ref_name = "PosBusinessPointGifts"


class PosEmptySerializer(serializers.Serializer):
    class Meta:
        ref_name = "PosEmpty"
