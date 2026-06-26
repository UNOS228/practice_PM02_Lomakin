
class DomainError(Exception):
    """Базовое исключение для доменных ошибок"""
    pass


class ValidationError(DomainError):
    """Ошибка валидации"""
    pass


class NotFoundError(DomainError):
    """Сущность не найдена"""
    pass


class ProductNotFoundError(NotFoundError):
    """Товар не найден"""
    pass


class InsufficientStockError(DomainError):
    """Недостаточное количество товара"""
    pass


class ReservationNotFoundError(NotFoundError):
    """Резервирование не найдено"""
    pass


class ReservationExpiredError(DomainError):
    """Резервирование истекло"""
    pass


class NegativeQuantityError(ValidationError):
    """Отрицательное количество"""
    pass


class InvalidOperationError(DomainError):
    """Некорректная операция"""
    pass