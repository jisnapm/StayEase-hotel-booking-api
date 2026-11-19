from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from django.contrib.auth.models import User
from bookings.serializers import UserSerializer
from rest_framework.permissions import IsAuthenticated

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