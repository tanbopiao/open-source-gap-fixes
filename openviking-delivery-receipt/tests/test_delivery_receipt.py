"""Conformance scenarios for the delivery settlement contract (proposal E).

These mirror the acceptance criteria in the RFC: run identical delivery /
retry / stale-ACK-injection scenarios and assert (a) late ACKs are rejected
no-ops; (b) serial ordering is preserved under late-ACK injection; (c) Work
settlement is never mutated by stale deliveries.
"""

import unittest

from delivery_receipt import ReceiptQueueBackend


class TestDeliverySettlement(unittest.TestCase):
    def setUp(self):
        self.q = ReceiptQueueBackend()

    def test_dequeue_returns_fresh_delivery_id_per_attempt(self):
        self.q.enqueue("m1")
        _, d1 = self.q.dequeue()
        self.q.retry("m1", d1)  # redelivery path (receipt-keyed)
        _, d2 = self.q.dequeue()
        self.assertNotEqual(d1, d2)  # delivery_id changes on every redelivery

    def test_late_ack_from_stale_delivery_is_noop(self):
        # The #8199 scenario: message redelivered, then the FIRST delivery's
        # ACK arrives late.
        self.q.enqueue("m1")
        _, d1 = self.q.dequeue()
        self.q.retry("m1", d1)
        _, d2 = self.q.dequeue()
        r = self.q.ack("m1", d1)  # stale receipt
        self.assertFalse(r.settled)
        self.assertTrue(self.q.is_processing("m1"))  # current delivery untouched

    def test_current_ack_settles(self):
        self.q.enqueue("m1")
        _, d = self.q.dequeue()
        r = self.q.ack("m1", d)
        self.assertTrue(r.settled)
        self.assertFalse(self.q.is_processing("m1"))

    def test_backward_compat_ack_by_message_id(self):
        # Legacy NULL-receipt delivery: settlement falls back to message_id
        # (current upstream behavior).
        self.q.enqueue("m1")
        self.q.dequeue(with_receipt=False)
        r = self.q.ack("m1")
        self.assertTrue(r.settled)

    # -- Revision consistency tests (2026-12-02) -------------------------------
    # The bare-ID fallback is scoped to legacy NULL-receipt rows only;
    # a live receipt must be presented or settlement is rejected.

    def test_fallback_with_null_receipt(self):
        # Group 1: bare-ID fallback applies to a legacy NULL-receipt row,
        # and legacy mode survives redelivery.
        self.q.enqueue("m1", serial_key="k")
        self.q.dequeue(with_receipt=False)
        r = self.q.ack("m1")  # bare-ID settles a NULL-receipt delivery
        self.assertTrue(r.settled)
        self.assertFalse(self.q.is_processing("m1"))
        # legacy redelivery stays NULL-receipt
        self.q.enqueue("m2", serial_key="k")
        self.q.dequeue(with_receipt=False)
        self.q.retry("m2")  # requeue path
        self.q.dequeue()  # redelivery of the legacy message
        r2 = self.q.ack("m2")  # still settles by bare message_id
        self.assertTrue(r2.settled)

    def test_bare_id_rejected_when_receipt_live(self):
        # Group 2: with a live receipt, bare-ID ack/retry must not settle —
        # the unrestricted fallback reopened the stale-ACK path (#8199).
        self.q.enqueue("m1")
        _, d = self.q.dequeue()  # receipt issued
        r = self.q.ack("m1")  # bare-ID against a live receipt
        self.assertFalse(r.settled)
        self.assertTrue(self.q.is_processing("m1"))
        r2 = self.q.retry("m1")  # bare-ID retry likewise rejected
        self.assertFalse(r2.settled)
        self.assertTrue(self.q.is_processing("m1"))
        r3 = self.q.ack("m1", d)  # matching receipt settles
        self.assertTrue(r3.settled)

    def test_stale_ack_regression_8199(self):
        # Group 3: the #8199 regression — after redelivery, neither the
        # stale receipt nor a bare-ID call may settle; only the current
        # receipt does, and the serial slot is released only then.
        self.q.enqueue("m1", serial_key="k")
        _, d1 = self.q.dequeue()
        self.q.retry("m1", d1)
        _, d2 = self.q.dequeue()
        self.assertFalse(self.q.ack("m1", d1).settled)  # stale receipt
        self.assertFalse(self.q.ack("m1").settled)  # bare-ID vs live receipt
        self.assertTrue(self.q.is_processing("m1"))
        self.assertEqual(self.q.serial_slot_holder("k"), "m1")
        self.assertTrue(self.q.ack("m1", d2).settled)  # current receipt
        self.assertIsNone(self.q.serial_slot_holder("k"))

    def test_serial_slot_not_released_by_stale_ack(self):
        # The #8181 scenario: a stale ACK must not release the serial slot
        # early and let a later message jump the queue.
        self.q.enqueue("m1", serial_key="k")
        _, d1 = self.q.dequeue()
        self.q.retry("m1", d1)
        _, d2 = self.q.dequeue()
        self.q.ack("m1", d1)  # stale ACK
        self.assertEqual(self.q.serial_slot_holder("k"), "m1")  # slot still held
        self.q.ack("m1", d2)  # current ACK
        self.assertIsNone(self.q.serial_slot_holder("k"))  # released only now

    def test_serial_ordering_preserved_under_late_ack_injection(self):
        self.q.enqueue("m1", serial_key="k")
        self.q.enqueue("m2", serial_key="k")
        _, d1 = self.q.dequeue()  # m1, first attempt
        self.q.retry("m1", d1)  # m1 requeued behind m2
        _, d2 = self.q.dequeue()  # m2 delivered next
        _, d1b = self.q.dequeue()  # m1 redelivered with a fresh receipt
        self.q.ack("m1", d1)  # late stale ACK for m1
        # m2 must still be processing; the stale ACK must not have disturbed it
        self.assertTrue(self.q.is_processing("m2"))
        self.q.ack("m1", d1b)
        self.q.ack("m2", d2)
        self.assertEqual(len(self.q.acked), 2)

    def test_work_settlement_not_mutated_by_stale_delivery(self):
        # Work items settle by delivery_id; a stale delivery's settlement
        # attempt must leave the current Work state untouched.
        self.q.enqueue("work-1", serial_key="w")
        _, d1 = self.q.dequeue()
        self.q.retry("work-1", d1)
        _, d2 = self.q.dequeue()
        r1 = self.q.retry("work-1", d1)  # stale retry
        self.assertFalse(r1.settled)
        r2 = self.q.retry("work-1", d2)  # current retry
        self.assertTrue(r2.settled)


if __name__ == "__main__":
    unittest.main()
