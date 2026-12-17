from datetime import date
from decimal import Decimal
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import ExchangeRate

SUPPORTED_CURRENCIES = {"INR", "USD", "EUR", "GBP"}
DEFAULT_RATES = {"INR": Decimal("1"), "USD": Decimal("83.00"), "EUR": Decimal("90.00"), "GBP": Decimal("105.00")}

def convert_to_inr(db: Session, company_id: int, amount, currency: str, on_date: date | None = None):
    if currency not in SUPPORTED_CURRENCIES: raise ValueError(f"Unsupported currency: {currency}")
    if currency == "INR": return Decimal(str(amount)), Decimal("1")
    q = select(ExchangeRate).where(ExchangeRate.company_id == company_id, ExchangeRate.currency == currency)
    if on_date: q = q.where(ExchangeRate.effective_date <= on_date)
    rate = db.scalars(q.order_by(ExchangeRate.effective_date.desc())).first()
    value = rate.rate_to_inr if rate else DEFAULT_RATES[currency]
    return (Decimal(str(amount)) * value).quantize(Decimal("0.01")), value

