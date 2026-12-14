from datetime import date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Numeric, false
from sqlalchemy.orm import Mapped, mapped_column, relationship

from booking_management_system.database import Base
from booking_management_system.modules.identity.models import User
from booking_management_system.modules.rooms.models import Room


class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = (
        CheckConstraint("check_out > check_in", name="valid_booking_dates"),
        CheckConstraint("total_price > 0", name="positive_total_price"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey(User.id))
    room_id: Mapped[UUID] = mapped_column(ForeignKey(Room.id, ondelete="RESTRICT"))
    check_in: Mapped[date]
    check_out: Mapped[date]
    total_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    is_confirmed: Mapped[bool] = mapped_column(server_default=false())

    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notification: Mapped[str | None]

    room: Mapped[Room] = relationship(lazy="selectin")
