"""Book API response schemas."""

from pydantic import BaseModel, Field


class Book(BaseModel):
    isbn: str
    title: str
    author: str
    publisher: str
    cover_url: str
    cover_large_url: str


class BookPage(BaseModel):
    items: list[Book]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    page_size: int = Field(ge=1)
    pages: int = Field(ge=0)
