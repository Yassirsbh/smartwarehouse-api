from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select
from transitions import Machine, MachineError

from app.models.order import Order, OrderItem, OrderStatusEnum
from app.models.warehouse import Item, MovementTypeEnum, StockMovement


class OrderStateMachine:
    STATES = [s.value for s in OrderStatusEnum]

    TRANSITIONS = [
        {"trigger": "confirm", "source": "PENDING", "dest": "CONFIRMED"},
        {"trigger": "process", "source": "CONFIRMED", "dest": "PROCESSING"},
        {"trigger": "ship", "source": "PROCESSING", "dest": "SHIPPED"},
        {"trigger": "deliver", "source": "SHIPPED", "dest": "DELIVERED"},
        {
            "trigger": "cancel",
            "source": ["PENDING", "CONFIRMED", "PROCESSING", "SHIPPED"],
            "dest": "CANCELLED",
        },
    ]

    def __init__(self, initial_state: str = "PENDING") -> None:
        self.state = initial_state
        self.machine = Machine(
            model=self,
            states=self.STATES,
            transitions=self.TRANSITIONS,
            initial=initial_state,
            ignore_invalid_triggers=False,
        )


class OrderService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_order(
        self,
        order_number: str,
        order_type: str,
        created_by: str,
        items_data: list[dict],
        customer_name: str | None = None,
        supplier_id: int | None = None,
        notes: str | None = None,
    ) -> Order:
        total = Decimal("0.00")
        order_items: list[OrderItem] = []

        for item_data in items_data:
            item = await self.session.get(Item, item_data["item_id"])
            if not item:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Item {item_data['item_id']} not found",
                )
            unit_price = item.unit_price
            quantity = item_data["quantity"]
            total += unit_price * quantity
            order_items.append(
                OrderItem(
                    item_id=item.id,
                    quantity=quantity,
                    unit_price=unit_price,
                )
            )

        order = Order(
            order_number=order_number,
            order_type=order_type,
            customer_name=customer_name,
            supplier_id=supplier_id,
            total_amount=total,
            notes=notes,
            created_by=created_by,
        )
        self.session.add(order)
        await self.session.flush()

        for oi in order_items:
            oi.order_id = order.id
            self.session.add(oi)

        await self.session.commit()
        await self.session.refresh(order)
        return order

    async def transition_order(
        self,
        order_id: uuid.UUID,
        trigger: str,
        user_email: str,
    ) -> Order:
        order = await self.session.get(Order, order_id)
        if not order:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")

        sm = OrderStateMachine(initial_state=str(order.status))
        try:
            getattr(sm, trigger)()
        except MachineError:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Cannot transition order from '{order.status}' with trigger '{trigger}'",
            )

        new_status = OrderStatusEnum(sm.state)

        if trigger == "ship":
            await self._decrement_stock(order)

        if trigger == "cancel" and order.status == OrderStatusEnum.SHIPPED:
            await self._restore_stock(order)

        order.status = new_status
        order.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        self.session.add(order)
        await self.session.commit()
        await self.session.refresh(order)
        return order

    async def _decrement_stock(self, order: Order) -> None:
        result = await self.session.exec(
            select(OrderItem).where(OrderItem.order_id == order.id)
        )
        order_items = result.all()
        for oi in order_items:
            item = await self.session.get(Item, oi.item_id)
            if item:
                item.quantity_on_hand = max(0, item.quantity_on_hand - oi.quantity)
                movement = StockMovement(
                    item_id=item.id,
                    movement_type=MovementTypeEnum.OUTBOUND,
                    quantity=-oi.quantity,
                    reference_id=str(order.order_number),
                )
                self.session.add(item)
                self.session.add(movement)
        await self.session.flush()

    async def _restore_stock(self, order: Order) -> None:
        result = await self.session.exec(
            select(OrderItem).where(OrderItem.order_id == order.id)
        )
        order_items = result.all()
        for oi in order_items:
            item = await self.session.get(Item, oi.item_id)
            if item:
                item.quantity_on_hand += oi.quantity
                movement = StockMovement(
                    item_id=item.id,
                    movement_type=MovementTypeEnum.RETURN,
                    quantity=oi.quantity,
                    reference_id=str(order.order_number),
                    notes="Restored due to order cancellation",
                )
                self.session.add(item)
                self.session.add(movement)
        await self.session.flush()
