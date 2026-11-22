"""Simulierter Zahlungsanbieter.

Es werden keine echten Zahlungen abgewickelt und keine Zahlungsdaten erfasst. Die Schnittstelle
(`charge`) ist so geschnitten, dass sich später ein echter Anbieter einsetzen lässt.
"""

import secrets
from dataclasses import dataclass
from decimal import Decimal

from orders.models import PaymentMethod, PaymentStatus


class PaymentFailed(Exception):
    """Der Anbieter hat die Zahlung abgelehnt; die Bestellung wird dann nicht angelegt."""


@dataclass(frozen=True)
class PaymentResult:
    """Ergebnis einer Abbuchung: sofort bezahlt (Karte, PayPal) oder offen (Barzahlung)."""

    status: str  # PaymentStatus.PAID | PaymentStatus.PENDING
    provider_reference: str = ""


class SimulatedGateway:
    """Bucht nichts ab: Karte und PayPal gelten sofort als bezahlt, Barzahlung bleibt offen."""

    def charge(self, *, method: str, amount: Decimal, order_reference: str) -> PaymentResult:
        if method == PaymentMethod.CASH:
            # Barzahlung: Bezahlt wird erst bei der Zustellung.
            return PaymentResult(PaymentStatus.PENDING)
        return PaymentResult(PaymentStatus.PAID, f"SIM-{secrets.token_hex(6).upper()}")


def get_gateway() -> SimulatedGateway:
    """Einzige Stelle, an der sich der Zahlungsanbieter austauschen lässt."""
    return SimulatedGateway()
