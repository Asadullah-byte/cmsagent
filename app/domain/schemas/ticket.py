from api_exception import ResponseModel
from pydantic import BaseModel, Field
from pydantic import field_validator


class TicketWebhookRequestSchema(BaseModel):
    ticket_id: int = Field(..., description="Ticket identifier from the webhook payload")
    user_email: str = Field(..., description="Email of the user associated with the ticket")
    user_name: str = Field(..., description="Name of the user associated with the ticket")

    @field_validator("ticket_id", mode="before")
    @classmethod
    def normalize_ticket_id(cls, value: int | str) -> int:
        if isinstance(value, str):
            value = value.strip()
            if not value.isdigit():
                raise ValueError("ticket_id must be a numeric value")
            value = int(value)

        if not isinstance(value, int) or value <= 0:
            raise ValueError("ticket_id must be a positive integer")

        return value

class TicketWebhookDataSchema(BaseModel):
    ticket_id: int = Field(..., description="Unique identifier for the ticket")

class TicketWebhookResponseSchema(ResponseModel):
    data: TicketWebhookDataSchema | None = Field(None, description="Data related to the ticket webhook response")