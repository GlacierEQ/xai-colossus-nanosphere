from __future__ import annotations
import hashlib, json, secrets, unittest
from pathlib import Path
from src.promotion_authority import (
    PromotionAuthority, verify_bound_grant,
)
ROOT = Path(__file__).resolve().parents[1]
class PromotionAuthTests(unittest.TestCase):
    def test_issue_verify(self):
        a = PromotionAuthority(b"test-secret", ttl_s=60)
        g = a.issue("GlacierEQ/x", "abc", "def", now=1000.0)
        ok, r = a.verify(g, now=1001.0)
        self.assertTrue(ok)
    def test_expired(self):
        a = PromotionAuthority(b"test-secret", ttl_s=10)
        g = a.issue("GlacierEQ/x", "abc", "def", now=1000.0)
        ok, r = a.verify(g, now=2000.0)
        self.assertFalse(ok)
        self.assertEqual(r, "GRANT_EXPIRED")
    def test_repository_records_do_not_claim_historical_promotion(self):
        grant = json.loads((ROOT / "machine" / "promotion_authority.json").read_text())
        state = json.loads((ROOT / "machine" / "excellence-state.json").read_text())
        self.assertEqual(grant["status"], "RETIRED")
        self.assertIs(grant["authoritative"], False)
        self.assertEqual(state["principal_state"], "FUNCTIONAL_CRYSTALLIZATION_CANDIDATE")
        self.assertEqual(state["state"], state["principal_state"])
        self.assertIs(state["gates"]["proof_receipt_bound_to_sha"], False)
        self.assertEqual(state["gates"]["AUTHORITY_BOUND"]["status"], "RETIRED")
        self.assertEqual(
            verify_bound_grant(grant, ROOT / "machine" / "proof_receipt.json"),
            (False, "AUTHORITY_RETIRED"),
        )

    def test_bound_verification_requires_external_authority(self):
        from dataclasses import asdict
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as temp:
            receipt = Path(temp) / "receipt.json"
            receipt.write_text(json.dumps({"source_sha": "source-a"}))
            digest = hashlib.sha256(receipt.read_bytes()).hexdigest()
            key = secrets.token_bytes(32)
            grant = asdict(PromotionAuthority(key).issue("GlacierEQ/test", "source-a", digest))
            self.assertEqual(verify_bound_grant(grant, receipt), (False, "OPERATOR_SECRET_REQUIRED"))
            self.assertEqual(verify_bound_grant(grant, receipt, secret=key), (True, None))
            receipt.write_text(json.dumps({"source_sha": "source-b"}))
            self.assertEqual(verify_bound_grant(grant, receipt, secret=key), (False, "PROOF_DIGEST_MISMATCH"))

if __name__ == "__main__":
    unittest.main()
