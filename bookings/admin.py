from django.contrib import admin
from bookings.models import HotelDb, RoomDb, BookingDb

# Register your models here.
admin.site.register(HotelDb)
admin.site.register(RoomDb)
admin.site.register(BookingDb)