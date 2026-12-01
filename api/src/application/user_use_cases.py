"""Casos de uso de user-management (capa application)."""
from src.application.ports import PasswordHasher, TokenIssuer, UserRepository
from src.domain.entities import Role, User, UserType
from src.domain.errors import (
    DuplicateEmailError,
    InactiveAccountError,
    InvalidCredentialsError,
    NotFoundError,
    ValidationError,
)


class RegisterUser:
    def __init__(self, users: UserRepository, hasher: PasswordHasher) -> None:
        self._users = users
        self._hasher = hasher

    def execute(self, *, name: str, email: str, id_number: str,
                user_type: str, role: str, password: str) -> User:
        if not name.strip():
            raise ValidationError("El nombre es obligatorio")
        if not email.strip():
            raise ValidationError("El correo es obligatorio")
        if not password:
            raise ValidationError("La contraseña es obligatoria")
        try:
            UserType(user_type)
            Role(role)
        except ValueError:
            raise ValidationError("Tipo de usuario o rol no válido") from None
        if self._users.get_by_email(email) is not None:
            raise DuplicateEmailError("Ese correo ya está en uso")
        user = User(
            name=name.strip(),
            email=email.strip(),
            id_number=id_number.strip(),
            user_type=UserType(user_type),
            role=Role(role),
            password_hash=self._hasher.hash(password),
        )
        return self._users.add(user)


class LoginUser:
    def __init__(self, users: UserRepository, hasher: PasswordHasher,
                 tokens: TokenIssuer) -> None:
        self._users = users
        self._hasher = hasher
        self._tokens = tokens

    def execute(self, *, email: str, password: str) -> tuple[str, User]:
        user = self._users.get_by_email(email)
        if user is None or not self._hasher.verify(password, user.password_hash):
            # Mensaje genérico: no revelar si falló el correo o la contraseña
            raise InvalidCredentialsError("Credenciales inválidas")
        if not user.active:
            # Solo se revela la inactividad con credenciales correctas
            raise InactiveAccountError("La cuenta está inactiva")
        return self._tokens.issue(user), user


class DeactivateUser:
    def __init__(self, users: UserRepository) -> None:
        self._users = users

    def execute(self, *, user_id: int) -> User:
        user = self._users.get_by_id(user_id)
        if user is None:
            raise NotFoundError("Usuario no encontrado")
        user.active = False
        return self._users.save(user)


class ListUsers:
    """Listado para la pantalla de gestión de usuarios (rol bibliotecario)."""

    def __init__(self, users: UserRepository) -> None:
        self._users = users

    def execute(self) -> list[User]:
        return self._users.list_all()
