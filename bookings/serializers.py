from rest_framework import serializers
from django.contrib.auth.models import User
from bookings.models import HotelDb, RoomDb, BookingDb
from django.utils import timezone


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


class BookingSerializer(serializers.ModelSerializer):
    class Meta:
        model = BookingDb
        fields = "__all__"
        read_only_fields = ['id', 'guest', 'room', 'total_price', 'status', 'created_at', 'updated_at']

    def validate(self, data):
        room = self.context['room']
        old = self.instance                        # None when creating
        check_in = data.get('check_in', getattr(old, 'check_in', None))
        check_out = data.get('check_out', getattr(old, 'check_out', None))
        guests = data.get('guests_count', getattr(old, 'guests_count', None))

        if room.hotel.manager == self.context['request'].user:
            raise serializers.ValidationError({"guest": "Guest cannot be the same person as manager"})
        if 'check_in' in data and check_in < timezone.localdate():
            raise serializers.ValidationError({"check_in": "Check-in cannot be in the past"})
        if check_out <= check_in:
            raise serializers.ValidationError({"check_out": "Check-out must be after check-in"})
        if not room.is_active:
            raise serializers.ValidationError({"room": "This room is not available for booking"})
        if guests > room.capacity:
            raise serializers.ValidationError(
                {"guests_count": f"This room fits {room.capacity} guests at most"})

        clash = BookingDb.objects.filter(
            room=room, status='confirmed',
            check_in__lt=check_out, check_out__gt=check_in,
        )
        
        if self.instance:                       # we're editing, so ignore this booking itself
            clash = clash.exclude(pk=self.instance.pk)
        if clash.exists():  
            raise serializers.ValidationError({"room": "Room is already booked for these dates"})

        return data

    def create(self, validated_data):
        room = validated_data['room']               # passed in by save(room=room)
        nights = (validated_data['check_out'] - validated_data['check_in']).days
        validated_data['total_price'] = nights * room.price_per_night
        return super().create(validated_data)

    def update(self, instance, validated_data):
        check_in = validated_data.get('check_in', instance.check_in)
        check_out = validated_data.get('check_out', instance.check_out)
        validated_data['total_price'] = (check_out - check_in).days * instance.room.price_per_night
        return super().update(instance, validated_data)

class BookingDetailSerializer(serializers.ModelSerializer):
    room = RoomSerializer(read_only=True)
    hotel = HotelSerializer(source='room.hotel', read_only=True)

    class Meta:
        model = BookingDb
        fields = ['id', 'hotel', 'room', 'check_in', 'check_out', 'guests_count',
                  'total_price', 'status', 'created_at', 'updated_at']