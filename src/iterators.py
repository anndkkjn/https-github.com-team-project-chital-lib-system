from collections.abc import Sequence

from domain_models import Author, Category, Copy, LibraryIterator, Publication


class CatalogFilterIterator(LibraryIterator[Publication]):
    """Итератор каталога с фильтрами по автору и категории."""

    def __init__(
        self,
        publications: Sequence[Publication],
        author: Author | None = None,
        category: Category | None = None,
    ) -> None:
        # Защитное копирование коллекции на момент создания итератора
        """Сохраняет снимок каталога и условия фильтрации."""
        self._items = tuple(publications)
        self._author = author
        self._category = category
        self._index = 0

    def hasNext(self) -> bool:
        """Проверяет наличие подходящего элемента без его выдачи."""
        while self._index < len(self._items):
            candidate = self._items[self._index]
            author_ok = (self._author is None) or (self._author in candidate.authors)
            category_ok = self._category in (None, candidate.category)
            if author_ok and category_ok:
                return True
            self._index += 1
        return False

    def __next__(self) -> Publication:
        """Возвращает следующий элемент или возбуждает StopIteration."""
        if not self.hasNext():
            raise StopIteration
        item = self._items[self._index]
        self._index += 1
        return item


class AvailableCopyIterator(LibraryIterator[Copy]):
    """Итератор экземпляров, доступных для выдачи."""

    def __init__(self, copies: Sequence[Copy]) -> None:
        """Сохраняет список экземпляров для обхода."""
        self._copies = tuple(copies)
        self._index = 0

    def hasNext(self) -> bool:
        """Проверяет наличие подходящего элемента без его выдачи."""
        while self._index < len(self._copies):
            if self._copies[self._index].isAvailable:
                return True
            self._index += 1
        return False

    def __next__(self) -> Copy:
        """Возвращает следующий элемент или возбуждает StopIteration."""
        if not self.hasNext():
            raise StopIteration
        copy = self._copies[self._index]
        self._index += 1
        return copy
