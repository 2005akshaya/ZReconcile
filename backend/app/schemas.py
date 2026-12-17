from datetime import date
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, Field, model_validator, ConfigDict
from math import isfinite

class Input(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

class Patch(Input):
    @model_validator(mode="after")
    def nonempty(self):
        if not self.model_fields_set or any(getattr(self, k) is None for k in self.model_fields_set):
            raise ValueError("Supply at least one change and omit null fields")
        return self

class RuleIn(Input):
    name: str = Field(min_length=1, max_length=200)
    rule_type: str
    config: dict
    priority: int = Field(default=100, ge=0, le=2147483647)
    enabled: bool = True

    @model_validator(mode="after")
    def tolerance(self):
        if self.rule_type == "amount_tolerance":
            amount = self.config.get("amount")
            if type(amount) not in (int, float) or not 0 < amount < 10**16 or not isfinite(amount):
                raise ValueError("Enter a positive amount tolerance")
        elif self.rule_type in ("date_tolerance", "aged_transaction", "transaction_age"):
            days = self.config.get("days")
            if type(days) is not int or not 1 <= days <= 365000:
                raise ValueError("Enter whole days between 1 and 365000")
        else:
            raise ValueError("Unsupported rule type")
        return self

class ApprovalIn(Input):
    action: Literal['approve', 'reject', 'review']
    comment: str | None = None

class CopilotIn(Input):
    question: str = Field(min_length=1, max_length=1000)

class ScheduleIn(Input):
    name: str = Field(min_length=1, max_length=200)
    frequency: str
    enabled: bool = True

class ScheduleUpdate(Patch):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    frequency: Literal["daily", "weekly", "monthly"] | None = None
    enabled: bool | None = None

class RuleUpdate(Patch):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    rule_type: str | None = None
    config: dict | None = None
    priority: int | None = None
    enabled: bool | None = None

class ExtractedDocumentUpdate(BaseModel):
    fields: dict | None = None
    verified: bool = True

class ExchangeRateIn(BaseModel):
    currency: Literal["USD", "EUR", "GBP"]
    effective_date: date
    rate_to_inr: Decimal = Field(gt=0, max_digits=18, decimal_places=8)

