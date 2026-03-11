"""app/core/exceptions.py — Platform-wide custom exceptions"""
from fastapi import status


class PlatformException(Exception):
    def __init__(self, message: str, error_code: str, status_code: int = 400):
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        super().__init__(message)


class AuthenticationError(PlatformException):
    def __init__(self, message: str = "Authentication failed"):
        super().__init__(message, "AUTH_FAILED", status.HTTP_401_UNAUTHORIZED)


class TokenExpiredError(PlatformException):
    def __init__(self, message: str = "Token expired"):
        super().__init__(message, "TOKEN_EXPIRED", status.HTTP_401_UNAUTHORIZED)


class MFARequiredError(PlatformException):
    def __init__(self, message: str = "MFA required"):
        super().__init__(message, "MFA_REQUIRED", status.HTTP_403_FORBIDDEN)


class AccountLockedError(PlatformException):
    def __init__(self, message: str = "Account locked"):
        super().__init__(message, "ACCOUNT_LOCKED", status.HTTP_423_LOCKED)


class PermissionDeniedError(PlatformException):
    def __init__(self, message: str = "Permission denied"):
        super().__init__(message, "PERMISSION_DENIED", status.HTTP_403_FORBIDDEN)


class ResourceNotFoundError(PlatformException):
    def __init__(self, resource: str = "Resource"):
        super().__init__(f"{resource} not found", "NOT_FOUND", status.HTTP_404_NOT_FOUND)


class TerraformGenerationError(PlatformException):
    def __init__(self, message: str):
        super().__init__(message, "TF_GEN_ERROR", status.HTTP_500_INTERNAL_SERVER_ERROR)


class PolicyViolationError(PlatformException):
    def __init__(self, message: str):
        super().__init__(message, "POLICY_VIOLATION", status.HTTP_422_UNPROCESSABLE_ENTITY)


class ChangeRecordNotApprovedError(PlatformException):
    def __init__(self, message: str):
        super().__init__(message, "CHANGE_NOT_APPROVED", status.HTTP_422_UNPROCESSABLE_ENTITY)
