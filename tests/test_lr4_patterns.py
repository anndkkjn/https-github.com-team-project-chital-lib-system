import unittest
from datetime import date, timedelta

from domain_models import (
    Author,
    Book,
    BookDetails,
    Category,
    Copy,
    EBook,
    EBookDetails,
    Journal,
    JournalDetails,
    Loan,
    PublicationDescription,
    Reader,
)
from factories import BookCreator, Catalog, EBookCreator, JournalCreator
from observers import AuditLogObserver, NotificationObserver


class Lab4PatternsTests(unittest.TestCase):
    def test_factory_method_creates_polymorphic_publications(self):
        catalog = Catalog()
        author = Author(1, "Булгаков М.А.")
        cat_fiction = Category(10, "Художественная литература")
        cat_it = Category(20, "Информационные технологии")

        b = BookCreator().registerInCatalog(
            catalog,
            PublicationDescription(
                "Мастер и Маргарита",
                cat_fiction,
                2022,
                BookDetails("978-5-01", 480),
                (author,),
            ),
        )
        j = JournalCreator().registerInCatalog(
            catalog,
            PublicationDescription(
                "Вестник ИТ",
                cat_it,
                2025,
                JournalDetails("2070-1234", 4),
            ),
        )
        e = EBookCreator().registerInCatalog(
            catalog,
            PublicationDescription(
                "Паттерны ООП",
                cat_it,
                2024,
                EBookDetails("978-5-03", "https://lib.local/3"),
                (author,),
            ),
        )

        self.assertIsInstance(b, Book)
        self.assertEqual(b.getType(), "Книга")
        self.assertIsInstance(j, Journal)
        self.assertEqual(j.getType(), "Журнал")
        self.assertEqual(j.authors, ())
        self.assertEqual(j.issn, "2070-1234")
        self.assertEqual(j.issue, 4)
        self.assertIsInstance(e, EBook)
        self.assertEqual(e.getType(), "Электронное издание")

    def test_observer_notifies_on_overdue_and_return(self):
        class FakeNotifier:
            def send(self, recipient: str, message: str) -> bool:
                return True

        copy = Copy("INV-101")
        reader = Reader("ivanov_a")
        loan = Loan(1, reader, copy, issue_date=date.today() - timedelta(days=20))
        notif_obs = NotificationObserver(FakeNotifier())
        audit_obs = AuditLogObserver()
        loan.attach(notif_obs)
        loan.attach(audit_obs)

        loan.registerReturn(return_date=date.today())

        self.assertEqual(len(loan.getFines()), 1)
        self.assertEqual(reader.fines, loan.getFines())
        self.assertEqual(reader.totalDebt, 300.0)
        self.assertEqual(loan.getFines()[0].amount, 300.0)  # 6 дней просрочки * 50 руб.
        self.assertEqual(len(notif_obs.sent_messages), 2)  # OVERDUE + RETURNED
        self.assertIn("event=OVERDUE", audit_obs.records[0])
        self.assertIn("event=RETURNED", audit_obs.records[1])

    def test_iterator_and_soft_delete_preserve_loan_history(self):
        catalog = Catalog()
        a1 = Author(1, "Гамма Э.")
        a2 = Author(2, "Фаулер М.")
        cat = Category(1, "Проектирование ПО")

        creator = BookCreator()
        book1 = creator.registerInCatalog(
            catalog,
            PublicationDescription(
                "Паттерны",
                cat,
                2020,
                BookDetails("978-1", 366),
                (a1, a2),
            ),
        )
        creator.registerInCatalog(
            catalog,
            PublicationDescription(
                "Рефакторинг",
                cat,
                2021,
                BookDetails("978-2", 448),
                (a2,),
            ),
        )

        c1, c2 = Copy("INV-201"), Copy("INV-202")
        book1.addCopy(c1)
        book1.addCopy(c2)

        # Выдаём c1, затем делаем soft delete всего издания book1
        loan = Loan(77, Reader("petrova_m"), c1)
        book1.softDelete()

        # После мягкого удаления экземпляр остаётся в истории выдачи
        self.assertEqual(list(book1.createIterator()), [])
        self.assertEqual(loan.copy.inventoryNumber, "INV-201")
        self.assertTrue(loan.copy.isDeleted)

        # Фильтрующий итератор каталога по автору a1 возвращает только 1 книгу
        filtered = list(catalog.createIterator(author=a1))
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0].isbn, "978-1")

    def test_factory_rejects_incompatible_details_and_duplicate_issue(self):
        catalog = Catalog()
        cat = Category(1, "ИТ")
        issue = PublicationDescription(
            "Вестник",
            cat,
            2025,
            JournalDetails("2070-1234", 4),
        )

        with self.assertRaisesRegex(ValueError, "BookDetails"):
            BookCreator().registerInCatalog(catalog, issue)
        self.assertEqual(list(catalog.createIterator()), [])

        creator = JournalCreator()
        first = creator.registerInCatalog(catalog, issue)
        with self.assertRaisesRegex(ValueError, "уже существует"):
            creator.registerInCatalog(catalog, issue)

        second = creator.registerInCatalog(
            catalog,
            PublicationDescription(
                "Вестник",
                cat,
                2025,
                JournalDetails("2070-1234", 5),
            ),
        )
        self.assertEqual(list(catalog.createIterator()), [first, second])


if __name__ == "__main__":
    unittest.main()
