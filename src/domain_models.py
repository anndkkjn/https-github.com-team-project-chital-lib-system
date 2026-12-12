from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date, timedelta
from enum import Enum
from math import isfinite
from typing import Protocol, TypeVar


class CopyState(Enum):
    """Состояния библиотечного экземпляра."""

    AVAILABLE = "AVAILABLE"
    ISSUED = "ISSUED"
    RESERVED = "RESERVED"
    LOST = "LOST"
    WRITTEN_OFF = "WRITTEN_OFF"


class LoanStatus(Enum):
    """Состояния выдачи."""

    ACTIVE = "ACTIVE"
    OVERDUE = "OVERDUE"
    CLOSED = "CLOSED"


class LoanEvent(Enum):
    """События, публикуемые для подписчиков выдачи."""

    ISSUED = "ISSUED"
    EXTENDED = "EXTENDED"
    RETURNED = "RETURNED"
    OVERDUE = "OVERDUE"
    LOST = "LOST"


class ReservationStatus(Enum):
    """Состояния бронирования экземпляра."""

    ACTIVE = "ACTIVE"
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"


class FineStatus(Enum):
    """Состояния оплаты штрафа."""

    PENDING = "PENDING"
    PAID = "PAID"
    WRITTEN_OFF = "WRITTEN_OFF"


class InvalidStateTransitionError(Exception):
    """Недопустимый переход состояния экземпляра."""


class LoanAlreadyClosedError(Exception):
    """Попытка повторно зарегистрировать завершённую выдачу."""


@dataclass(frozen=True)
class Author:
    """Запись справочника авторов с идентификатором и именем."""

    author_id: int
    full_name: str

    def __post_init__(self) -> None:
        if not self.full_name or not self.full_name.strip():
            raise ValueError("Имя автора не может быть пустым")


@dataclass(frozen=True)
class Category:
    """Категория библиотечного каталога."""

    category_id: int
    title: str

    def __post_init__(self) -> None:
        if not self.title or not self.title.strip():
            raise ValueError("Название категории не может быть пустым")


T_co = TypeVar("T_co", covariant=True)


class LibraryIterator(Protocol[T_co]):
    """Итератор с проверкой наличия следующего элемента."""

    def __iter__(self) -> LibraryIterator[T_co]:
        """Возвращает текущий итератор."""
        return self

    @abstractmethod
    def __next__(self) -> T_co:
        """Возвращает следующий элемент или возбуждает StopIteration."""
        ...

    @abstractmethod
    def hasNext(self) -> bool:
        """Проверяет наличие подходящего элемента без его выдачи."""
        ...


class IterableCollection(Protocol[T_co]):
    """Коллекция, которая предоставляет специализированный итератор."""

    def createIterator(self) -> LibraryIterator[T_co]:
        """Создаёт итератор по элементам коллекции."""
        ...


@dataclass(frozen=True)
class BookDetails:
    """ISBN, количество страниц и тип переплёта книги."""

    isbn: str
    pages: int
    binding: str = "Твёрдый"

    def __post_init__(self) -> None:
        if not self.isbn.strip() or self.pages <= 0 or not self.binding.strip():
            raise ValueError("Укажите ISBN, положительное число страниц и переплёт")


@dataclass(frozen=True)
class JournalDetails:
    """ISSN журнала и номер выпуска."""

    issn: str
    issue: int

    def __post_init__(self) -> None:
        if not self.issn.strip() or self.issue <= 0:
            raise ValueError("Укажите ISSN и положительный номер выпуска")


@dataclass(frozen=True)
class EBookDetails:
    """ISBN, адрес и формат файла электронного издания."""

    isbn: str
    url: str
    file_format: str = "PDF"

    def __post_init__(self) -> None:
        if not all(value.strip() for value in (self.isbn, self.url, self.file_format)):
            raise ValueError("Укажите ISBN, URL и формат электронного издания")


PublicationDetails = BookDetails | JournalDetails | EBookDetails


@dataclass(frozen=True)
class PublicationDescription:
    """Обязательные сведения и реквизиты для создания издания."""

    title: str
    category: Category
    year: int
    details: PublicationDetails
    authors: tuple[Author, ...] = ()

    def __post_init__(self) -> None:
        if not self.title.strip():
            raise ValueError("Название издания обязательно")
        if not isinstance(self.category, Category):
            raise TypeError("Категория должна быть объектом справочника Category")
        if not isinstance(self.authors, tuple) or any(
            not isinstance(author, Author) for author in self.authors
        ):
            raise TypeError("Авторы должны быть кортежем объектов Author")
        if not 1000 <= self.year <= date.today().year:
            raise ValueError("Некорректный год издания")
        if not isinstance(self.details, (BookDetails, JournalDetails, EBookDetails)):
            raise TypeError("Недопустимый тип реквизитов издания")


class Publication(ABC, IterableCollection["Copy"]):
    """Издание в каталоге и его экземпляры."""

    def __init__(self, description: PublicationDescription) -> None:
        """Инициализирует издание по проверенному описанию."""
        self._description = description
        self._copies: list[Copy] = []

    @property
    def title(self) -> str:
        """Возвращает название издания."""
        return self._description.title

    @property
    def authors(self) -> tuple[Author, ...]:
        """Возвращает авторов издания."""
        return self._description.authors

    @property
    def details(self) -> PublicationDetails:
        """Возвращает реквизиты конкретного типа издания."""
        return self._description.details

    @property
    def category(self) -> Category:
        """Возвращает категорию издания."""
        return self._description.category

    @property
    def year(self) -> int:
        """Возвращает год публикации."""
        return self._description.year

    @abstractmethod
    def getType(self) -> str:
        """Возвращает название типа издания."""
        pass

    def getFullDescription(self) -> str:
        """Формирует строку с типом, названием, авторами и годом издания."""
        authors = ", ".join(author.full_name for author in self.authors)
        byline = f" — {authors}" if authors else ""
        return f"[{self.getType()}] {self.title}{byline} ({self.year})"

    @abstractmethod
    def catalogKey(self) -> tuple[str | int, ...]:
        """Возвращает ключ уникальности издания в каталоге."""
        ...

    def addCopy(self, copy: Copy) -> None:
        """Добавляет экземпляр copy в перечень экземпляров издания."""
        self._copies.append(copy)

    def softDelete(self) -> None:
        """Мягко удаляет все экземпляры издания."""
        for copy in self._copies:
            copy.softDelete()

    def createIterator(self) -> LibraryIterator[Copy]:
        """Возвращает итератор доступных экземпляров."""
        from iterators import AvailableCopyIterator

        return AvailableCopyIterator(self._copies)


class Book(Publication):
    """Печатная книга с ISBN и количеством страниц."""

    def __init__(self, description: PublicationDescription) -> None:
        """Создаёт книгу из описания. Возбуждает ValueError для неподходящих реквизитов."""
        if not isinstance(description.details, BookDetails):
            raise ValueError("Для книги нужны реквизиты BookDetails")
        super().__init__(description)
        self._bookDetails = description.details

    @property
    def isbn(self) -> str:
        """Возвращает ISBN издания."""
        return self._bookDetails.isbn

    @property
    def pages(self) -> int:
        """Возвращает число страниц книги."""
        return self._bookDetails.pages

    def getType(self) -> str:
        """Возвращает название типа издания."""
        return "Книга"

    def catalogKey(self) -> tuple[str | int, ...]:
        """Возвращает ключ уникальности издания в каталоге."""
        return ("ISBN", self.isbn)


class Journal(Publication):
    """Номер журнала, идентифицируемый ISSN, годом и выпуском."""

    def __init__(self, description: PublicationDescription) -> None:
        """Создаёт выпуск. Возбуждает ValueError для неподходящих реквизитов."""
        if not isinstance(description.details, JournalDetails):
            raise ValueError("Для журнала нужны реквизиты JournalDetails")
        super().__init__(description)
        self._journalDetails = description.details

    @property
    def issn(self) -> str:
        """Возвращает ISSN журнала."""
        return self._journalDetails.issn

    @property
    def issue(self) -> int:
        """Возвращает номер выпуска."""
        return self._journalDetails.issue

    def getType(self) -> str:
        """Возвращает название типа издания."""
        return "Журнал"

    def catalogKey(self) -> tuple[str | int, ...]:
        """Возвращает ключ уникальности издания в каталоге."""
        return ("ISSN", self.issn, self.year, self.issue)


class EBook(Publication):
    """Электронное издание с адресом для чтения."""

    def __init__(self, description: PublicationDescription) -> None:
        """Создаёт электронное издание. Возбуждает ValueError для неподходящих реквизитов."""
        if not isinstance(description.details, EBookDetails):
            raise ValueError("Для электронного издания нужны реквизиты EBookDetails")
        super().__init__(description)
        self._ebookDetails = description.details

    @property
    def isbn(self) -> str:
        """Возвращает ISBN издания."""
        return self._ebookDetails.isbn

    def getType(self) -> str:
        """Возвращает название типа издания."""
        return "Электронное издание"

    def catalogKey(self) -> tuple[str | int, ...]:
        """Возвращает ключ уникальности издания в каталоге."""
        return ("ISBN", self.isbn)


_COPY_TRANSITIONS = {
    CopyState.AVAILABLE: {
        CopyState.ISSUED,
        CopyState.RESERVED,
        CopyState.WRITTEN_OFF,
    },
    CopyState.ISSUED: {CopyState.AVAILABLE, CopyState.LOST},
    CopyState.RESERVED: {CopyState.ISSUED, CopyState.AVAILABLE, CopyState.LOST},
    CopyState.LOST: {CopyState.WRITTEN_OFF},
    CopyState.WRITTEN_OFF: set(),
}


class Copy:
    """Учётная запись физического экземпляра издания."""

    def __init__(self, inventory_number: str) -> None:
        """Создаёт доступный экземпляр. Для пустого номера возбуждает ValueError."""
        if not inventory_number:
            raise ValueError("Инвентарный номер обязателен")
        self._inventoryNumber = inventory_number
        self._state = CopyState.AVAILABLE
        self._isDeleted = False

    @property
    def inventoryNumber(self) -> str:
        """Возвращает инвентарный номер экземпляра."""
        return self._inventoryNumber

    @property
    def state(self) -> CopyState:
        """Возвращает учётное состояние экземпляра."""
        return self._state

    @property
    def isDeleted(self) -> bool:
        """Возвращает признак мягкого удаления."""
        return self._isDeleted

    @property
    def isAvailable(self) -> bool:
        """Проверяет, можно ли выдать экземпляр."""
        return (not self._isDeleted) and (self._state is CopyState.AVAILABLE)

    def changeState(self, new_state: CopyState) -> None:
        """Устанавливает new_state. Запрещённый переход вызывает InvalidStateTransitionError."""
        if self._isDeleted:
            raise InvalidStateTransitionError("Экземпляр деактивирован (soft delete)")
        if new_state not in _COPY_TRANSITIONS[self._state]:
            raise InvalidStateTransitionError(
                f"Недопустимый переход {self._state.value} -> {new_state.value}"
            )
        self._state = new_state

    def softDelete(self) -> None:
        """Деактивирует экземпляр с сохранением истории выдач."""
        self._isDeleted = True
        if self._state is CopyState.AVAILABLE:
            self._state = CopyState.WRITTEN_OFF


class LoanObserver(Protocol):
    """Подписчик на события выдачи."""

    def update(self, loan: Loan, event: LoanEvent) -> None:
        """Обрабатывает событие event по выдаче loan."""
        ...


class LoanSubject(Protocol):
    """Интерфейс управления подписчиками выдачи."""

    def attach(self, observer: LoanObserver) -> None:
        """Подписывает observer на события выдачи однократно."""
        ...

    def detach(self, observer: LoanObserver) -> None:
        """Снимает подписку observer, если она есть."""
        ...


class Fine:
    """Начисление за нарушение срока возврата."""

    MAX_AMOUNT: float = 5000.0

    def __init__(self, fine_id: int, amount: float, reason: str) -> None:
        """Создаёт штраф с причиной. Для суммы за пределами лимита возбуждает ValueError."""
        if amount < 0 or amount > Fine.MAX_AMOUNT:
            raise ValueError("Некорректная сумма штрафа")
        self._fineId = fine_id
        self._amount = amount
        self._reason = reason
        self._status = FineStatus.PENDING

    @property
    def amount(self) -> float:
        """Возвращает сумму штрафа."""
        return self._amount

    @property
    def status(self) -> FineStatus:
        """Возвращает статус штрафа."""
        return self._status


class User(ABC):
    """Базовый пользователь библиотеки."""

    def __init__(self, login: str) -> None:
        """Инициализирует пользователя. Для пустого логина возбуждает ValueError."""
        if not login.strip():
            raise ValueError("Логин обязателен")
        self._login = login

    @property
    def login(self) -> str:
        """Возвращает логин пользователя."""
        return self._login

    @abstractmethod
    def getRole(self) -> str:
        """Возвращает идентификатор роли пользователя."""
        ...


class Reader(User):
    """Читатель с историей выдач и начислений."""

    def __init__(self, login: str) -> None:
        """Регистрирует логин читателя и открывает историю выдач."""
        super().__init__(login)
        self._loans: list[Loan] = []

    def getRole(self) -> str:
        """Возвращает идентификатор роли пользователя."""
        return "READER"

    def _registerLoan(self, loan: Loan) -> None:
        self._loans.append(loan)

    @property
    def fines(self) -> tuple[Fine, ...]:
        """Возвращает штрафы по всем выдачам читателя."""
        return tuple(fine for loan in self._loans for fine in loan.getFines())

    @property
    def totalDebt(self) -> float:
        """Вычисляет сумму неоплаченных штрафов читателя."""
        return sum(
            (fine.amount for fine in self.fines if fine.status is FineStatus.PENDING),
            0.0,
        )


class Loan(LoanSubject):
    """Выдача экземпляра читателю и история её закрытия."""

    def __init__(
        self,
        loan_id: int,
        reader: Reader,
        copy: Copy,
        issue_date: date | None = None,
        days: int = 14,
    ) -> None:
        """Оформляет выдачу читателю. Проверяет типы, срок и допустимость смены состояния."""
        if not isinstance(reader, Reader) or not isinstance(copy, Copy):
            raise TypeError("Для выдачи требуются Reader и Copy")
        if days < 1:
            raise ValueError("Срок выдачи должен быть положительным")
        self._loanId = loan_id
        self._reader = reader
        self._copy = copy
        self._issueDate = issue_date or date.today()
        self._dueDate = self._issueDate + timedelta(days=days)
        self._returnDate: date | None = None
        self._status = LoanStatus.ACTIVE
        self._extensions = 0
        self._fines: list[Fine] = []
        self._observers: list[LoanObserver] = []

        self._copy.changeState(CopyState.ISSUED)
        self._reader._registerLoan(self)

    @property
    def loanId(self) -> int:
        """Возвращает идентификатор выдачи."""
        return self._loanId

    @property
    def readerLogin(self) -> str:
        """Возвращает логин получателя экземпляра."""
        return self._reader.login

    @property
    def copy(self) -> Copy:
        """Возвращает экземпляр, связанный с выдачей."""
        return self._copy

    @property
    def status(self) -> LoanStatus:
        """Возвращает статус выдачи."""
        return self._status

    def attach(self, observer: LoanObserver) -> None:
        """Подписывает observer на события выдачи однократно."""
        if observer not in self._observers:
            self._observers.append(observer)

    def detach(self, observer: LoanObserver) -> None:
        """Снимает подписку observer, если она есть."""
        if observer in self._observers:
            self._observers.remove(observer)

    def _notify(self, event: LoanEvent) -> None:
        for observer in tuple(self._observers):
            observer.update(self, event)

    def extend(self, extra_days: int = 14) -> None:
        """Один раз продлевает активную выдачу на положительное число дней."""
        if self._status is not LoanStatus.ACTIVE or self._extensions >= 1:
            raise ValueError("Продление выдачи невозможно")
        if extra_days < 1:
            raise ValueError("Срок продления должен быть положительным")
        self._dueDate += timedelta(days=extra_days)
        self._extensions += 1
        self._notify(LoanEvent.EXTENDED)

    def checkOverdue(self, onDate: date | None = None) -> bool:
        """Фиксирует наступившую просрочку и возвращает признак перехода."""
        if self._status is not LoanStatus.ACTIVE:
            return False
        if (onDate or date.today()) <= self._dueDate:
            return False
        self._status = LoanStatus.OVERDUE
        self._notify(LoanEvent.OVERDUE)
        return True

    def registerReturn(self, return_date: date | None = None, daily_rate: float = 50.0) -> None:
        """Закрывает выдачу и при просрочке добавляет штраф.

        Для закрытой выдачи возбуждает LoanAlreadyClosedError. Дата до
        оформления выдачи и некорректный тариф приводят к ValueError.
        """
        if self._status is LoanStatus.CLOSED:
            raise LoanAlreadyClosedError("Выдача уже закрыта")
        actualDate = return_date or date.today()
        if actualDate < self._issueDate:
            raise ValueError("Дата возврата раньше даты выдачи")
        if not isfinite(daily_rate) or daily_rate < 0:
            raise ValueError("Некорректный дневной тариф")
        if not self._copy.isDeleted and self._copy.state is not CopyState.ISSUED:
            raise InvalidStateTransitionError("Экземпляр не числится выданным")

        overdueDays = max(0, (actualDate - self._dueDate).days)
        overdueDetectedOnReturn = overdueDays > 0 and self._status is LoanStatus.ACTIVE
        if overdueDays > 0:
            amount = min(overdueDays * daily_rate, Fine.MAX_AMOUNT)
            fine = Fine(len(self._fines) + 1, amount, f"Просрочка {overdueDays} дн.")
            self._fines.append(fine)

        self._returnDate = actualDate
        self._status = LoanStatus.CLOSED
        if not self._copy.isDeleted:
            self._copy.changeState(CopyState.AVAILABLE)
        if overdueDetectedOnReturn:
            self._notify(LoanEvent.OVERDUE)
        self._notify(LoanEvent.RETURNED)

    def getFines(self) -> tuple[Fine, ...]:
        """Возвращает снимок списка штрафов этой выдачи."""
        return tuple(self._fines)
