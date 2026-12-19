class AppException(Exception):
    def __init__(
        self,
        message: str,
        code: int,
        details: str | None = None,
    ):
        self.message = message
        self.code = code
        self.details = details

        super().__init__(message)


class SkinNotFoundError(AppException):
    def __init__(self):
        super().__init__(
            message="Skin Not Found",
            code=404,
            details="The requested skin does not exist.",
        )


class DuplicateSkinError(AppException):
    def __init__(self):
        super().__init__(
            message="Duplicate Skin",
            code=409,
            details="A skin with the same name and weapon already exists.",
        )


class SkinInUseError(AppException):
    def __init__(self):
        super().__init__(
            message="Skin In Use",
            code=409,
            details="Cannot delete a skin with associated listings.",
        )


class DatabaseUnavailableError(AppException):
    def __init__(self):
        super().__init__(
            message="Database Unavailable",
            code=503,
            details="The database is temporarily unavailable.",
        )


class DuplicateEmailError(AppException):
    def __init__(self):
        super().__init__(
            message="Duplicate Email",
            code=409,
            details="A user with this email address already exists.",
        )


class InvalidCredentialsError(AppException):
    def __init__(self):
        super().__init__(
            message="Authentication failed",
            code=401,
            details="Invalid email or password",
        )


class UserNotFoundError(AppException):
    def __init__(self):
        super().__init__(
            message="User not Found",
            code=404,
            details="Requested User doesnt Exist",
        )


class InvalidFloatValueError(AppException):
    def __init__(self):
        super().__init__(
            message="Invalid Float Range",
            code=422,
            details="The float value is outside the permitted range for the selected skin.",
        )


class InventoryItemNotFoundError(AppException):
    def __init__(self):
        super().__init__(
            message="Inventory item not found",
            code=404,
            details="The requested inventory item was not found.",
        )
