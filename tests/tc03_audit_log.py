"""
TC-03 — Non-repudiation / Audit Log
Contract: after a successful WebAuthn assertion, fido2-node /mng/action/data must
contain a record with action_type=1 and error="" for the test user.

Requires fido2-node running at http://localhost:3001.
Run manually after a real WebAuthn flow completes.
"""
import asyncio

import httpx
import pytest

FIDO2_URL = "http://localhost:3001"


@pytest.mark.asyncio
@pytest.mark.integration
async def test_audit_record_exists():
    """Verify fido2-node recorded the assertion in its audit log."""
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{FIDO2_URL}/mng/action/data",
            params={"username": "poc_user"},
            timeout=10,
        )
    assert resp.status_code == 200, f"Unexpected status: {resp.status_code}"
    data = resp.json()

    records = data if isinstance(data, list) else data.get("data", [])
    successful = [r for r in records if r.get("action_type") == 1 and r.get("error") == ""]

    assert len(successful) > 0, (
        "TC-03 FAIL: No successful assertion record found in fido2-node audit log."
    )
    print(f"TC-03 PASS: {len(successful)} successful assertion record(s) found.")


if __name__ == "__main__":
    asyncio.run(test_audit_record_exists())
