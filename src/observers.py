from queue import Empty, Queue
from typing import Protocol
from domain_models import Loan, LoanEvent, LoanObserver


class Notifier(Protocol):
    def send(self, recipient: str, message: str) -> bool:
        ...


class QueuedNotifier:
    """Принимает уведомления в очередь для фоновой доставки."""

    def __init__(self, transport: Notifier) -> None:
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
    def __init__(self, notifier: Notifier) -> None:
        self._notifier = notifier
        self.sent_messages: list[tuple[str, str]] = []

    def update(self, loan: Loan, event: LoanEvent) -> None:
        text = (
            f"Выдача №{loan.loanId} (экз. {loan.copy.inventoryNumber}): "
            f"событие {event.value}"
        )
        if self._notifier.send(loan.readerLogin, text):
            self.sent_messages.append((loan.readerLogin, text))


class AuditLogObserver(LoanObserver):
    def __init__(self) -> None:
        self.records: list[str] = []

    def update(self, loan: Loan, event: LoanEvent) -> None:
        self.records.append(
            f"[AUDIT] loan={loan.loanId} reader={loan.readerLogin} "
            f"event={event.value}"
        )
