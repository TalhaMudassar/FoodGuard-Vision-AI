import io
import unittest
from PIL import Image
from fastapi import UploadFile, HTTPException

from app.prediction.utils import read_and_validate_image_upload, MAX_FILE_SIZE
from app.account.utils import (
    check_rate_limit,
    _LOGIN_RATE_BUCKET,
    _RESEND_VERIFICATION_BUCKET,
    SECURE_COOKIES,
    ENVIRONMENT,
    resolve_secure_cookies,
)


class TestStage1Security(unittest.IsolatedAsyncioTestCase):

    def _create_mock_upload_file(self, content: bytes, filename: str = "test.jpg", content_type: str = "image/jpeg"):
        file_obj = io.BytesIO(content)
        upload = UploadFile(file=file_obj, filename=filename, size=len(content), headers={"content-type": content_type})
        return upload

    def _create_valid_image_bytes(self, format_name: str = "JPEG", size=(100, 100)) -> bytes:
        img = Image.new("RGB", size, color=(255, 0, 0))
        buf = io.BytesIO()
        img.save(buf, format=format_name)
        return buf.getvalue()

    async def test_valid_image_upload(self):
        """Valid JPEG image under 10MB passes validation and returns base64 string."""
        raw_image = self._create_valid_image_bytes("JPEG")
        upload = self._create_mock_upload_file(raw_image, "photo.jpg", "image/jpeg")
        
        raw_bytes, base64_url = await read_and_validate_image_upload(upload)
        self.assertEqual(raw_bytes, raw_image)
        self.assertTrue(base64_url.startswith("data:image/jpeg;base64,"))

    async def test_oversized_image_upload_rejected_413(self):
        """Upload exceeding 10MB limit triggers HTTP 413 without loading into memory."""
        # Simulate 11 MB file
        eleven_mb = b"X" * (11 * 1024 * 1024)
        upload = self._create_mock_upload_file(eleven_mb, "large.jpg", "image/jpeg")
        
        with self.assertRaises(HTTPException) as ctx:
            await read_and_validate_image_upload(upload, max_size_bytes=10 * 1024 * 1024)
        self.assertEqual(ctx.exception.status_code, 413)
        self.assertIn("10 MB", ctx.exception.detail)

    async def test_corrupted_or_non_image_payload_rejected_400(self):
        """Non-image binary content disguised with .jpg filename is rejected with 400."""
        fake_payload = b"NOT_A_REAL_IMAGE_HEADER_BYTES_12345"
        upload = self._create_mock_upload_file(fake_payload, "malicious.jpg", "image/jpeg")
        
        with self.assertRaises(HTTPException) as ctx:
            await read_and_validate_image_upload(upload)
        self.assertEqual(ctx.exception.status_code, 400)

    def test_login_rate_limiting(self):
        """Rate limiter permits 5 attempts/minute and blocks the 6th with False."""
        bucket = {}
        test_key = "127.0.0.1:user@example.com"
        
        for i in range(5):
            self.assertTrue(check_rate_limit(bucket, test_key, max_requests=5, window_seconds=60))
            
        # 6th attempt must be blocked
        self.assertFalse(check_rate_limit(bucket, test_key, max_requests=5, window_seconds=60))

    def test_resend_verification_rate_limiting(self):
        """Rate limiter permits 3 resend attempts/minute and blocks the 4th."""
        bucket = {}
        test_key = "127.0.0.1:resend@example.com"
        
        for i in range(3):
            self.assertTrue(check_rate_limit(bucket, test_key, max_requests=3, window_seconds=60))
            
        # 4th attempt must be blocked
        self.assertFalse(check_rate_limit(bucket, test_key, max_requests=3, window_seconds=60))

    def test_secure_cookies_local_dev_runtime_setting(self):
        """Verify local development runtime has ENVIRONMENT=development and SECURE_COOKIES=False."""
        self.assertEqual(ENVIRONMENT, "development")
        self.assertFalse(SECURE_COOKIES)

    def test_secure_cookies_production_default(self):
        """Verify production and unspecified environments default to SECURE_COOKIES=True when setting is omitted."""
        # Unspecified / production environment with no explicit SECURE_COOKIES override
        self.assertTrue(resolve_secure_cookies(env_name="production", secure_setting=None))
        self.assertTrue(resolve_secure_cookies(env_name="", secure_setting=None))
        self.assertTrue(resolve_secure_cookies(env_name="staging", secure_setting=None))

    def test_secure_cookies_development_default_and_override(self):
        """Verify development environment defaults to False and respects explicit overrides."""
        # Development environment defaults to False if omitted
        self.assertFalse(resolve_secure_cookies(env_name="development", secure_setting=None))
        self.assertFalse(resolve_secure_cookies(env_name="local", secure_setting=None))
        
        # Explicit overrides
        self.assertFalse(resolve_secure_cookies(env_name="development", secure_setting=False))
        self.assertFalse(resolve_secure_cookies(env_name="development", secure_setting="false"))
        self.assertTrue(resolve_secure_cookies(env_name="development", secure_setting=True))
        self.assertTrue(resolve_secure_cookies(env_name="development", secure_setting="true"))

    def test_secure_cookies_production_cannot_accidentally_be_insecure(self):
        """Verify production environment always defaults to True when setting is omitted or empty."""
        self.assertTrue(resolve_secure_cookies(env_name="prod", secure_setting=None))
        self.assertTrue(resolve_secure_cookies(env_name="production", secure_setting=None))
        self.assertTrue(resolve_secure_cookies(env_name="custom_cloud", secure_setting=None))


if __name__ == "__main__":
    unittest.main()

