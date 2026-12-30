class LLMError(Exception):
    """Base exception for LLM-related failures."""
    pass


class LLMConfigurationError(LLMError):
    """Missing or invalid LLM configuration."""
    pass


class LLMAuthenticationError(LLMError):
    """LLM authentication or permission failure."""
    pass


class LLMRateLimitError(LLMError):
    """LLM API rate limit exceeded."""
    pass


class LLMUnavailableError(LLMError):
    """LLM service temporarily unavailable."""
    pass


class LLMRequestError(LLMError):
    """LLM API request failed."""
    pass


class LLMResponseError(LLMError):
    """Empty or invalid LLM response."""
    pass