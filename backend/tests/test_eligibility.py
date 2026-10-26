import unittest
from datetime import datetime, timedelta, timezone

from app.routes.core import eligibility


class EligibilityTests(unittest.TestCase):
    def setUp(self):
        self.student = {"cgpa": 8.1, "department": "MCA", "graduation_year": 2026,
                        "backlogs": 0, "skills": ["Python", "React"]}
        self.drive = {"status": "open", "deadline": datetime.now(timezone.utc) + timedelta(days=2),
                      "eligibility": {"min_cgpa": 7.0, "departments": ["MCA"],
                                      "graduation_year": 2026, "max_backlogs": 0,
                                      "required_skills": ["python", "react"]}}

    def test_eligible_student_passes(self):
        result = eligibility(self.student, self.drive)
        self.assertTrue(result["eligible"])
        self.assertEqual(result["missingSkills"], [])

    def test_explains_all_failed_criteria(self):
        self.student.update(cgpa=5.0, department="MBA", backlogs=2, skills=[])
        result = eligibility(self.student, self.drive)
        self.assertFalse(result["eligible"])
        self.assertEqual(set(result["missingSkills"]), {"python", "react"})
        self.assertGreaterEqual(len(result["reasons"]), 4)

    def test_closed_or_expired_drive_is_not_eligible(self):
        self.drive.update(status="closed", deadline=datetime.now(timezone.utc) - timedelta(days=1))
        result = eligibility(self.student, self.drive)
        self.assertFalse(result["eligible"])
        self.assertTrue(any("not open" in reason for reason in result["reasons"]))
        self.assertTrue(any("deadline" in reason for reason in result["reasons"]))


if __name__ == "__main__":
    unittest.main()
