"""ID 검사 공통 로직 — notes/FEATURE_MAP.md(매핑)와 테스트 파일의 기능 ID · 테스트 ID가 맞는지 본다.

test_2_ids.py · test_3_ids.py가 이 함수들을 부른다. 테스트 칸이 빈 행(테스트 전 기능)은 건너뛴다.
"""

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAP_PATH = ROOT / "notes" / "FEATURE_MAP.md"
DOMAINS = "CATALOG|PRICING|PICKUP|COMMON"
FEATURE_ID = re.compile(rf"^F-({DOMAINS})-(\d{{3}})$")
TEST_ID = re.compile(rf"^T-({DOMAINS})-(\d{{3}})-(FUNC|REG|INT|PERF)-(\d{{3}})$")
COMMENT_IDS = re.compile(r"(F-[A-Z]+-\d{3}|T-[A-Z]+-\d{3}-[A-Z]+-\d{3})")


def read_map():
    """매핑 표의 기능 행을 읽는다: [{id, feature, code, tests: {테스트 ID: [이름]}}]."""
    rows = []
    for line in MAP_PATH.read_text(encoding="utf-8").splitlines():
        if not line.startswith("| F-"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        tests = {}
        if len(cells) > 3 and cells[3]:
            for part in cells[3].split(";"):
                test_id, _, names = part.partition("→")
                tests[test_id.strip()] = [n.strip() for n in re.split(r"[·,]", names) if n.strip()]
        rows.append({"id": cells[0], "feature": cells[1], "code": cells[2] if len(cells) > 2 else "", "tests": tests})
    return rows


def read_tests():
    """모든 앱의 test_*_features.py · test_*_problem.py에서 테스트 이름과 바로 위 주석의 ID를 읽는다."""
    found = {}
    for path in sorted(ROOT.glob("*/tests/test_*.py")):
        if path.name.endswith("_ids.py"):
            continue
        source = path.read_text(encoding="utf-8")
        lines = source.splitlines()
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                above = lines[node.lineno - 2] if node.lineno >= 2 else ""
                ids = COMMENT_IDS.findall(above) if above.strip().startswith("#") else []
                found[node.name] = {"file": path.name, "ids": ids}
    return found


def check_format_and_duplicates():
    """ID 형식 · 중복."""
    problems, seen_features, seen_tests = [], set(), set()
    for row in read_map():
        match = FEATURE_ID.match(row["id"])
        if not match:
            problems.append(f"기능 ID 형식이 틀렸다: {row['id']}")
        if row["id"] in seen_features:
            problems.append(f"기능 ID가 중복이다: {row['id']}")
        seen_features.add(row["id"])
        for test_id in row["tests"]:
            t = TEST_ID.match(test_id)
            if not t:
                problems.append(f"테스트 ID 형식이 틀렸다: {test_id}")
            elif match and (t.group(1), t.group(2)) != (match.group(1), match.group(2)):
                problems.append(f"테스트 ID {test_id}의 도메인 · 번호가 기능 {row['id']}와 다르다")
            if test_id in seen_tests:
                problems.append(f"테스트 ID가 중복이다: {test_id}")
            seen_tests.add(test_id)
    return problems


def check_dangling_references():
    """매핑의 테스트 이름이 실제 테스트 파일에 있는지(끊어진 참조)."""
    tests = read_tests()
    return [
        f"{row['id']}: 테스트 {name}이(가) 테스트 파일에 없다"
        for row in read_map()
        for names in row["tests"].values()
        for name in names
        if name not in tests
    ]


def check_comment_ids():
    """테스트 위 주석의 ID가 매핑과 맞는지. ID 주석이 없는 테스트(문제 1)는 건너뛴다."""
    problems, rows = [], {row["id"]: row for row in read_map()}
    mapped_names = {name: (row["id"], tid) for row in rows.values() for tid, names in row["tests"].items() for name in names}
    for name, info in read_tests().items():
        if not info["ids"]:
            continue
        expected = mapped_names.get(name)
        if expected is None:
            problems.append(f"{name}: 주석에 ID가 있는데 매핑의 테스트 칸에 없다")
        elif not set(expected) <= set(info["ids"]):
            problems.append(f"{name}: 주석 ID {info['ids']}가 매핑 {list(expected)}과 다르다")
    return problems
