"""Prints a summary of what is stored in the local database."""

from sqlalchemy import func, select

from app.db.session import SessionLocal, engine, init_db
from app.models.interview import Answer, InterviewSession, Question
from app.models.user import User


def main() -> None:
    init_db()
    print(f"Database: {engine.url.render_as_string(hide_password=True)}\n")

    with SessionLocal() as db:
        for label, model in [
            ("users", User),
            ("interview_sessions", InterviewSession),
            ("questions", Question),
            ("answers", Answer),
        ]:
            count = db.scalar(select(func.count()).select_from(model))
            print(f"{label:<20} {count} rows")

        print("\nUsers:")
        for user in db.scalars(select(User).order_by(User.id)):
            print(f"  {user.id}: {user.email} ({user.full_name})")


if __name__ == "__main__":
    main()