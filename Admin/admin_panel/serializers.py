from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Doctor, Appointment, DoctorAvailability

class RegisterSerializer(serializers.ModelSerializer):
    """
    Serializer to validate and create a new user.
    """
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ('username', 'email', 'password')
        extra_kwargs = {'password': {'write_only': True}}

    def create(self, validated_data):
        """
        Overrides the create method to hash the password correctly.
        """
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password']
        )
        return user

class DoctorAvailabilitySerializer(serializers.ModelSerializer):
    doctor_name = serializers.CharField(source='doctor.user.username', read_only=True)
    
    class Meta:
        model = DoctorAvailability
        fields = ('id', 'doctor', 'doctor_name', 'date', 'time_slots')
        read_only_fields = ('doctor',)
