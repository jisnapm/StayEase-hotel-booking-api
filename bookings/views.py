from django.shortcuts import render, get_object_or_404
from rest_framework.views import APIView
from rest_framework.response import Response
from django.contrib.auth.models import User
from bookings.models import HotelDb
from bookings.serializers import *
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.exceptions import PermissionDenied
from .permissions import IsManager, IsGuest
from django.db.models import ProtectedError
from django.utils import timezone

# Create your views here.


class RegistrationView(APIView):
    def post(self, request):
        form_data = request.data
        s_instance = UserSerializer(data=form_data)
        if s_instance.is_valid():
            s_instance.save()
            return Response(data={'message': 'registered successfully!'}, status=201)
        return Response(data=s_instance.errors, status=400)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        request.user.auth_token.delete()
        return Response(data={'message': 'logout successfull!'})


class ListHotelsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        hotels = HotelDb.objects.all()
        s_instance = HotelSerializer(hotels, many=True)
        return Response(data=s_instance.data)


class HotelRetrieveView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, h_id):
        hotel = get_object_or_404(HotelDb, id=h_id)
        s_instance = HotelSerializer(hotel)
        return Response(data=s_instance.data)


class ListRoomsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, h_id):
        hotel = get_object_or_404(HotelDb, id=h_id)
        rooms = RoomDb.objects.filter(hotel=hotel, is_active=True)
        serializer = RoomSerializer(rooms, many=True)
        return Response(data=serializer.data)


class HotelListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        hotels = HotelDb.objects.filter(manager=request.user)
        s_instance = HotelSerializer(hotels, many=True)
        return Response(data=s_instance.data)

    def post(self, request):
        s_instance = HotelSerializer(data=request.data)
        if s_instance.is_valid():
            s_instance.save(manager=request.user)
            return Response(data={'message': 'hotel created!'}, status=201)
        return Response(data=s_instance.errors, status=400)


class HotelRetreiveUpdateDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        hotel = get_object_or_404(HotelDb, id=pk)
        if hotel.manager != request.user:
            raise PermissionDenied(
                "You are not authorised to access this hotel")
        s_instance = HotelSerializer(hotel)
        return Response(data=s_instance.data)

    def put(self, request, pk):
        hotel = get_object_or_404(HotelDb, id=pk)
        if hotel.manager != request.user:
            raise PermissionDenied(
                "You are not authorised to access this hotel")
        s_instance = HotelSerializer(data=request.data, instance=hotel)
        if s_instance.is_valid():
            s_instance.save()
            return Response(data={"message": "hotel details updated!"}, status=200)
        return Response(data=s_instance.errors, status=400)

    def patch(self, request, pk):
        hotel = get_object_or_404(HotelDb, id=pk)
        if hotel.manager != request.user:
            raise PermissionDenied(
                "You are not authorised to access this hotel")
        s_instance = HotelSerializer(
            data=request.data, instance=hotel, partial=True)
        if s_instance.is_valid():
            s_instance.save()
            return Response(data={"message": "hotel details updated!"}, status=200)
        return Response(data=s_instance.errors, status=400)

    def delete(self, request, pk):
        hotel = get_object_or_404(HotelDb, id=pk)
        if hotel.manager != request.user:
            raise PermissionDenied(
                "You are not authorised to access this hotel")
        try:
            hotel.delete()
        except ProtectedError:
            return Response(data={"message": "This hotel has bookings and can't be deleted."}, status=409)
        return Response(data={"message": "hotel deleted!"})


class RoomListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsManager]

    def get_hotel(self, request, h_id):
        hotel = get_object_or_404(HotelDb, id=h_id)
        self.check_object_permissions(request, hotel)
        return hotel

    def get(self, request, h_id):
        hotel = self.get_hotel(request, h_id)
        rooms = RoomDb.objects.filter(hotel=hotel)
        return Response(data=RoomSerializer(rooms, many=True).data)

    def post(self, request, h_id):
        hotel = self.get_hotel(request, h_id)
        serializer = RoomSerializer(
            data=request.data, context={'hotel': hotel})
        if serializer.is_valid():
            serializer.save(hotel=hotel)
            return Response(data=serializer.data, status=201)
        return Response(data=serializer.errors, status=400)


class RoomRetrieveUpdateDeleteView(APIView):
    permission_classes = [IsAuthenticated, IsManager]

    def get_room(self, request, h_id, r_no):
        hotel = get_object_or_404(HotelDb, id=h_id)
        self.check_object_permissions(request, hotel)
        room = get_object_or_404(RoomDb, hotel=hotel, room_number=r_no)
        return hotel, room

    def get(self, request, h_id, r_no):
        hotel, room = self.get_room(request, h_id, r_no)
        return Response(data=RoomSerializer(room).data)

    def put(self, request, h_id, r_no):
        return self._update(request, h_id, r_no, partial=False)

    def patch(self, request, h_id, r_no):
        return self._update(request, h_id, r_no, partial=True)

    def _update(self, request, h_id, r_no, partial):
        hotel, room = self.get_room(request, h_id, r_no)
        s = RoomSerializer(room, data=request.data, partial=partial,
                           context={'hotel': hotel})
        if s.is_valid():
            s.save()
            return Response(data={"updated": s.data}, status=200)
        return Response(data=s.errors, status=400)

    def delete(self, request, h_id, r_no):
        hotel, room = self.get_room(request, h_id, r_no)
        try:
            room.delete()
        except ProtectedError:
            return Response(
                data={"message": "This room has bookings and can't be deleted. "
                                 "Set is_active to false instead."},
                status=409)
        return Response(data={"message": "room deleted!"})


class BookingListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get_room(self, h_id, r_no):
        return get_object_or_404(RoomDb, hotel_id=h_id, room_number=r_no)

    def get(self, request, h_id, r_no):
        room = self.get_room(h_id, r_no)
        bookings = BookingDb.objects.filter(room=room, guest=request.user)
        return Response(data=BookingSerializer(bookings, many=True).data)

    def post(self, request, h_id, r_no):
        room = self.get_room(h_id, r_no)
        serializer = BookingSerializer(data=request.data, context={
                                       'room': room, 'request': request})
        if serializer.is_valid():
            serializer.save(guest=request.user, room=room)
            return Response(data=serializer.data, status=201)
        return Response(data=serializer.errors, status=400)


class MyBookingsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        bookings = BookingDb.objects.filter(guest=request.user).select_related('room__hotel')
        return Response(data=BookingDetailSerializer(bookings, many=True).data)
    

class MyBookingsRetrieveUpdateDeleteView(APIView):
    permission_classes = [IsAuthenticated, IsGuest]

    def get_booking(self, request, b_id):
        booking = get_object_or_404(BookingDb, id=b_id, guest=request.user)
        self.check_object_permissions(request, booking)     # makes IsGuest run
        return booking

    def get(self, request, b_id):
        booking = self.get_booking(request, b_id)
        s_instance = BookingDetailSerializer(booking)
        return Response(data=s_instance.data)

    def put(self, request, b_id):
        form_data = request.data
        booking = self.get_booking(request, b_id)
        if booking.status != 'confirmed':
            return Response(data={"message": "Only confirmed bookings can be edited"}, status=400)
        s_instance = BookingSerializer(data=form_data, instance=booking, context={
                                       'room': booking.room, 'request': request})
        s_instance.is_valid(raise_exception=True)
        s_instance.save()
        return Response(data={"updated": s_instance.data})

    def patch(self, request, b_id):
        booking = self.get_booking(request, b_id)

        if booking.status != 'confirmed':
            return Response(
                {"message": "Only confirmed bookings can be edited"},
                status=400
            )

        serializer = BookingSerializer(
            booking,
            data=request.data,
            partial=True,
            context={'room': booking.room, 'request': request}
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response({"updated": serializer.data})

    def delete(self, request, b_id):
        booking = self.get_booking(request, b_id)
        if booking.status != 'confirmed':
            return Response(data={"message": f"A {booking.status} booking can't be cancelled"}, status=400)
        if booking.check_in <= timezone.localdate():
            return Response(data={"message": "You can only cancel before the check-in date"}, status=400)
        booking.status = 'cancelled'
        booking.save()
        return Response(data={"message": "booking cancelled!"})
