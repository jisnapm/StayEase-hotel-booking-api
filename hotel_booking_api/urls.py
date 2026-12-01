"""
URL configuration for hotel_booking_api project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from rest_framework.authtoken.views import obtain_auth_token
from bookings import views as v

urlpatterns = [
    path('admin/', admin.site.urls),
    path('register/', v.RegistrationView.as_view()),
    path('login/', obtain_auth_token),
    path('logout/', v.LogoutView.as_view()),
    # for anyone
    path('hotels/', v.ListHotelsView.as_view()),
    path('hotels/<int:h_id>/', v.HotelRetrieveView.as_view()),
    path('hotels/<int:h_id>/rooms/', v.ListRoomsView.as_view()),

    # for managers
    path('hotels/mine/', v.HotelListCreateView.as_view()),
    path('hotels/mine/<int:pk>/', v.HotelRetreiveUpdateDeleteView.as_view()),
    path('hotels/mine/<int:h_id>/rooms/', v.RoomListCreateView.as_view()),
    path('hotels/mine/<int:h_id>/rooms/<str:r_no>/', v.RoomRetrieveUpdateDeleteView.as_view()),

    # for bookings
    path('hotels/<int:h_id>/rooms/<str:r_no>/bookings/', v.BookingListCreateView.as_view()),
    # path('hotels/<int:h_id>/rooms/<str:r_no>/bookings/<int:b_id>/', v.BookingRetrieveUpdateDeleteView.as_view()),

    path('bookings/', v.MyBookingsView.as_view()),
    path('bookings/<int:b_id>/', v.MyBookingsRetrieveUpdateDeleteView.as_view()),

]
