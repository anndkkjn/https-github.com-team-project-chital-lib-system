from __future__ import annotations

from abc import ABC, abstractmethod

from domain_models import (
    Author,
    Book,
    Category,
    EBook,
    IterableCollection,
    Journal,
    LibraryIterator,
    Publication,
    PublicationDescription,
)


class Catalog(IterableCollection[Publication]):
    """Каталог изданий, проверяющий уникальность библиографических ключей."""

    def __init__(self) -> None:
        """Создаёт пустой каталог."""
        self._publications: list[Publication] = []

    def addPublication(self, pub: Publication) -> None:
        """Добавляет издание pub. При дублировании ключа возбуждает ValueError."""
        key = pub.catalogKey()
        if any(item.catalogKey() == key for item in self._publications):
            raise ValueError(f"Издание с ключом {key} уже существует")
        self._publications.append(pub)

    def createIterator(
        self, author: Author | None = None, category: Category | None = None
    ) -> LibraryIterator[Publication]:
        """Возвращает итератор каталога с фильтрами author и category."""
        from iterators import CatalogFilterIterator

        return CatalogFilterIterator(self._publications, author, category)


class PublicationCreator(ABC):
    """Фабричный метод для создания и регистрации издания."""

    @abstractmethod
    def createPublication(self, description: PublicationDescription) -> Publication:
        """Создаёт издание. При несовместимости реквизитов
        с видом издания возбуждает ValueError.
        """
        ...

    def registerInCatalog(
        self, catalog: Catalog, description: PublicationDescription
    ) -> Publication:
        """Создаёт издание и добавляет его в catalog. Возбуждает ValueError при дублировании."""
        publication = self.createPublication(description)
        catalog.addPublication(publication)
        return publication


class BookCreator(PublicationCreator):
    """Фабрика печатных книг."""

    def createPublication(self, description: PublicationDescription) -> Book:
        """Создаёт издание по description. Несовместимые реквизиты приводят к ValueError."""
        return Book(description)


class JournalCreator(PublicationCreator):
    """Фабрика выпусков журналов."""

    def createPublication(self, description: PublicationDescription) -> Journal:
        """Создаёт издание по description. Несовместимые реквизиты приводят к ValueError."""
        return Journal(description)


class EBookCreator(PublicationCreator):
    """Фабрика электронных изданий."""

    def createPublication(self, description: PublicationDescription) -> EBook:
        """Создаёт издание по description. Несовместимые реквизиты приводят к ValueError."""
        return EBook(description)
