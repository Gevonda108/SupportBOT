from database import models


def test_ticket_and_faq_storage_in_sqlite(tmp_path):
    db_path = tmp_path / "test_support.db"
    models.init_db(db_path=str(db_path))

    ticket = models.create_ticket(
        "ticket-1",
        creator_id=101,
        channel_id=202,
        title="Login issue",
        description="Cannot sign in",
        severity="high",
        db_path=str(db_path),
    )

    assert ticket["status"] == "open"
    assert ticket["severity"] == "high"

    updated = models.update_ticket(
        "ticket-1",
        status="archived",
        db_path=str(db_path),
    )
    assert updated["status"] == "archived"

    faq = models.add_faq_entry(
        "Billing",
        "How do I pay?",
        "Use the payment portal",
        db_path=str(db_path),
    )
    assert faq["question"] == "How do I pay?"

    results = models.search_faqs("pay", db_path=str(db_path))
    assert any(item["question"] == "How do I pay?" for item in results)
