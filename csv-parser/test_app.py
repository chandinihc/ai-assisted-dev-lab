import unittest

import app


class StudentDashboardTests(unittest.TestCase):
    def test_loads_real_survey_rows(self):
        students = app.load_students()
        self.assertGreater(len(students), 100)
        self.assertIn("Section", students[0])
        self.assertIn(app.FIELDS["singer"], students[0])

    def test_section_filter(self):
        students = app.load_students()
        filtered = app.filter_students(students, "7")
        self.assertTrue(filtered)
        self.assertTrue(all(row["Section"].strip() == "7" for row in filtered))

    def test_dashboard_contains_preferences(self):
        dashboard = app.get_dashboard("All")
        self.assertGreater(dashboard["responses"], 100)
        self.assertGreater(len(dashboard["preferences"]), 5)

    def test_match_results_are_ranked_and_exclude_selected_student(self):
        students = app.load_students()
        matches = app.find_matches(0, 5)
        self.assertEqual(len(matches), 5)
        self.assertTrue(all(match["index"] != 0 for match in matches))
        scores = [match["score"] for match in matches]
        self.assertEqual(scores, sorted(scores, reverse=True))


if __name__ == "__main__":
    unittest.main()
