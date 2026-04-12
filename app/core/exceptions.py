from api_exception import BaseExceptionCode


class CustomExceptionCode(BaseExceptionCode):
    LIFESPAN_INIT_ERROR = (
        "LITE-500",
        "Lifespan initialization failed",
        "Lifespan initialization failed",
    )
    NAME_REQUIRED = (
        "NR-422",
        "Name query parameter is required",
        "Name query parameter is required",
    )
    SIMULATED_ERROR = (
        "SE-500",
        "This is a simulated error for testing purposes",
        "Simulated error occurred for testing",
    )
    REDIS_CONNECTION_ERROR = (
        "RCE-503",
        "Redis client error",
        "Failed to connect to Redis or perform Redis operations",
    )
    DIRECTORY_NOT_FOUND = (
        "DNF-404",
        "Directory not found",
        "The specified directory was not found on the server",
    )
    AGENT_MANAGER_INIT_ERROR = (
        "AMIE-500",
        "AgentManager initialization failed",
        "Failed to initialize the AgentManager",
    )

    EMAIL_ALREADY_EXISTS = (
        "EAE-400",
        "If an email exists an OTP will be sent to the email address",
        "The provided email is already registered",
    )
    EMAIL_NOT_VALID = (
        "ENV-400",
        "The provided email is not valid",
        "The provided email address is not valid according to email format standards",
    )

    INVALID_CREDENTIALS= (
        "IC-401",
        "Invalid email or password",
        "The provided email or password is incorrect",
    )
    DOCUMENT_PROCESSING_ERROR= (
        "DPE-500",
        "Error occurred while processing the document",
        "An error occurred while processing the document. Please try again later.",
    )
    FILE_TOO_LARGE= (
        "FTL-413",
        "File size exceeds the maximum limit",
        "The uploaded file size exceeds the maximum allowed limit. Please upload a smaller file.",
    )
    AGENT_RESPONSE_ERROR= (
        "ARE-500",
        "Agent response is empty or invalid",
        "The agent did not return a valid response. Please try again later.",
    )