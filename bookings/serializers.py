from rest_framework import serializers
from django.contrib.auth.models import User
from bookings.models import HotelDb, RoomDb

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'password']

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("This email is already registered")
        return value
    
    def create(self, validated_data):
        return User.objects.create_user(**validated_data)

class HotelSerializer(serializers.ModelSerializer):
    class Meta:
        model = HotelDb
        fields = "__all__"
        read_only_fields = ['id', 'manager', 'created_at', 'updated_at']

class RoomSerializer(serializers.ModelSerializer):
    class Meta:
        model = RoomDb
        fields = "__all__"
        read_only_fields = ['id', 'hotel']

    def validate_room_number(self, value):
        hotel = self.context['hotel']
        rooms = RoomDb.objects.filter(hotel=hotel, room_number=value)
        if self.instance:                      # when editing a room, ignore itself
            rooms = rooms.exclude(pk=self.instance.pk)
        if rooms.exists():
            raise serializers.ValidationError("A room with this number already exists in this hotel")
        return value