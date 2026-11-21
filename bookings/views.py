from django.shortcuts import render, get_object_or_404
from rest_framework.views import APIView
from rest_framework.response import Response
from django.contrib.auth.models import User
from bookings.models import HotelDb
from bookings.serializers import *
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.exceptions import PermissionDenied
from .permissions import IsManager


# Create your views here.
class RegistrationView(APIView):
    def post(self, request):
        form_data = request.data
        s_instance = UserSerializer(data= form_data)
        if s_instance.is_valid():
            s_instance.save()
            return Response(data= {'message':'registered successfully!'}, status=201)
        return Response(data= s_instance.errors, status=400)

class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        request.user.auth_token.delete()
        return Response(data={'message':'logout successfull!'})

class ListHotelsView(APIView):
    permission_classes = [AllowAny]
    def get(self, request):
        hotels = HotelDb.objects.all()
        s_instance = HotelSerializer(hotels, many= True)
        return Response(data= s_instance.data)
    
class HotelRetrieveView(APIView):
    permission_classes = [AllowAny]
    def get(self, request, h_id):
        hotel = get_object_or_404(HotelDb, id= h_id)
        s_instance = HotelSerializer(hotel)
        return Response(data= s_instance.data)

class ListRoomsView(APIView):
    permission_classes = [AllowAny]
    def get(self, request, h_id):
        hotel = get_object_or_404(HotelDb, id=h_id)
        rooms = RoomDb.objects.filter(hotel=hotel,is_active=True)
        serializer = RoomSerializer(rooms, many=True)
        return Response(data= serializer.data)
    
class HotelListCreateView(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        hotels = HotelDb.objects.filter(manager= request.user)
        s_instance =HotelSerializer(hotels, many= True)
        return Response(data= s_instance.data)

    def post(self, request):
        s_instance = HotelSerializer(data= request.data)
        if s_instance.is_valid():
            s_instance.save(manager= request.user)
            return Response(data= {'message':'hotel created!'}, status=201)
        return Response(data= s_instance.errors, status=400)

class HotelRetreiveUpdateDeleteView(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request, pk):
        hotel = get_object_or_404(HotelDb, id= pk)
        if hotel.manager != request.user:
            raise PermissionDenied("You are not authorised to access this hotel")
        s_instance = HotelSerializer(hotel)
        return Response(data= s_instance.data)

    def put(self, request, pk):
        hotel = get_object_or_404(HotelDb, id= pk)
        if hotel.manager != request.user:
            raise PermissionDenied("You are not authorised to access this hotel")
        s_instance = HotelSerializer(data= request.data, instance= hotel)
        if s_instance.is_valid():
            s_instance.save()
            return Response(data= {"message":"hotel details updated!"}, status=200)
        return Response(data= s_instance.errors, status=400)

    def patch(self, request, pk):
        hotel = get_object_or_404(HotelDb, id= pk)
        if hotel.manager != request.user:
            raise PermissionDenied("You are not authorised to access this hotel")
        s_instance = HotelSerializer(data= request.data, instance= hotel, partial= True)
        if s_instance.is_valid():
            s_instance.save()
            return Response(data= {"message":"hotel details updated!"}, status=200)
        return Response(data= s_instance.errors, status=400)
    
    def delete(self, request, pk):
        hotel = get_object_or_404(HotelDb, id= pk)
        if hotel.manager != request.user:
            raise PermissionDenied("You are not authorised to access this hotel")
        hotel.delete()
        return Response(data= {"message":"hotel deleted!"})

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
        serializer = RoomSerializer(data=request.data, context={'hotel': hotel})
        if serializer.is_valid():
            serializer.save(hotel=hotel)
            return Response(data=serializer.data, status=201)
        return Response(data=serializer.errors, status=400)

class RoomRetrievUpdateDeleteView(APIView):
    permission_classes = [IsAuthenticated, IsManager]

    def get_hotel(self, request, h_id):
        hotel = get_object_or_404(HotelDb, id=h_id)
        self.check_object_permissions(request, hotel)
        return hotel
    
    def get_room(self, request, h_id, r_no):
        hotel = self.get_hotel(request, h_id)
        room = get_object_or_404(RoomDb, room_number=r_no, hotel=hotel)
        return room

    def get(self, request, h_id, r_no):
        room = self.get_room(request, h_id, r_no)
        s = RoomSerializer(room)
        return Response(data=s.data)

    def put(self, request, h_id, r_no):
        hotel = self.get_hotel(request, h_id)
        room = self.get_room(request, h_id, r_no)
        form_data = request.data
        s = RoomSerializer(data=form_data, instance=room, context={'hotel':hotel})
        if s.is_valid():
            s.save()
            return Response(data= {"updated": s.data})
        return Response(data= s.errors)

    def patch(self, request, h_id, r_no):
        hotel = self.get_hotel(request, h_id)
        room = self.get_room(request, h_id, r_no)
        s = RoomSerializer(data=request.data, instance=room, context={'hotel':hotel}, partial=True)
        if s.is_valid():
            s.save()
            return Response(data= {"updated":s.data}, status=200)
        return Response(data= s.errors, status=400)
                
    def delete(self, request, h_id, r_no):
        room = self.get_room(request, h_id, r_no)
        room.delete()
        return Response(data={"message":"room deleted!"})

