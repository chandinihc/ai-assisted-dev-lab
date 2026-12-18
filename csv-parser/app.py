import csv
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse


BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "Class survey.csv"
STATIC_DIR = BASE_DIR / "static"

FIELDS = {
    "singer": "Favourite singer",
    "language": "Favourite programming language",
    "drink": "Tea, coffee or neither",
    "food": "Biryani, dosa or pizza, if you could only eat one forever?",
    "ai": "Do you already use AI tools for coding?",
    "team": "Favourite IPL team",
    "music": "How do you listen to music?",
}


def clean_text(value):
    return " ".join((value or "").strip().split())


def key_text(value):
    return clean_text(value).casefold()


def number(value, maximum=None):
    if value is None:
        return None
    match = re.search(r"-?\d+(?:\.\d+)?", str(value).replace(",", "."))
    if not match:
        return None
    result = float(match.group())
    if maximum is not None and result > maximum:
        return None
    if result < 0:
        return None
    return result


def split_values(value):
    text = clean_text(value)
    if not text:
        return set()
    return {
        key_text(item)
        for item in re.split(r"[;,]", text)
        if key_text(item)
    }


def load_students(csv_path=CSV_PATH):
    with csv_path.open("r", encoding="utf-8-sig", newline="") as csv_file:
        return list(csv.DictReader(csv_file))


def filter_students(students, section):
    if not section or section == "All":
        return students
    return [row for row in students if clean_text(row.get("Section")) == section]


def average(rows, field, maximum=None):
    values = [
        number(row.get(field), maximum)
        for row in rows
        if number(row.get(field), maximum) is not None
    ]
    return sum(values) / len(values) if values else None


def top_counts(rows, field, limit=8):
    counts = {}
    labels = {}
    for row in rows:
        value = clean_text(row.get(field))
        if not value:
            continue
        key = key_text(value)
        counts[key] = counts.get(key, 0) + 1
        labels.setdefault(key, value)
    ranked = sorted(counts.items(), key=lambda item: (-item[1], labels[item[0]]))
    return [
        {"label": labels[key], "count": count, "percent": round(count * 100 / len(rows), 1)}
        for key, count in ranked[:limit]
    ]


def get_dashboard(section="All"):
    rows = load_students()
    filtered = filter_students(rows, section)
    if not filtered:
        return {"section": section, "responses": 0, "preferences": []}

    preference_config = [
        ("Favourite singer", "Favourite singer", "The voices in the room"),
        ("Programming language", "Favourite programming language", "Tech flavor"),
        ("Forever food", FIELDS["food"], "One meal forever"),
        ("Drink", FIELDS["drink"], "Fuel of choice"),
        ("AI tools", FIELDS["ai"], "Coding companion"),
        ("IPL team", FIELDS["team"], "Team loyalty"),
        ("Music source", FIELDS["music"], "How they press play"),
    ]

    preferences = [
        {
            "title": title,
            "subtitle": subtitle,
            "field": field,
            "items": top_counts(filtered, field, 6),
        }
        for title, field, subtitle in preference_config
    ]

    section_counts = [
        {"label": name, "count": sum(clean_text(row.get("Section")) == name for row in rows)}
        for name in ("7", "8", "9")
    ]

    return {
        "section": section,
        "responses": len(filtered),
        "avgSleep": round(average(filtered, "Hours of sleep last night", 24) or 0, 1),
        "avgScreen": round(average(filtered, "Daily screen time in hours", 24) or 0, 1),
        "avgCommute": round(average(filtered, "Commute to college in minutes", 240) or 0, 0),
        "singer": top_counts(filtered, FIELDS["singer"], 1),
        "sectionCounts": section_counts,
        "preferences": preferences,
    }


def numeric_similarity(first, second, field, maximum):
    left = number(first.get(field), maximum)
    right = number(second.get(field), maximum)
    if left is None or right is None:
        return 0.5
    return max(0.0, 1.0 - abs(left - right) / maximum)


def set_similarity(first, second, field):
    left = split_values(first.get(field))
    right = split_values(second.get(field))
    if not left or not right:
        return 0.0
    union = left | right
    return len(left & right) / len(union)


def text_similarity(first, second, field):
    left = key_text(first.get(field))
    right = key_text(second.get(field))
    if not left or not right:
        return 0.0
    if left == right:
        return 1.0
    if left in right or right in left:
        return 0.35
    return 0.0


def compatibility_score(first, second):
    components = [
        (text_similarity(first, second, "Section"), 8),
        (numeric_similarity(first, second, "Hours of sleep last night", 24), 10),
        (text_similarity(first, second, FIELDS["drink"]), 5),
        (text_similarity(first, second, FIELDS["food"]), 8),
        (text_similarity(first, second, FIELDS["language"]), 8),
        (numeric_similarity(first, second, "How comfortable are you with python", 5), 12),
        (text_similarity(first, second, FIELDS["ai"]), 8),
        (numeric_similarity(first, second, "How familiar are you with Git", 5), 8),
        (numeric_similarity(first, second, "Daily screen time in hours", 24), 5),
        (numeric_similarity(first, second, "Commute to college in minutes", 240), 4),
        (text_similarity(first, second, "Favourite movie watched in 2026"), 3),
        (text_similarity(first, second, FIELDS["team"]), 5),
        (set_similarity(first, second, FIELDS["music"]), 6),
        (text_similarity(first, second, FIELDS["singer"]), 10),
    ]
    raw = sum(similarity * weight for similarity, weight in components)
    return round(raw / sum(weight for _, weight in components) * 100)


def match_reasons(first, second):
    reasons = []
    for label, field in (
        ("Same section", "Section"),
        ("Same drink", FIELDS["drink"]),
        ("Same favorite food", FIELDS["food"]),
        ("Same programming language", FIELDS["language"]),
        ("Same AI tool habit", FIELDS["ai"]),
        ("Same IPL team", FIELDS["team"]),
        ("Same favorite singer", FIELDS["singer"]),
    ):
        if key_text(first.get(field)) and key_text(first.get(field)) == key_text(second.get(field)):
            reasons.append(label)

    common_music = split_values(first.get(FIELDS["music"])) & split_values(second.get(FIELDS["music"]))
    if common_music:
        reasons.append("Shared music platform")
    return reasons[:4]


def find_matches(student_index, limit=5):
    students = load_students()
    if student_index < 0 or student_index >= len(students):
        raise ValueError("Choose a valid student.")

    selected = students[student_index]
    matches = []
    for index, candidate in enumerate(students):
        if index == student_index:
            continue
        matches.append({
            "index": index,
            "student": f"Student {index + 1}",
            "section": clean_text(candidate.get("Section")),
            "score": compatibility_score(selected, candidate),
            "singer": clean_text(candidate.get(FIELDS["singer"])) or "Not provided",
            "language": clean_text(candidate.get(FIELDS["language"])) or "Not provided",
            "food": clean_text(candidate.get(FIELDS["food"])) or "Not provided",
            "reasons": match_reasons(selected, candidate),
        })
    matches.sort(key=lambda item: (-item["score"], item["index"]))
    return matches[:limit]


class StudentDashboardHandler(BaseHTTPRequestHandler):
    def send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self.send_file(STATIC_DIR / "index.html", "text/html")
        elif parsed.path == "/styles.css":
            self.send_file(STATIC_DIR / "styles.css", "text/css")
        elif parsed.path == "/app.js":
            self.send_file(STATIC_DIR / "app.js", "text/javascript")
        elif parsed.path == "/api/dashboard":
            section = parse_qs(parsed.query).get("section", ["All"])[0]
            self.send_json(200, get_dashboard(section))
        elif parsed.path == "/api/students":
            students = load_students()
            options = [
                {
                    "index": index,
                    "label": f"Student {index + 1}",
                    "section": clean_text(row.get("Section")),
                }
                for index, row in enumerate(students)
            ]
            self.send_json(200, {"students": options})
        else:
            self.send_json(404, {"error": "Not found"})

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path != "/api/compatibility":
            self.send_json(404, {"error": "Not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            student_index = int(data.get("student", -1))
            matches = find_matches(student_index)
            self.send_json(200, {"matches": matches})
        except (ValueError, json.JSONDecodeError) as error:
            self.send_json(400, {"error": str(error)})

    def send_file(self, path, content_type):
        if not path.exists():
            self.send_json(404, {"error": "File not found"})
            return
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        return


def main():
    server = ThreadingHTTPServer(("127.0.0.1", 8000), StudentDashboardHandler)
    print("Student Preference Lab running at http://127.0.0.1:8000")
    server.serve_forever()


if __name__ == "__main__":
    main()
