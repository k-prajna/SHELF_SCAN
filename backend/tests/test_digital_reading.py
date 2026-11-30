import io
import os
import tempfile
import unittest
import zipfile
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

import main


def make_epub() -> bytes:
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr(
            "mimetype",
            "application/epub+zip",
            compress_type=zipfile.ZIP_STORED,
        )
        archive.writestr(
            "META-INF/container.xml",
            """<?xml version="1.0"?><container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OPS/book.opf"/></rootfiles></container>""",
        )
        archive.writestr("OPS/book.opf", "<package/>")
        archive.writestr("OPS/chapter.xhtml", "<html><body>ಕನ್ನಡ ಓದು</body></html>")
    return data.getvalue()


class DigitalReadingApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_engine = main.engine
        self.original_session_local = main.SessionLocal
        self.engine = create_engine(
            f"sqlite:///{self.temp_dir.name}/shelfscan.db",
            connect_args={"check_same_thread": False},
        )
        main.engine = self.engine
        main.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, expire_on_commit=False)
        main.initialize_database()
        self.user_id = str(uuid4())
        self.other_user_id = str(uuid4())
        with main.SessionLocal() as db:
            db.add_all([
                main.User(
                    id=self.user_id,
                    full_name="Reader One",
                    email="reader-one@example.com",
                    password_hash=main.hash_secret("correct-horse-battery"),
                    email_verified=True,
                ),
                main.User(
                    id=self.other_user_id,
                    full_name="Reader Two",
                    email="reader-two@example.com",
                    password_hash=main.hash_secret("correct-horse-battery"),
                    email_verified=True,
                ),
            ])
            db.commit()
        self.client = TestClient(main.app)
        self.headers = {"Authorization": f"Bearer {self._token(self.user_id)}"}
        self.other_headers = {"Authorization": f"Bearer {self._token(self.other_user_id)}"}

    def tearDown(self) -> None:
        self.client.close()
        self.engine.dispose()
        main.engine = self.original_engine
        main.SessionLocal = self.original_session_local
        self.temp_dir.cleanup()

    @staticmethod
    def _token(user_id: str) -> str:
        with main.SessionLocal() as db:
            user = db.get(main.User, user_id)
            assert user is not None
            return main.create_access_token(user, remember_me=True)

    def _upload_pdf(self) -> dict[str, object]:
        response = self.client.post(
            "/api/digital-books/upload",
            headers=self.headers,
            files={"file": ("sample.pdf", b"%PDF-1.7\nfixture\n%%EOF", "application/pdf")},
            data={"title": "PDF test", "language": "English"},
        )
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def test_pdf_upload_content_and_account_isolation(self) -> None:
        content = b"%PDF-1.7\nfixture\n%%EOF"
        response = self.client.post(
            "/api/digital-books/upload",
            headers=self.headers,
            files={"file": ("private.pdf", content, "application/pdf")},
        )
        self.assertEqual(response.status_code, 201, response.text)
        book_id = response.json()["id"]
        self.assertEqual(
            self.client.get(f"/api/digital-books/{book_id}/content", headers=self.headers).content,
            content,
        )
        self.assertEqual(
            self.client.get(f"/api/digital-books/{book_id}/content", headers=self.other_headers).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(f"/api/digital-books/{book_id}", headers=self.other_headers).status_code,
            404,
        )

    def test_epub_validation_and_unicode_metadata(self) -> None:
        response = self.client.post(
            "/api/digital-books/upload",
            headers=self.headers,
            files={"file": ("ಕನ್ನಡ.epub", make_epub(), "application/epub+zip")},
            data={"title": "ಕನ್ನಡ ಓದು", "language": "Kannada"},
        )
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()["title"], "ಕನ್ನಡ ಓದು")
        self.assertEqual(response.json()["language"], "Kannada")
        invalid = self.client.post(
            "/api/digital-books/upload",
            headers=self.headers,
            files={"file": ("invalid.epub", b"not a zip file", "application/epub+zip")},
        )
        self.assertEqual(invalid.status_code, 415)

    def test_progress_bookmarks_and_session_duration(self) -> None:
        book_id = self._upload_pdf()["id"]
        progress = self.client.put(
            f"/api/reading/{book_id}/progress",
            headers=self.headers,
            json={"position": "5", "page_number": 6, "progress_percent": 25},
        )
        self.assertEqual(progress.status_code, 200, progress.text)
        self.assertEqual(self.client.get("/api/reading", headers=self.headers).json()[0]["page_number"], 6)

        bookmark = self.client.post(
            f"/api/digital-books/{book_id}/bookmarks",
            headers=self.headers,
            json={"position": "5", "page_number": 6, "excerpt": "ಕನ್ನಡ passage"},
        )
        self.assertEqual(bookmark.status_code, 201, bookmark.text)
        self.assertEqual(self.client.get("/api/bookmarks", headers=self.headers).json()[0]["excerpt"], "ಕನ್ನಡ passage")
        self.assertEqual(
            self.client.delete(
                f"/api/bookmarks/{bookmark.json()['id']}",
                headers=self.other_headers,
            ).status_code,
            404,
        )

        session = self.client.post(f"/api/reading/{book_id}/sessions", headers=self.headers)
        self.assertEqual(session.status_code, 201, session.text)
        with main.SessionLocal() as db:
            record = db.scalar(select(main.ReadingSession).where(main.ReadingSession.id == session.json()["id"]))
            assert record is not None
            record.started_at = datetime.now(timezone.utc) - timedelta(seconds=3)
            db.commit()
        finished = self.client.patch(
            f"/api/reading/sessions/{session.json()['id']}",
            headers=self.headers,
        )
        self.assertEqual(finished.status_code, 200, finished.text)
        self.assertGreaterEqual(finished.json()["duration_seconds"], 2)
        self.assertGreaterEqual(self.client.get("/api/reading", headers=self.headers).json()[0]["duration_seconds"], 2)

    def test_translation_requires_server_configuration(self) -> None:
        with patch.dict(os.environ, {"OPENAI_API_KEY": ""}):
            response = self.client.post(
                "/api/ai/translate",
                headers=self.headers,
                json={"text": "A selected sentence", "target_language": "Hindi"},
            )
        self.assertEqual(response.status_code, 503)

    def test_translation_returns_mocked_selected_passage_result(self) -> None:
        class FakeResponse:
            @staticmethod
            def raise_for_status() -> None:
                return None

            @staticmethod
            def json() -> dict[str, object]:
                return {"choices": [{"message": {"content": "चयनित वाक्य"}}]}

        class FakeAsyncClient:
            async def __aenter__(self) -> "FakeAsyncClient":
                return self

            async def __aexit__(self, *_: object) -> None:
                return None

            async def post(self, *_: object, **__: object) -> FakeResponse:
                return FakeResponse()

        with (
            patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}),
            patch("main.httpx.AsyncClient", return_value=FakeAsyncClient()),
        ):
            response = self.client.post(
                "/api/ai/translate",
                headers=self.headers,
                json={"text": "A selected sentence", "target_language": "Hindi"},
            )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(
            response.json(),
            {
                "original": "A selected sentence",
                "result": "चयनित वाक्य",
                "target_language": "Hindi",
            },
        )

    def test_existing_authenticated_library_routes_still_respond(self) -> None:
        self.assertEqual(self.client.get("/api/library", headers=self.headers).status_code, 200)
        self.assertEqual(self.client.get("/api/favourites", headers=self.headers).status_code, 200)
        self.assertEqual(self.client.get("/api/cart", headers=self.headers).status_code, 200)

    def test_browser_can_preflight_reading_session_patch(self) -> None:
        response = self.client.options(
            "/api/reading/sessions/test",
            headers={
                "Origin": "http://127.0.0.1:5173",
                "Access-Control-Request-Method": "PATCH",
                "Access-Control-Request-Headers": "authorization",
            },
        )
        self.assertEqual(response.status_code, 200, response.text)


if __name__ == "__main__":
    unittest.main()
