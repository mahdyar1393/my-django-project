from django.contrib import admin

from .models import Meal, Order


@admin.register(Meal)
class MealAdmin(admin.ModelAdmin):
    list_display = ("name", "date", "price", "quantity", "created_by")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("user", "meal", "status", "created_at")
    list_filter = ("status",)
