import json
import sys
import tempfile
import types
import unittest
from unittest.mock import MagicMock, patch

from flask import Flask

from app.services.ai_quota import reserve_gemini_call
from app.services.gemini import generate_text
from app.services.notifications import send_email
from app.services.resume_storage import load_resume, save_resume


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.config.update(GEMINI_API_KEY="test-key", GEMINI_MODEL="gemini-test")

    def test_gemini_uses_backend_key_and_extracts_generated_text(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps({
            "candidates": [{"content": {"parts": [{"text": "Useful guidance"}]}}]
        }).encode()
        with self.app.app_context(), patch("app.services.gemini.urlopen", return_value=response) as open_url:
            result = generate_text("prompt", "system")
        self.assertEqual(result, "Useful guidance")
        req = open_url.call_args.args[0]
        self.assertEqual(req.get_header("X-goog-api-key"), "test-key")

    def test_gemini_is_skipped_without_a_key(self):
        self.app.config["GEMINI_API_KEY"] = ""
        with self.app.app_context(), patch("app.services.gemini.urlopen") as open_url:
            self.assertIsNone(generate_text("prompt", "system"))
        open_url.assert_not_called()

    def test_local_resume_storage_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            self.app.config.update(UPLOAD_FOLDER=folder, CLOUDINARY_CLOUD_NAME="", CLOUDINARY_API_KEY="", CLOUDINARY_API_SECRET="")
            payload = b"%PDF-sample"
            with self.app.app_context():
                metadata = save_resume(payload, "resume.pdf", "student-random.pdf")
                self.assertEqual(metadata["storage_provider"], "local")
                self.assertEqual(load_resume(metadata), payload)

    def test_email_delivery_stays_optional_without_smtp_credentials(self):
        with self.app.app_context():
            self.assertFalse(send_email("student@example.edu", "Update", "Message"))

    def test_ai_quota_initializes_one_daily_user_counter(self):
        class Usage:
            def __init__(self): self.inserted = []
            def find_one_and_update(self, *args, **kwargs): return None
            def insert_one(self, document): self.inserted.append(document)
        class Database: pass
        db = Database(); db.ai_usage = Usage()
        self.assertTrue(reserve_gemini_call(db, "student-id"))
        self.assertEqual(db.ai_usage.inserted[0]["count"], 1)

    def test_cloudinary_upload_uses_authenticated_raw_asset(self):
        cloudinary = types.ModuleType("cloudinary")
        cloudinary.config = MagicMock()
        uploader = types.ModuleType("cloudinary.uploader")
        uploader.upload = MagicMock(return_value={"public_id": "resumes/private.pdf"})
        cloudinary.uploader = uploader
        modules = {"cloudinary": cloudinary, "cloudinary.uploader": uploader}
        self.app.config.update(CLOUDINARY_CLOUD_NAME="cloud", CLOUDINARY_API_KEY="key", CLOUDINARY_API_SECRET="secret")
        with self.app.app_context(), patch.dict(sys.modules, modules):
            metadata = save_resume(b"%PDF-content", "resume.pdf", "student-private.pdf")
        self.assertEqual(metadata, {"storage_provider": "cloudinary", "public_id": "resumes/private.pdf"})
        self.assertEqual(uploader.upload.call_args.kwargs["type"], "authenticated")

    def test_cloudinary_download_generates_a_temporary_private_url(self):
        cloudinary = types.ModuleType("cloudinary")
        cloudinary.config = MagicMock()
        utils = types.ModuleType("cloudinary.utils")
        utils.private_download_url = MagicMock(return_value="https://cloudinary.example/signed")
        self.app.config.update(CLOUDINARY_CLOUD_NAME="cloud", CLOUDINARY_API_KEY="key", CLOUDINARY_API_SECRET="secret", MAX_UPLOAD_MB=5)
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b"%PDF-private-content"
        with self.app.app_context(), patch.dict(sys.modules, {"cloudinary": cloudinary, "cloudinary.utils": utils}), patch("app.services.resume_storage.urlopen", return_value=response):
            payload = load_resume({"storage_provider": "cloudinary", "public_id": "resumes/student.pdf"})
        self.assertEqual(payload, b"%PDF-private-content")
        self.assertIsNone(utils.private_download_url.call_args.args[1])


if __name__ == "__main__":
    unittest.main()
