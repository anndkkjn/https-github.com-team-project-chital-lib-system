from __future__ import annotations

from abc import ABC, abstractmethod
from domain_models import (
    Author, Category, Publication, Book, Journal, EBook,
    PublicationDescription,
    IterableCollection, LibraryIterator,
)


class Catalog(IterableCollection[Publication]):
    def __init__(self) -> None:
        self._publications: list[Publication] = []

    def addPublication(self, pub: Publication) -> None:
        key = pub.catalogKey()
        if any(item.catalogKey() == key for item in self._publications):
            raise ValueError(f"Издание с ключом {key} уже существует")
        self._publications.append(pub)

    def createIterator(
        self, author: Author | None = None, category: Category | None = None
    ) -> LibraryIterator[Publication]:
        from iterators import CatalogFilterIterator
        return CatalogFilterIterator(self._publications, author, category)


class PublicationCreator(ABC):
    @abstractmethod
    def createPublication(self, description: PublicationDescription) -> Publication:
        """Создаёт издание. При несовместимости реквизитов
        с видом издания возбуждает ValueError.
        """
        ...

    def registerInCatalog(
        self, catalog: Catalog, description: PublicationDescription
    ) -> Publication:
        publication = self.createPublication(description)
        catalog.addPublication(publication)
        return publication


class BookCreator(PublicationCreator):
    def createPublication(self, description: PublicationDescription) -> Book:
        return Book(description)


class JournalCreator(PublicationCreator):
    def createPublication(self, description: PublicationDescription) -> Journal:
        return Journal(description)


class EBookCreator(PublicationCreator):
    def createPublication(self, description: PublicationDescription) -> EBook:
        return EBook(description)
