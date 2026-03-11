"""app/db/base.py — SQLAlchemy declarative base + model imports for table creation."""
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


# Import all models here so SQLAlchemy knows about them when create_all is called
from app.models import models      # noqa: E402, F401
from app.models import ipam_models  # noqa: E402, F401
from app.models import provisioning_models  # noqa: E402, F401
