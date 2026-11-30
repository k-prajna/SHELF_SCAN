import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

import main
from recommendation_service import load_model


class DatasetRecommendationApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_engine = main.engine
        self.original_session_local = main.SessionLocal
        self.engine = create_engine(
            f"sqlite:///{Path(self.temp_dir.name) / 'shelfscan.db'}",
            connect_args={"check_same_thread": False},
        )
        main.engine = self.engine
        main.SessionLocal = sessionmaker(
            bind=self.engine,
            autoflush=False,
            expire_on_commit=False,
        )
        main.initialize_database()
        self.user_id = str(uuid4())
        self.client = TestClient(main.app)

        model = load_model()
        self.seed_isbn = next(
            isbn for isbn, neighbors in model["neighbors"].items() if neighbors
        )
        self.candidate_isbn = model["neighbors"][self.seed_isbn][0]["isbn"]
        catalog_isbns = [item["isbn"] for item in model["books"][:15]]
        catalog_isbns.extend([self.seed_isbn, self.candidate_isbn])

        with main.SessionLocal() as db:
            user = main.User(
                id=self.user_id,
                full_name="Recommendation Reader",
                email="recommendations@example.com",
                password_hash=main.hash_secret("correct-horse-battery"),
                email_verified=True,
            )
            db.add(user)
            for index, isbn in enumerate(dict.fromkeys(catalog_isbns)):
                db.add(main.Book(
                    id=f"book-{index}",
                    title=f"Book {index}",
                    author="Test Author",
                    genre="Test",
                    isbn=isbn,
                    average_rating=8.0,
                    ratings_count=10,
                ))
            db.commit()
            seed_book = db.scalar(
                select(main.Book).where(main.Book.isbn == self.seed_isbn)
            )
            assert seed_book is not None
            db.add(main.UserLibrary(
                user_id=self.user_id,
                book_id=seed_book.id,
                status="want_to_read",
            ))
            db.commit()

        with main.SessionLocal() as db:
            user = db.get(main.User, self.user_id)
            assert user is not None
            self.headers = {
                "Authorization": f"Bearer {main.create_access_token(user)}",
            }

    def tearDown(self) -> None:
        self.client.close()
        self.engine.dispose()
        main.engine = self.original_engine
        main.SessionLocal = self.original_session_local
        self.temp_dir.cleanup()

    def test_personalized_uses_library_seeds_and_excludes_saved_book(self) -> None:
        response = self.client.get(
            "/api/recommendations/personalized?limit=10",
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertEqual(payload["source"], "item_based")
        self.assertFalse(payload["fallback"])
        recommended_isbns = {book["isbn"] for book in payload["recommendations"]}
        self.assertIn(self.candidate_isbn, recommended_isbns)
        self.assertNotIn(self.seed_isbn, recommended_isbns)
        self.assertTrue(all(book["recommendation_score"] > 0 for book in payload["recommendations"]))

    def test_popular_route_is_authenticated_and_excludes_library_books(self) -> None:
        unauthorized = self.client.get("/api/recommendations/popular")
        self.assertEqual(unauthorized.status_code, 401)

        response = self.client.get(
            "/api/recommendations/popular?limit=10",
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        recommended_isbns = {book["isbn"] for book in payload["recommendations"]}
        self.assertNotIn(self.seed_isbn, recommended_isbns)
        self.assertLessEqual(len(payload["recommendations"]), 10)

    def test_personalized_cold_start_uses_popularity_fallback(self) -> None:
        other_user_id = str(uuid4())
        with main.SessionLocal() as db:
            db.add(main.User(
                id=other_user_id,
                full_name="New Reader",
                email="new-reader@example.com",
                password_hash=main.hash_secret("correct-horse-battery"),
                email_verified=True,
            ))
            db.commit()
            other_user = db.get(main.User, other_user_id)
            assert other_user is not None
            headers = {
                "Authorization": f"Bearer {main.create_access_token(other_user)}",
            }

        response = self.client.get(
            "/api/recommendations/personalized",
            headers=headers,
        )
        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertEqual(payload["source"], "popular")
        self.assertTrue(payload["fallback"])
        self.assertTrue(payload["recommendations"])

    def test_unmatched_catalog_returns_explanatory_empty_fallback(self) -> None:
        with main.SessionLocal() as db:
            db.query(main.Book).update({main.Book.isbn: None})
            db.commit()

        response = self.client.get(
            "/api/recommendations/personalized",
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertEqual(payload["source"], "popular")
        self.assertTrue(payload["fallback"])
        self.assertEqual(payload["recommendations"], [])
        self.assertIn("ISBNs", payload["message"])


if __name__ == "__main__":
    unittest.main()
