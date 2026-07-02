from datetime import datetime
from database.db import get_connection, init_db

init_db()


def load_tickets(db_path=None):
    """Load all tickets from SQLite."""
    conn = get_connection(db_path)
    rows = conn.execute(
        "SELECT ticket_number, creator_id, channel_id, title, description, severity, status, claimed_by, created_at FROM tickets ORDER BY created_at"
    ).fetchall()
    conn.close()
    return {
        row["ticket_number"]: {
            "ticket_number": row["ticket_number"],
            "creator_id": row["creator_id"],
            "channel_id": row["channel_id"],
            "title": row["title"],
            "description": row["description"],
            "severity": row["severity"],
            "status": row["status"],
            "claimed_by": row["claimed_by"],
            "created_at": row["created_at"],
        }
        for row in rows
    }


def create_ticket(ticket_number, creator_id, channel_id, title, description, severity="low", db_path=None):
    """Create a new ticket."""
    conn = get_connection(db_path)
    conn.execute(
        """
        INSERT INTO tickets (ticket_number, creator_id, channel_id, title, description, severity, status, claimed_by, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (ticket_number, creator_id, channel_id, title, description, severity, "open", None, datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()
    return get_ticket(ticket_number, db_path=db_path)


def get_ticket(ticket_number, db_path=None):
    """Get a ticket by number."""
    conn = get_connection(db_path)
    row = conn.execute(
        "SELECT ticket_number, creator_id, channel_id, title, description, severity, status, claimed_by, created_at FROM tickets WHERE ticket_number = ?",
        (ticket_number,),
    ).fetchone()
    conn.close()
    if not row:
        return None
    return {
        "ticket_number": row["ticket_number"],
        "creator_id": row["creator_id"],
        "channel_id": row["channel_id"],
        "title": row["title"],
        "description": row["description"],
        "severity": row["severity"],
        "status": row["status"],
        "claimed_by": row["claimed_by"],
        "created_at": row["created_at"],
    }


def update_ticket(ticket_number, db_path=None, **kwargs):
    """Update a ticket."""
    conn = get_connection(db_path)
    if not get_ticket(ticket_number, db_path=db_path):
        conn.close()
        return None

    fields = []
    values = []
    for key, value in kwargs.items():
        fields.append(f"{key} = ?")
        values.append(value)
    values.append(ticket_number)

    conn.execute(f"UPDATE tickets SET {', '.join(fields)} WHERE ticket_number = ?", values)
    conn.commit()
    conn.close()
    return get_ticket(ticket_number, db_path=db_path)


def load_faqs(db_path=None):
    """Load all FAQs from SQLite."""
    conn = get_connection(db_path)
    rows = conn.execute("SELECT id, category, question, answer, created_at FROM faqs ORDER BY category, question").fetchall()
    conn.close()
    grouped = {}
    for row in rows:
        grouped.setdefault(row["category"], []).append({
            "id": row["id"],
            "question": row["question"],
            "answer": row["answer"],
            "created_at": row["created_at"],
        })
    return grouped


def add_faq_entry(category, question, answer, db_path=None):
    """Add a FAQ entry from a ticket or moderator action."""
    conn = get_connection(db_path)
    conn.execute(
        "INSERT INTO faqs (category, question, answer, created_at) VALUES (?, ?, ?, ?)",
        (category, question, answer, datetime.now().isoformat()),
    )
    conn.commit()
    faq_id = conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
    conn.close()
    return {"id": faq_id, "category": category, "question": question, "answer": answer}


def search_faqs(query, db_path=None):
    """Search FAQ entries by question or answer."""
    conn = get_connection(db_path)
    rows = conn.execute(
        "SELECT id, category, question, answer, created_at FROM faqs WHERE question LIKE ? OR answer LIKE ? ORDER BY category, question",
        (f"%{query}%", f"%{query}%"),
    ).fetchall()
    conn.close()
    return [
        {
            "id": row["id"],
            "category": row["category"],
            "question": row["question"],
            "answer": row["answer"],
            "created_at": row["created_at"],
        }
        for row in rows
    ]
