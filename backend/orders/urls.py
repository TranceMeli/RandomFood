from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import OrderViewSet, QuoteView

router = DefaultRouter()
router.register("orders", OrderViewSet, basename="order")

urlpatterns = [
    path("cart/quote/", QuoteView.as_view(), name="cart-quote"),
    *router.urls,
]
