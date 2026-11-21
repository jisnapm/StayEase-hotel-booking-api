from rest_framework.permissions import BasePermission

class IsManager(BasePermission):
    def has_object_permission(self, request, view, obj):
        return request.user == obj.manager

class IsGuest(BasePermission):
    def has_object_permission(self, request, view, obj):
        return request.user == obj.guest