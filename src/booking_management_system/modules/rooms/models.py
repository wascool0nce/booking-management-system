from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, ForeignKey, Numeric
from sqlalchemy.orm import Mapped, mapped_column

from booking_management_system.database import Base
from booking_management_system.modules.identity.models import User


class Room(Base):
    __tablename__ = "rooms"
    __table_args__ = (CheckConstraint("price > 0", name="positive_room_price"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    title: Mapped[str]
    hotel_name: Mapped[str]
    location: Mapped[str]
    description: Mapped[str]
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    manager_id: Mapped[UUID] = mapped_column(ForeignKey(User.id))
