from django.contrib import admin

from .models import IssueReport, Order, OrderItem, OrderStatusEvent, Payment


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    can_delete = False
    readonly_fields = ["menu_item", "kind", "name", "unit_price", "quantity", "line_total", "options", "components"]


class PaymentInline(admin.StackedInline):
    model = Payment
    extra = 0
    can_delete = False
    readonly_fields = ["method", "amount", "provider_reference"]


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("reference", "restaurant_name", "user", "status", "total", "created_at")
    list_filter = ("status", "restaurant")
    search_fields = ("reference", "contact_email")
    readonly_fields = ["reference", "subtotal", "delivery_fee", "total", "created_at"]
    inlines = [OrderItemInline, PaymentInline]


admin.site.register(OrderStatusEvent)
admin.site.register(IssueReport)
