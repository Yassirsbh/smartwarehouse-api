from __future__ import annotations

import pytest
from transitions import MachineError

from app.services.order_service import OrderStateMachine


class TestOrderStateMachineValidTransitions:
    def test_pending_to_confirmed(self):
        sm = OrderStateMachine("PENDING")
        sm.confirm()
        assert sm.state == "CONFIRMED"

    def test_confirmed_to_processing(self):
        sm = OrderStateMachine("CONFIRMED")
        sm.process()
        assert sm.state == "PROCESSING"

    def test_processing_to_shipped(self):
        sm = OrderStateMachine("PROCESSING")
        sm.ship()
        assert sm.state == "SHIPPED"

    def test_shipped_to_delivered(self):
        sm = OrderStateMachine("SHIPPED")
        sm.deliver()
        assert sm.state == "DELIVERED"

    def test_full_happy_path(self):
        sm = OrderStateMachine("PENDING")
        sm.confirm()
        sm.process()
        sm.ship()
        sm.deliver()
        assert sm.state == "DELIVERED"

    def test_cancel_from_pending(self):
        sm = OrderStateMachine("PENDING")
        sm.cancel()
        assert sm.state == "CANCELLED"

    def test_cancel_from_confirmed(self):
        sm = OrderStateMachine("CONFIRMED")
        sm.cancel()
        assert sm.state == "CANCELLED"

    def test_cancel_from_processing(self):
        sm = OrderStateMachine("PROCESSING")
        sm.cancel()
        assert sm.state == "CANCELLED"

    def test_cancel_from_shipped(self):
        sm = OrderStateMachine("SHIPPED")
        sm.cancel()
        assert sm.state == "CANCELLED"


class TestOrderStateMachineInvalidTransitions:
    def test_cannot_skip_from_pending_to_processing(self):
        sm = OrderStateMachine("PENDING")
        with pytest.raises(MachineError):
            sm.process()

    def test_cannot_skip_from_pending_to_shipped(self):
        sm = OrderStateMachine("PENDING")
        with pytest.raises(MachineError):
            sm.ship()

    def test_cannot_skip_from_confirmed_to_shipped(self):
        sm = OrderStateMachine("CONFIRMED")
        with pytest.raises(MachineError):
            sm.ship()

    def test_cannot_deliver_from_processing(self):
        sm = OrderStateMachine("PROCESSING")
        with pytest.raises(MachineError):
            sm.deliver()

    def test_cannot_cancel_delivered_order(self):
        sm = OrderStateMachine("DELIVERED")
        with pytest.raises(MachineError):
            sm.cancel()

    def test_cannot_cancel_already_cancelled(self):
        sm = OrderStateMachine("CANCELLED")
        with pytest.raises(MachineError):
            sm.cancel()

    def test_cannot_confirm_shipped_order(self):
        sm = OrderStateMachine("SHIPPED")
        with pytest.raises(MachineError):
            sm.confirm()

    def test_state_does_not_change_on_invalid(self):
        sm = OrderStateMachine("PENDING")
        try:
            sm.ship()
        except MachineError:
            pass
        assert sm.state == "PENDING"


class TestOrderStateMachineInitialization:
    def test_default_state_is_pending(self):
        sm = OrderStateMachine()
        assert sm.state == "PENDING"

    def test_custom_initial_state(self):
        sm = OrderStateMachine("SHIPPED")
        assert sm.state == "SHIPPED"

    def test_all_states_are_valid(self):
        for state in ["PENDING", "CONFIRMED", "PROCESSING", "SHIPPED", "DELIVERED", "CANCELLED"]:
            sm = OrderStateMachine(state)
            assert sm.state == state
