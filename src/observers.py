from queue import Empty, Queue
from typing import Protocol

from domain_models import Loan, LoanEvent, LoanObserver


class Notifier(Protocol):
    """Интерфейс передачи уведомления получателю."""

    def send(self, recipient: str, message: str) -> bool:
        """Передаёт message получателю recipient и возвращает признак приёма."""
        ...


class QueuedNotifier:
    """Принимает уведомления в очередь для фоновой доставки."""

    def __init__(self, transport: Notifier) -> None:
        """Создаёт очередь для отложенной отправки через transport."""
        self._transport = transport
        self._pending: Queue[tuple[str, str]] = Queue()

    def send(self, recipient: str, message: str) -> bool:
        """Подтверждает постановку уведомления в локальную очередь."""
        self._pending.put_nowait((recipient, message))
        return True

    def deliverNext(self) -> bool | None:
        """Передаёт одно уведомление транспорту или возвращает None для пустой очереди."""
        try:
            recipient, message = self._pending.get_nowait()
        except Empty:
            return None
        return self._transport.send(recipient, message)


class NotificationObserver(LoanObserver):
    """Подписчик, который передаёт уведомления транспорту."""

    def __init__(self, notifier: Notifier) -> None:
        """Привязывает подписчика к транспорту уведомлений."""
        self._notifier = notifier
        self.sent_messages: list[tuple[str, str]] = []

    def update(self, loan: Loan, event: LoanEvent) -> None:
        """Формирует уведомление о событии выдачи и передаёт его транспорту."""
        text = f"Выдача №{loan.loanId} (экз. {loan.copy.inventoryNumber}): событие {event.value}"
        if self._notifier.send(loan.readerLogin, text):
            self.sent_messages.append((loan.readerLogin, text))


class AuditLogObserver(LoanObserver):
    """Подписчик, который сохраняет события в журнал аудита."""

    def __init__(self) -> None:
        """Открывает пустой журнал событий выдачи."""
        self.records: list[str] = []

    def update(self, loan: Loan, event: LoanEvent) -> None:
        """Добавляет выдачу, получателя и событие в журнал аудита."""
        self.records.append(
            f"[AUDIT] loan={loan.loanId} reader={loan.readerLogin} event={event.value}"
        )
