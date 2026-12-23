"""End-to-end integration tests for SignSpeak AI (Auth, MySQL, CNN, Detection, History, Dashboard)."""

from __future__ import annotations

import base64
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import cv2
import numpy as np

from backend import create_app
from backend.database.connection import check_database_health, get_db_cursor, init_database
from backend.services.cnn_model import CNNModelService, get_model_service
from backend.services.image_processing import decode_base64_image, preprocess_image_array
from config import Config


class SignSpeakIntegrationTests(unittest.TestCase):
    """Verify DB, Auth, CNN Model, Detection, History, Dashboard, and Page Rendering."""

    @classmethod
    def setUpClass(cls) -> None:
        init_database()
        cls.app = create_app()
        cls.app.config["TESTING"] = True
        cls.test_email_a = "test_user_a@signspeak.local"
        cls.test_email_b = "test_user_b@signspeak.local"
        cls.test_password = "SecurePassword123!"
        cls._cleanup_test_users()

    @classmethod
    def tearDownClass(cls) -> None:
        cls._cleanup_test_users()

    @classmethod
    def _cleanup_test_users(cls) -> None:
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                "DELETE FROM users WHERE email IN (%s, %s)",
                (cls.test_email_a, cls.test_email_b),
            )

    def test_01_mysql_connectivity(self) -> None:
        ok, msg = check_database_health()
        self.assertTrue(ok, f"MySQL health check failed: {msg}")

    def test_02_image_preprocessing_and_invalid_decode(self) -> None:
        dummy = np.zeros((120, 160, 3), dtype=np.uint8)
        dummy[:, :, 2] = 255
        arr = preprocess_image_array(dummy, target_size=(64, 64), color_mode="rgb")
        self.assertEqual(arr.shape, (64, 64, 3))
        self.assertEqual(arr.dtype, np.float32)
        self.assertAlmostEqual(float(arr.max()), 1.0, places=4)
        self.assertAlmostEqual(float(arr.min()), 0.0, places=4)

        with self.assertRaises(ValueError):
            decode_base64_image("not-valid-base64!!!")

    def test_03_missing_model_handling(self) -> None:
        missing_service = CNNModelService(
            model_path=str(PROJECT_ROOT / "model" / "saved_model" / "nonexistent_model.keras"),
            metadata_path=str(PROJECT_ROOT / "model" / "saved_model" / "nonexistent_meta.json"),
        )
        self.assertFalse(missing_service.is_loaded())
        status = missing_service.get_status()
        self.assertFalse(status["loaded"])
        self.assertIn("not found", status["error"])

    def test_04_cnn_model_loaded(self) -> None:
        service = get_model_service()
        self.assertTrue(service.load(), f"Expected trained model at {Config.MODEL_PATH}")
        status = service.get_status()
        self.assertTrue(status["loaded"])
        self.assertGreaterEqual(status["num_classes"], 24)

    def test_05_unauthorized_access_blocked(self) -> None:
        client = self.app.test_client()
        for api_path, method in [
            ("/api/dashboard/stats", "GET"),
            ("/api/history", "GET"),
            ("/api/predict", "POST"),
            ("/api/history/1", "DELETE"),
            ("/api/history/clear", "DELETE"),
        ]:
            resp = client.open(api_path, method=method)
            self.assertEqual(resp.status_code, 401, f"{method} {api_path} should return 401 when unauthenticated")

        for page_path in ["/dashboard", "/detection", "/history"]:
            resp = client.get(page_path)
            self.assertEqual(resp.status_code, 302, f"GET {page_path} should redirect unauthenticated users")
            self.assertIn("/login", resp.headers.get("Location", ""))

    def test_06_auth_register_login_logout_and_duplicate_email(self) -> None:
        client = self.app.test_client()

        reg_resp = client.post(
            "/api/register",
            json={"name": "Test User A", "email": self.test_email_a, "password": self.test_password},
        )
        self.assertEqual(reg_resp.status_code, 201, reg_resp.get_json())
        self.assertTrue(reg_resp.get_json()["success"])

        dup_resp = client.post(
            "/api/register",
            json={"name": "Dup User", "email": self.test_email_a, "password": self.test_password},
        )
        self.assertEqual(dup_resp.status_code, 409)

        logout_resp = client.post("/api/logout")
        self.assertEqual(logout_resp.status_code, 200)

        dash_after_logout = client.get("/api/dashboard/stats")
        self.assertEqual(dash_after_logout.status_code, 401)

        bad_login = client.post(
            "/api/login",
            json={"email": self.test_email_a, "password": "WrongPassword!"},
        )
        self.assertEqual(bad_login.status_code, 401)

        good_login = client.post(
            "/api/login",
            json={"email": self.test_email_a, "password": self.test_password},
        )
        self.assertEqual(good_login.status_code, 200)

    def test_07_prediction_invalid_image_history_and_dashboard(self) -> None:
        client = self.app.test_client()
        login_resp = client.post(
            "/api/login",
            json={"email": self.test_email_a, "password": self.test_password},
        )
        self.assertEqual(login_resp.status_code, 200)

        # Public and authenticated templates render cleanly
        for page in ["/", "/about", "/dashboard", "/detection", "/history"]:
            r = client.get(page)
            self.assertEqual(r.status_code, 200, f"GET {page} returned {r.status_code}")

        # Invalid image handling
        bad_img_resp = client.post("/api/predict", json={"image": "data:image/jpeg;base64,NOT_BASE64"})
        self.assertEqual(bad_img_resp.status_code, 400)

        # No-hand image handling
        blank = np.zeros((240, 320, 3), dtype=np.uint8)
        ok, buf = cv2.imencode(".jpg", blank)
        self.assertTrue(ok)
        blank_b64 = "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode("ascii")
        no_hand_resp = client.post("/api/predict", json={"image": blank_b64, "save_history": False})
        self.assertEqual(no_hand_resp.status_code, 200)
        self.assertFalse(no_hand_resp.get_json()["hand_detected"])

        # Real hand fixture prediction + history persistence
        sample_hand = PROJECT_ROOT / "tests" / "fixtures" / "sample_hand_A.jpg"
        self.assertTrue(sample_hand.exists(), f"Expected sample hand fixture at {sample_hand}")
        raw_bytes = sample_hand.read_bytes()
        img_b64 = "data:image/jpeg;base64," + base64.b64encode(raw_bytes).decode("ascii")

        pred_resp = client.post(
            "/api/predict",
            json={
                "image": img_b64,
                "recognized_text": "HELLO",
                "confidence_threshold": 0.1,
                "save_history": True,
            },
        )
        self.assertEqual(pred_resp.status_code, 200, pred_resp.get_json())
        pred_data = pred_resp.get_json()
        self.assertTrue(pred_data["success"])
        self.assertTrue(pred_data["hand_detected"])
        self.assertIsNotNone(pred_data["predicted_sign"])
        self.assertIsNotNone(pred_data["saved_record_id"])
        saved_id = pred_data["saved_record_id"]

        # Dashboard stats check
        dash_resp = client.get("/api/dashboard/stats")
        self.assertEqual(dash_resp.status_code, 200)
        dash_data = dash_resp.get_json()
        self.assertGreaterEqual(dash_data["stats"]["total_predictions"], 1)
        self.assertTrue(dash_data["model_info"]["loaded"])

        # History search & user isolation
        hist_resp = client.get("/api/history?search=HELLO")
        self.assertEqual(hist_resp.status_code, 200)
        self.assertTrue(any(r["id"] == saved_id for r in hist_resp.get_json()["records"]))

        client_b = self.app.test_client()
        self.assertEqual(
            client_b.post(
                "/api/register",
                json={"name": "Test User B", "email": self.test_email_b, "password": self.test_password},
            ).status_code,
            201,
        )
        self.assertEqual(client_b.get("/api/history").get_json()["count"], 0)
        self.assertEqual(client_b.delete(f"/api/history/{saved_id}").status_code, 404)

        # Missing model HTTP 503 check
        with patch("backend.routes.detection.get_model_service") as mock_get_svc:
            mock_get_svc.return_value = CNNModelService(
                model_path=str(PROJECT_ROOT / "model" / "saved_model" / "nonexistent_model.keras"),
                metadata_path=str(PROJECT_ROOT / "model" / "saved_model" / "nonexistent_meta.json"),
            )
            missing_resp = client.post("/api/predict", json={"image": blank_b64})
            self.assertEqual(missing_resp.status_code, 503)
            self.assertFalse(missing_resp.get_json()["model_loaded"])

        self.assertEqual(client.delete(f"/api/history/{saved_id}").status_code, 200)
        self.assertEqual(client.delete("/api/history/clear").status_code, 200)


if __name__ == "__main__":
    unittest.main(verbosity=2)
