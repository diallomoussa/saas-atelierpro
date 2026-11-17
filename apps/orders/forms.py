"""Formulaires de l'app orders."""

from __future__ import annotations

from django import forms
from django.forms import inlineformset_factory

from apps.clients.models import Client
from apps.core.forms import BootstrapFormMixin
from apps.measurements.models import Measurement
from apps.orders.models import Order, OrderItem


class OrderForm(BootstrapFormMixin, forms.ModelForm):
    """Création/édition d'une commande (en-tête)."""

    class Meta:
        model = Order
        fields = (
            "client",
            "status",
            "priority",
            "order_date",
            "delivery_date",
            "notes",
        )
        widgets = {
            "order_date": forms.DateInput(attrs={"type": "date"}),
            "delivery_date": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["client"].queryset = Client.objects.all()


class OrderItemForm(BootstrapFormMixin, forms.ModelForm):
    """Ligne de commande."""

    class Meta:
        model = OrderItem
        fields = ("description", "quantity", "unit_price", "measurement")
        widgets = {
            "description": forms.TextInput(attrs={"placeholder": "Ex. Chemise brodée"}),
            "quantity": forms.NumberInput(attrs={"min": 1}),
            "unit_price": forms.NumberInput(attrs={"min": 0, "step": "0.01"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["measurement"].required = False
        self.fields["measurement"].queryset = Measurement.objects.select_related("garment_type")
        # Vide par défaut : le JS peuple dynamiquement selon le client sélectionné.
        self.fields["measurement"].choices = [("", "— Aucune —")]


OrderItemFormSet = inlineformset_factory(
    Order,
    OrderItem,
    form=OrderItemForm,
    extra=1,
    can_delete=True,
    min_num=1,
    validate_min=True,
)