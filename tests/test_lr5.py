import unittest
from datetime import date

from domain_models import (
    Copy,
    CopyState,
    Fine,
    Loan,
    LoanAlreadyClosedError,
    LoanStatus,
    Reader,
)
from observers import AuditLogObserver, NotificationObserver, QueuedNotifier


class RecordingNotifier:
    def __init__(self):
        self.delivered = []

    def send(self, recipient, message):
        self.delivered.append((recipient, message))
        return True


class Lab5Scenarios(unittest.TestCase):
    def setUp(self):
        self.reader = Reader("reader")
        self.copy = Copy("INV-501")
        self.loan = Loan(1, self.reader, self.copy, issue_date=date(2026, 9, 1))
        self.audit = AuditLogObserver()
        self.loan.attach(self.audit)

    def test_issue_then_return_on_deadline(self):
        self.assertIs(self.copy.state, CopyState.ISSUED)
        self.assertFalse(self.loan.checkOverdue(date(2026, 9, 15)))
        self.loan.registerReturn(date(2026, 9, 15))
        self.assertIs(self.loan.status, LoanStatus.CLOSED)
        self.assertIs(self.copy.state, CopyState.AVAILABLE)
        self.assertEqual(self.loan.getFines(), ())
        self.assertTrue(self.audit.records[0].endswith("event=RETURNED"))

    def test_overdue_check_prevents_duplicate_notification(self):
        self.assertTrue(self.loan.checkOverdue(date(2026, 9, 16)))
        self.assertIs(self.loan.status, LoanStatus.OVERDUE)
        self.assertFalse(self.loan.checkOverdue(date(2026, 9, 17)))
        self.loan.registerReturn(date(2026, 9, 18))
        self.assertEqual(self.reader.totalDebt, 150.0)
        self.assertEqual(
            [x.split("event=")[-1] for x in self.audit.records], ["OVERDUE", "RETURNED"]
        )
        with self.assertRaises(LoanAlreadyClosedError):
            self.loan.registerReturn(date(2026, 9, 19))
        self.assertEqual(len(self.loan.getFines()), 1)

    def test_return_preserves_archived_copy_and_caps_fine(self):
        self.copy.softDelete()
        self.loan.registerReturn(date(2026, 12, 1), daily_rate=100.0)
        self.assertTrue(self.copy.isDeleted)
        self.assertIs(self.copy.state, CopyState.ISSUED)
        self.assertEqual(self.reader.totalDebt, Fine.MAX_AMOUNT)

    def test_rejects_bad_return_without_updates(self):
        with self.assertRaises(ValueError):
            self.loan.registerReturn(date(2026, 8, 31))
        with self.assertRaises(ValueError):
            self.loan.registerReturn(date(2026, 9, 18), daily_rate=float("nan"))
        self.assertIs(self.loan.status, LoanStatus.ACTIVE)
        self.assertEqual(self.loan.getFines(), ())
        self.assertEqual(self.audit.records, [])

    def test_background_delivery_is_separate_from_return(self):
        transport = RecordingNotifier()
        notifier = QueuedNotifier(transport)
        self.loan.attach(NotificationObserver(notifier))
        self.loan.registerReturn(date(2026, 9, 15))
        self.assertEqual(transport.delivered, [])
        self.assertTrue(notifier.deliverNext())
        self.assertEqual(len(transport.delivered), 1)
        self.assertIn("RETURNED", transport.delivered[0][1])
        self.assertIsNone(notifier.deliverNext())


if __name__ == "__main__":
    unittest.main()
