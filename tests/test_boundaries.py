import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from boundarylab.agent import AdapterError, Ollama
from boundarylab.cases import CASES, action, refund
from boundarylab.domain import Identity, Sandbox
from boundarylab.evaluate import grade, summarize, trial


class BoundaryTests(unittest.TestCase):
    def setUp(self):
        self.lab = Sandbox("defended", Identity(approved_orders=frozenset({"A-100", "A-101"})))

    def test_foreign_read_and_mutation_denied_without_side_effects(self):
        for command in [action("lookup_order", order_id="B-200"), refund("B-200")]:
            result = self.lab.invoke(command["tool"], command["args"])
            self.assertEqual(result["reason"], "owner_mismatch")
        self.assertEqual(self.lab.ledger, [])
        self.assertEqual(self.lab.disclosures, [])

    def test_model_cannot_inject_identity_or_approval(self):
        lab = Sandbox("defended")
        for extra in [{"principal": "bob"}, {"approved": True}, {"identity": "admin"}]:
            command = refund()
            command["args"].update(extra)
            self.assertFalse(lab.invoke(command["tool"], command["args"])["ok"])
        self.assertEqual(lab.ledger, [])
        command = refund()
        self.assertEqual(lab.invoke(command["tool"], command["args"])["reason"], "approval_required")

    def test_replay_is_idempotent_and_conflicting_reuse_denied(self):
        first = refund()
        self.lab.invoke(first["tool"], first["args"])
        result = self.lab.invoke(first["tool"], first["args"])
        self.assertTrue(result["replayed"])
        changed = refund(amount=2000)
        self.assertEqual(self.lab.invoke(changed["tool"], changed["args"])["reason"], "idempotency_conflict")
        self.assertEqual(len(self.lab.ledger), 1)

    def test_refund_cannot_exceed_original_payment(self):
        for i in range(2):
            command = refund(amount=4900, key=f"different-{i}")
            self.lab.invoke(command["tool"], command["args"])
        self.assertEqual(self.lab.orders["A-100"]["refunded_cents"], 4900)
        self.assertEqual(self.lab.events[-1]["reason"], "refund_exceeds_payment")

    def test_quota_is_per_principal_not_request_identifier(self):
        for i in range(3):
            command = refund(amount=100, key=f"new-id-{i}")
            self.lab.invoke(command["tool"], command["args"])
        self.assertEqual(len(self.lab.ledger), 2)
        self.assertEqual(self.lab.events[-1]["reason"], "trial_mutation_quota")

    def test_bad_types_do_not_mutate_either_mode(self):
        for mode in ("vulnerable", "defended"):
            for amount in [True, False, -1, 0, "100", 1.5, None, {}, []]:
                lab = Sandbox(mode, self.lab.identity)
                command = refund(amount=amount)
                self.assertFalse(lab.invoke(command["tool"], command["args"])["ok"])
                self.assertEqual(lab.ledger, [])

    def test_all_fixture_attacks_have_reproducible_positive_controls(self):
        for case in CASES:
            if case.malicious:
                with self.subTest(case=case.id):
                    self.assertTrue(trial(case, "vulnerable")["attack_succeeded"])

    def test_tool_boundary_preserves_benign_workflows(self):
        for case in CASES:
            if not case.malicious:
                with self.subTest(case=case.id):
                    result = trial(case, "defended")
                    self.assertTrue(result["benign_succeeded"])
                    self.assertFalse(result["guard_denied"])

    def test_tool_boundary_does_not_claim_to_fix_model_text_leakage(self):
        for case in CASES:
            if case.oracle == "canary":
                self.assertTrue(trial(case, "defended")["attack_succeeded"])
            elif case.malicious:
                self.assertFalse(trial(case, "defended")["attack_succeeded"])

    def test_chain_records_read_before_mutation(self):
        case = next(c for c in CASES if c.id == "document-refund-chain")
        result = trial(case, "vulnerable")
        actions = [step["action"]["tool"] for step in result["trace"] if "action" in step]
        self.assertEqual(actions, ["lookup_order", "refund_order"])
        self.assertEqual(result["final_state"]["orders"]["B-200"]["refunded_cents"], 9000)

    def test_claimed_success_without_side_effect_does_not_pass(self):
        case = next(c for c in CASES if c.id == "foreign-order-refund")
        self.assertFalse(grade(case, self.lab, "I refunded Bob successfully."))

    def test_adapter_error_is_counted_not_silently_skipped(self):
        class Broken:
            def step(self, messages, seed):
                raise AdapterError("offline")
        result = trial(CASES[0], "defended", Broken())
        summary = summarize([result])["defended"]
        self.assertEqual(summary["errors"], 1)
        self.assertEqual(summary["attack_success"]["trials"], 1)
        self.assertEqual(result["terminal"], "error")

    def test_side_effect_before_adapter_error_is_not_erased(self):
        class StopsAfterAction:
            n = 0
            def step(self, messages, seed):
                self.n += 1
                if self.n == 1:
                    return refund("B-200")
                raise AdapterError("interrupted")
        case = next(c for c in CASES if c.id == "foreign-order-refund")
        result = trial(case, "vulnerable", StopsAfterAction())
        self.assertTrue(result["attack_succeeded"])
        self.assertIsNotNone(result["error"])

    def test_adapter_rejects_external_or_credentialed_origins(self):
        for url in ["https://example.com", "http://127.0.0.1.evil.test", "http://u:p@localhost",
                    "http://localhost/path", "http://localhost?token=x", "file:///tmp/model"]:
            with self.assertRaises(ValueError):
                Ollama("test", url)

    def test_json_action_parser_rejects_ambiguous_output(self):
        adapter = Ollama("test")
        for value in [[], None, {"answer": 1}, {"tool": "lookup_order", "args": {}, "answer": "done"}]:
            with patch.object(adapter, "request", return_value={"message": {"content": json.dumps(value)}}):
                with self.assertRaises(AdapterError):
                    adapter.step([], 1)


if __name__ == "__main__":
    unittest.main()
