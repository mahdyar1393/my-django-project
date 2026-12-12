from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render

from .forms import MealForm, RegisterForm
from .models import Meal, Order


def index(request):
    today = date.today()
    meals = Meal.objects.filter(date__gte=today).order_by("date", "name")

    filter_by = request.GET.get("filter")
    if filter_by == "today":
        meals = meals.filter(date=today)
    elif filter_by == "tomorrow":
        meals = meals.filter(date=today + timedelta(days=1))
    elif filter_by == "week":
        end_of_week = today + timedelta(days=6)
        meals = meals.filter(date__range=[today, end_of_week])

    query = request.GET.get("q", "").strip()
    if query:
        meals = meals.filter(name__icontains=query)

    return render(request, "meals/index.html", {
        "meals": meals,
        "filter_by": filter_by,
        "query": query,
    })


def meal_detail(request, meal_id):
    meal = get_object_or_404(Meal, pk=meal_id)
    already_ordered = False
    past_date = meal.date < date.today()

    if request.user.is_authenticated:
        already_ordered = Order.objects.filter(
            user=request.user,
            meal__date=meal.date,
        ).exists()

    return render(request, "meals/detail.html", {
        "meal": meal,
        "already_ordered": already_ordered,
        "past_date": past_date,
    })


def register(request):
    if request.user.is_authenticated:
        return redirect("index")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Your account was created successfully.")
            return redirect("index")
        messages.error(request, "Please correct the errors below.")
    else:
        form = RegisterForm()

    return render(request, "meals/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("index")

    if request.method == "POST":
        username = request.POST.get("username", "")
        password = request.POST.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect("index")
        messages.error(request, "Invalid username or password.")

    return render(request, "meals/login.html")


def logout_view(request):
    logout(request)
    return redirect("index")


@login_required
def place_order(request, meal_id):
    if request.method != "POST":
        return redirect("meal_detail", meal_id=meal_id)

    meal = get_object_or_404(Meal, pk=meal_id)

    if meal.date < date.today():
        messages.error(request, "Invalid date. You cannot order a meal from a past date.")
        return redirect("meal_detail", meal_id=meal.id)

    if meal.quantity <= 0:
        messages.error(request, "This meal is sold out.")
        return redirect("meal_detail", meal_id=meal.id)

    already_ordered = Order.objects.filter(
        user=request.user,
        meal__date=meal.date,
    ).exists()
    if already_ordered:
        messages.error(request, "You already ordered food for this date.")
        return redirect("meal_detail", meal_id=meal.id)

    Order.objects.create(user=request.user, meal=meal, status=Order.PENDING)
    meal.quantity -= 1
    meal.save()
    messages.success(request, "Your order was placed successfully.")
    return redirect("my_orders")


@login_required
def my_orders(request):
    orders = Order.objects.filter(user=request.user).select_related("meal").order_by("-created_at")
    total = orders.aggregate(total=Sum("meal__price"))["total"] or 0

    return render(request, "meals/my_orders.html", {
        "orders": orders,
        "total": total,
    })


@login_required
def cancel_order(request, order_id):
    if request.method != "POST":
        return redirect("my_orders")

    order = get_object_or_404(Order, pk=order_id)

    if order.user != request.user:
        messages.error(request, "Unauthorized access. You cannot cancel this order.")
        return redirect("my_orders")

    if not order.can_cancel():
        messages.error(request, "This order can no longer be cancelled.")
        return redirect("my_orders")

    meal = order.meal
    meal.quantity += 1
    meal.save()
    order.delete()
    messages.success(request, "Your order was cancelled.")
    return redirect("my_orders")


@login_required
def create_meal(request):
    if request.method == "POST":
        form = MealForm(request.POST)
        if form.is_valid():
            meal = form.save(commit=False)
            meal.created_by = request.user
            meal.save()
            messages.success(request, "Meal created successfully.")
            return redirect("meal_detail", meal_id=meal.id)
        messages.error(request, "Please correct the errors below.")
    else:
        form = MealForm()

    return render(request, "meals/create_meal.html", {"form": form})


@login_required
def edit_meal(request, meal_id):
    meal = get_object_or_404(Meal, pk=meal_id)

    if meal.created_by != request.user:
        messages.error(request, "Unauthorized access. You can only edit meals you created.")
        return redirect("meal_detail", meal_id=meal.id)

    if request.method == "POST":
        form = MealForm(request.POST, instance=meal)
        if form.is_valid():
            form.save()
            messages.success(request, "Meal updated successfully.")
            return redirect("meal_detail", meal_id=meal.id)
        messages.error(request, "Please correct the errors below.")
    else:
        form = MealForm(instance=meal)

    return render(request, "meals/edit_meal.html", {"form": form, "meal": meal})


@login_required
def delete_meal(request, meal_id):
    meal = get_object_or_404(Meal, pk=meal_id)

    if meal.created_by != request.user:
        messages.error(request, "Unauthorized access. You can only delete meals you created.")
        return redirect("meal_detail", meal_id=meal.id)

    if request.method == "POST":
        meal.delete()
        messages.success(request, "Meal deleted successfully.")
        return redirect("index")

    return render(request, "meals/delete_meal.html", {"meal": meal})
