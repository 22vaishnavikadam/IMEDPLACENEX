import sys
import types
import unittest
from unittest.mock import patch

from bson import ObjectId

from app import create_app


class FakeCollection:
    def __init__(self, rows=()):
        self.rows = list(rows)

    def find_one(self, query, projection=None):
        return next((row for row in self.rows if all(row.get(k) == v for k, v in query.items())), None)

    def update_one(self, query, update, upsert=False):
        row = self.find_one(query)
        if row:
            row.update(update.get("$set", {}))

    def count_documents(self, query):
        return sum(1 for row in self.rows if all(row.get(k) == v for k, v in query.items()))

    def delete_one(self, query):
        row = self.find_one(query)
        if row:
            self.rows.remove(row)


class AdminApiTests(unittest.TestCase):
    def setUp(self):
        self.user_id = ObjectId()
        self.company_id = ObjectId()
        self.user = {"_id": self.user_id, "role": "admin", "is_active": True}
        self.company = {"_id": self.company_id, "name": "Example Co", "website": "", "location": "", "description": ""}
        self.db = types.SimpleNamespace(
            users=FakeCollection([self.user]), companies=FakeCollection([self.company]),
            placement_drives=FakeCollection(), applications=FakeCollection(), placement_rounds=FakeCollection(),
        )
        self.jwt = types.ModuleType("jwt")
        self.jwt.decode = lambda token, secret, algorithms: {"sub": str(self.user_id)}
        self.app = create_app({"TESTING": True, "JWT_SECRET": "test-secret-that-is-at-least-32-characters"})
        self.client = self.app.test_client()
        self.patches = [
            patch.dict(sys.modules, {"jwt": self.jwt}),
            patch("app.routes.core.get_database", return_value=self.db),
        ]
        for item in self.patches: item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(self.patches)])

    def test_admin_can_edit_company(self):
        response = self.client.patch(
            f"/api/admin/companies/{self.company_id}",
            json={"name": "Updated Co", "location": "Pune"},
            headers={"Authorization": "Bearer fake-token"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["data"]["name"], "Updated Co")
        self.assertEqual(response.json["data"]["location"], "Pune")

    def test_company_with_drives_cannot_be_deleted(self):
        self.db.placement_drives.rows.append({"_id": ObjectId(), "company_id": self.company_id})
        response = self.client.delete(
            f"/api/admin/companies/{self.company_id}",
            headers={"Authorization": "Bearer fake-token"},
        )
        self.assertEqual(response.status_code, 409)
        self.assertIsNotNone(self.db.companies.find_one({"_id": self.company_id}))

    def test_student_role_cannot_edit_company(self):
        self.user["role"] = "student"
        response = self.client.patch(
            f"/api/admin/companies/{self.company_id}",
            json={"name": "Nope"},
            headers={"Authorization": "Bearer fake-token"},
        )
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
