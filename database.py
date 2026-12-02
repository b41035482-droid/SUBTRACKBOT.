
from supabase import create_client, Client
from config import SUPABASE_URL, SUPABASE_KEY

_db: Client | None = None


def get_db() -> Client:
    """Create database connection once."""

    global _db

    if _db is None:
        if not SUPABASE_URL or not SUPABASE_KEY:
            raise ValueError("Supabase credentials are missing")

        _db = create_client(
            SUPABASE_URL,
            SUPABASE_KEY
        )

    return _db


def register_user(user):
    """Insert or update Telegram user."""

    db = get_db()

    data = {
        "id": user.id,
        "username": user.username,
        "full_name": user.full_name
    }

    return (
        db.table("users")
        .upsert(data)
        .execute()
    )


def get_active_plans():
    """Return available subscription plans."""

    db = get_db()

    response = (
        db.table("plans")
        .select("*")
        .eq("is_active", True)
        .order("price")
        .execute()
    )

    return response.data or []


def get_user_subscription(user_id):
    """Get latest subscription."""

    db = get_db()

    response = (
        db.table("subscriptions")
        .select("*")
        .eq("user_id", user_id)
        .eq("status", "active")
        .order("expires_at", desc=True)
        .limit(1)
        .execute()
    )

    return response.data[0] if response.data else None


def get_plan(plan_id):
    """Get one active plan."""

    db = get_db()

    response = (
        db.table("plans")
        .select("*")
        .eq("id", plan_id)
        .eq("is_active", True)
        .limit(1)
        .execute()
    )

    return response.data[0] if response.data else None
