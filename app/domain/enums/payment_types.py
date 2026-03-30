from enum import Enum


class PaymentTypesEnum(str, Enum):
    PAYPAL = "paypal"
    DEBIT_CARD = "debit_card"
    CREDIT_CARD = "credit_card"
    BANK_TRANSFER = "bank_transfer"
    CRYPTOCURRENCY = "cryptocurrency"
    CASH_ON_DELIVERY = "cash_on_delivery"
