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
    DIRECTORY_NOT_FOUND= (
        "DNF-404",
        "Directory not found",
        "The specified directory was not found on the server",
    )
    AGENT_MANAGER_INIT_ERROR=(
        "AMIE-500",
        "AgentManager initialization failed",
        "Failed to initialize the AgentManager",
    )