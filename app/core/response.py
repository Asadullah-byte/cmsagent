# from app.domain.schemas.error import APIError
# from typing import Generic, TypeVar
# from pydantic import BaseModel

# T = TypeVar("T")


# class BaseAPIResponse(
#     BaseModel, Generic[T]
# ):  # Generic response model for API responses for overall application
#     success: bool
#     message: str


# # Segregation for Succes and Error Responses so that 'error' don't shows up in success responses and vice versa
# class SuccessResponse(BaseAPIResponse, Generic[T]):
#     success: bool = True
#     data: T

#     @classmethod
#     def success_response(
#         cls, data: T, message: str = "Success"
#     ) -> "SuccessResponse[T]":
#         return SuccessResponse(success=True, message=message, data=data)


# class ErrorResponse(BaseAPIResponse):
#     success: bool = False
#     error: APIError

#     @classmethod
#     def error_response(
#         cls, error: APIError, message: str = "An error occurred"
#     ) -> "ErrorResponse":
#         return ErrorResponse(success=False, message=message, error=error)
