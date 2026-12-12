from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("register/", views.register, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("meals/create/", views.create_meal, name="create_meal"),
    path("meals/<int:meal_id>/", views.meal_detail, name="meal_detail"),
    path("meals/<int:meal_id>/order/", views.place_order, name="place_order"),
    path("meals/<int:meal_id>/edit/", views.edit_meal, name="edit_meal"),
    path("meals/<int:meal_id>/delete/", views.delete_meal, name="delete_meal"),
    path("orders/", views.my_orders, name="my_orders"),
    path("orders/<int:order_id>/cancel/", views.cancel_order, name="cancel_order"),
]
