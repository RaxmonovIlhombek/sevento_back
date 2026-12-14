from dataclasses import dataclass
from typing import ClassVar

from core.events import Event


@dataclass(frozen=True, kw_only=True)
class FulfillmentStatusChanged(Event):
    name: ClassVar[str] = "fulfillment.status_changed"
    aggregate_type: ClassVar[str] = "fulfillment"
    aggregate_id_field: ClassVar[str] = "fulfillment_id"

    fulfillment_id: int
    sale_id: int
    number: str
    status: str
    previous_status: str | None = None
    courier_id: int | None = None
    note: str = ""
