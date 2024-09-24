from rest_framework import serializers


class RegisterLeadSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=50)
    phone = serializers.CharField(max_length=20)
    password = serializers.CharField(max_length=50)
    