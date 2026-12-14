from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Every OpsPilot table inherits from this."""