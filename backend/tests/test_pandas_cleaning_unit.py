"""Unit tests for Pandas DataFrame cleaning and missing value handling."""

import pandas as pd

from app.analytics.engine import clean_transactions_df


def test_clean_transactions_handles_nulls_and_bad_amounts():
    raw = pd.DataFrame([
        {"id": "1", "transaction_type": "EXPENSE", "category_name": None, "title": "A", "amount": "120.50", "currency": "USD", "transaction_date": "2026-01-10", "payment_method": None},
        {"id": "2", "transaction_type": None, "category_name": " Food ", "title": "B", "amount": "bad", "currency": "USD", "transaction_date": "2026-01-11", "payment_method": "CASH"},
        {"id": "3", "transaction_type": "income", "category_name": "Salary", "title": "C", "amount": 500, "currency": "USD", "transaction_date": "not-a-date", "payment_method": "bank_transfer"},
    ])
    cleaned = clean_transactions_df(raw)
    assert len(cleaned) == 2
    assert cleaned.iloc[0]["category_name"] == "Other"
    assert cleaned.iloc[0]["transaction_type"] == "expense"
    assert cleaned.iloc[1]["amount"] == 0.0
    assert cleaned.iloc[1]["category_name"] == "Food"
