from dataclasses import dataclass, field, asdict
from typing import Optional, Any, Sequence, List, Type
from abc import ABC, abstractmethod
import json
import os
from pathlib import Path


@dataclass(order=True)
class User:
    name: str
    id: int = field(compare=False)
    login: str = field(compare=False)
    password: str = field(repr=False, compare=False)
    email: Optional[str] = field(default=None, compare=False)
    address: Optional[str] = field(default=None, compare=False)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "login": self.login,
            "password": self.password,
            "email": self.email,
            "address": self.address
        }


class IDataRepository(ABC):

    @abstractmethod
    def get_all(self) -> Sequence[Any]:
        pass

    @abstractmethod
    def get_by_id(self, id: int) -> Optional[Any]:
        pass

    @abstractmethod
    def add(self, item: Any) -> None:
        pass

    @abstractmethod
    def update(self, item: Any) -> None:
        pass

    @abstractmethod
    def delete(self, item: Any) -> None:
        pass


class IUserRepository(IDataRepository, ABC):

    @abstractmethod
    def get_by_login(self, login: str) -> Optional[User]:
        pass


class DataRepository(IDataRepository):

    def __init__(self, file_path: str, model: Type):
        self.file_path = file_path
        self.model = model

    
    def _read(self) -> List:
        try:
            with open(self.file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        # except (FileNotFoundError, json.JSONDecodeError):
        except FileNotFoundError:
            data = []
        return [self.model(**item) for item in data]


    def _write(self, items: List) -> None:
        try:
            with open(self.file_path, "w", encoding="utf-8") as f:
                json.dump([item.to_dict() for item in items], f, indent=4)
                # json.dump([asdict(item) for item in items], f, indent=4)
        except OSError:
            print("Ошибка записи в файл")

    def get_all(self) -> Sequence:
        return self._read()

    def get_by_id(self, id: int) -> Optional[Any]:
        for x in self._read():
            if x.id == id:
                return x
        return None
        # return next((x for x in self._read() if x.id == id), None)

    def add(self, item: Any) -> None:
        items = self._read()
        items.append(item)
        self._write(items)

    def update(self, item: Any) -> None:
        items = self._read()
        for i, existing in enumerate(items):
            if existing.id == item.id:
                items[i] = item
                break
        self._write(items)

    def delete(self, item: Any) -> None:
        items = [x for x in self._read() if x.id != item.id]
        self._write(items)



class UserRepository(DataRepository, IUserRepository):

    def get_by_login(self, login: str) -> Optional[User]:
        for user in self.get_all():
            if user.login == login:
                return user
        return None



class IAuthService(ABC):

    @abstractmethod
    def sign_in(self, user: User) -> None:
        pass

    @abstractmethod
    def sign_out(self) -> None:
        pass

    # @property
    @abstractmethod
    def is_authorized(self) -> bool:
        pass

    # @property
    @abstractmethod
    def current_user(self) -> Optional[User]:
        pass


class AuthService(IAuthService):

    def __init__(self, user_repository: IUserRepository, session_file: str):
        self.user_repository = user_repository
        self.session_file = Path(session_file)
        self._current_user: Optional[User] = None
        self._try_auto_login()

    def _try_auto_login(self):
        try:
            with open(self.session_file, "r", encoding="utf-8") as f:
                login = f.read().strip()
        except FileNotFoundError:
            return
        except OSError:
            return
        
        user = self.user_repository.get_by_login(login)
        if user:
            self._current_user = user

    def sign_in(self, user: User) -> None:
        self._current_user = user
        try:
            with open(self.session_file, "w", encoding="utf-8") as f:
                f.write(user.login)
        except OSError:
            print("Ошибка сохранения сессии")

    def sign_out(self) -> None:
        self._current_user = None
        try:
            os.remove(self.session_file)
        except FileNotFoundError:
            pass
        except OSError:
            print("Ошибка удаления файла сессии")

    # @property
    def is_authorized(self) -> bool:
        return self._current_user is not None

    @property
    def current_user(self) -> Optional[User]:
        return self._current_user


if __name__ == "__main__":

    user_repo = UserRepository("users.json", User)
    auth_service = AuthService(user_repo, "session.txt")

    # Добавление пользователей
    user1 = User(id=1, name="Alex", login="alex123", password="pass1")
    user2 = User(id=2, name="Bob", login="bob321", password="pass2")

    user_repo.add(user1)
    user_repo.add(user2)

    # Редактирование
    user1.email = "alex@mail.com"
    user_repo.update(user1)

    # Авторизация
    auth_service.sign_in(user1)
    print("Авторизован:", auth_service.current_user)

    # Смена пользователя
    auth_service.sign_out()
    auth_service.sign_in(user2)
    print("Текущий пользователь:", auth_service.current_user)

    # Автоавторизация при перезапуске
    print("Перезапуск программы...")
    auth_service2 = AuthService(user_repo, "session.txt")
    print("Автологин:", auth_service2.current_user)
    # auth_service2.sign_out()
