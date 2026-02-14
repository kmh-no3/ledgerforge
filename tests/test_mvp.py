"""MVP Done criteria tests (SPEC 8)."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_gl_posting(client: AsyncClient):
    """GL転記ができる - Journal entry can be posted with balanced debits/credits."""
    r = await client.post(
        "/journal-entries",
        json={
            "company_code_id": 1,
            "posting_date": "2025-02-14",
            "items": [
                {"gl_account_id": 1, "debit_amount": 10000, "credit_amount": 0},
                {"gl_account_id": 4, "debit_amount": 0, "credit_amount": 10000},
            ],
        },
    )
    assert r.status_code == 200
    data = r.json()
    assert data["document_number"].startswith("SA-2025-")
    assert len(data["items"]) == 2
    assert data["status"] == "POSTED"
    debit_total = sum(it["debit_amount"] for it in data["items"])
    credit_total = sum(it["credit_amount"] for it in data["items"])
    assert debit_total == credit_total == 10000


@pytest.mark.asyncio
async def test_period_closed_blocks_posting(client: AsyncClient):
    """期間クローズで止まる - Posting to closed period is rejected."""
    # Period 1 of 2025 is seeded as CLOSED in conftest
    r = await client.post(
        "/journal-entries",
        json={
            "company_code_id": 1,
            "posting_date": "2025-01-15",
            "items": [
                {"gl_account_id": 1, "debit_amount": 100, "credit_amount": 0},
                {"gl_account_id": 4, "debit_amount": 0, "credit_amount": 100},
            ],
        },
    )
    assert r.status_code == 400
    assert "closed" in r.json()["detail"].lower()


@pytest.mark.asyncio
async def test_numbering_increments(client: AsyncClient):
    """採番が動く - Document numbers increment for same year/type."""
    r1 = await client.post(
        "/journal-entries",
        json={
            "company_code_id": 1,
            "posting_date": "2025-02-14",
            "items": [
                {"gl_account_id": 1, "debit_amount": 1, "credit_amount": 0},
                {"gl_account_id": 4, "debit_amount": 0, "credit_amount": 1},
            ],
        },
    )
    r2 = await client.post(
        "/journal-entries",
        json={
            "company_code_id": 1,
            "posting_date": "2025-02-14",
            "items": [
                {"gl_account_id": 1, "debit_amount": 2, "credit_amount": 0},
                {"gl_account_id": 4, "debit_amount": 0, "credit_amount": 2},
            ],
        },
    )
    assert r1.status_code == 200
    assert r2.status_code == 200
    n1 = r1.json()["document_number"]
    n2 = r2.json()["document_number"]
    seq1 = int(n1.split("-")[-1])
    seq2 = int(n2.split("-")[-1])
    assert seq2 == seq1 + 1


@pytest.mark.asyncio
async def test_reversal_creates_new_doc_with_ref(client: AsyncClient):
    """取消が元伝票参照付きで生成される - Reversal creates new document with reversal_of_id."""
    # First post an entry
    r_post = await client.post(
        "/journal-entries",
        json={
            "company_code_id": 1,
            "posting_date": "2025-02-14",
            "items": [
                {"gl_account_id": 1, "debit_amount": 5000, "credit_amount": 0},
                {"gl_account_id": 4, "debit_amount": 0, "credit_amount": 5000},
            ],
        },
    )
    assert r_post.status_code == 200
    orig_id = r_post.json()["id"]

    r_rev = await client.post(
        f"/journal-entries/{orig_id}/reverse",
        json={"posting_date": "2025-02-14"},
    )
    assert r_rev.status_code == 200
    rev_data = r_rev.json()
    assert rev_data["reversal_of_id"] == orig_id
    assert rev_data["id"] != orig_id
    # Debits and credits should be swapped
    items = rev_data["items"]
    assert any(it["debit_amount"] == 5000 and it["credit_amount"] == 0 for it in items)
    assert any(it["debit_amount"] == 0 and it["credit_amount"] == 5000 for it in items)


@pytest.mark.asyncio
async def test_trial_balance_and_gl_balance(client: AsyncClient):
    """試算表/残高照会が取れる - Trial balance and GL balance reports work."""
    # Post a few entries first
    await client.post(
        "/journal-entries",
        json={
            "company_code_id": 1,
            "posting_date": "2025-02-14",
            "items": [
                {"gl_account_id": 1, "debit_amount": 3000, "credit_amount": 0},
                {"gl_account_id": 5, "debit_amount": 0, "credit_amount": 3000},
            ],
        },
    )

    r_tb = await client.get(
        "/reports/trial-balance",
        params={"company_code_id": 1, "fiscal_year": 2025, "period_number": 2},
    )
    assert r_tb.status_code == 200
    tb = r_tb.json()
    assert "rows" in tb
    total_debit = sum(row["debit_total"] for row in tb["rows"])
    total_credit = sum(row["credit_total"] for row in tb["rows"])
    assert abs(total_debit - total_credit) < 0.01

    r_gl = await client.get(
        "/reports/gl-balance",
        params={
            "company_code_id": 1,
            "account": 1,
            "fiscal_year": 2025,
            "period_number": 2,
        },
    )
    assert r_gl.status_code == 200
    gl = r_gl.json()
    assert "debit_total" in gl
    assert "credit_total" in gl
    assert "balance" in gl


@pytest.mark.asyncio
async def test_debit_credit_mismatch_rejected(client: AsyncClient):
    """貸借不一致は拒否 - Unbalanced entries are rejected."""
    r = await client.post(
        "/journal-entries",
        json={
            "company_code_id": 1,
            "posting_date": "2025-02-14",
            "items": [
                {"gl_account_id": 1, "debit_amount": 10000, "credit_amount": 0},
                {"gl_account_id": 4, "debit_amount": 0, "credit_amount": 5000},
            ],
        },
    )
    assert r.status_code == 400
    assert "mismatch" in r.json()["detail"].lower()
