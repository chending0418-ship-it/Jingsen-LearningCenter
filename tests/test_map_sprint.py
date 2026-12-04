import json
from collections import defaultdict
from pathlib import Path


ASSETS = Path(__file__).resolve().parents[1] / "static" / "map_sprint"
BANK = json.loads((ASSETS / "bank.json").read_text(encoding="utf-8"))


def test_source_numbering_and_topic_coverage():
    by_source = defaultdict(list)
    topics = {topic["id"] for topic in BANK["topics"]}
    assert len(topics) == len(BANK["topics"])
    assert topics == {question["topic"] for question in BANK["questions"]}
    for question in BANK["questions"]:
        source, number = question["id"].rsplit("-", 1)
        assert int(number) == question["n"]
        by_source[source].append(question["n"])
        assert question["page"] <= question.get("endPage", question["page"])
        if source.startswith("l"):
            assert (ASSETS / "original" / (question["id"] + ".webp")).is_file()
    expected = {"p1": 43, "p2": 43, "l12": 27, "l12-hw": 16, "l34": 48, "l5": 49, "l6": 49}
    assert set(by_source) == set(expected)
    for source, count in expected.items():
        assert sorted(by_source[source]) == list(range(1, count + 1))


def test_each_part_of_every_source_question_can_be_graded():
    for question in BANK["questions"]:
        assert question["prompt"].strip() and question["explanation"].strip()
        assert question["fields"]
        for field in question["fields"]:
            if "text" in field:
                assert field["text"].strip()
                continue
            assert all(option.strip() for option in field["choices"])
            for answer in [field["answer"], *field.get("alternatives", [])]:
                assert len(answer) == len(field["answer"]) > 0
                assert answer == sorted(set(answer))
                assert all(1 <= n <= len(field["choices"]) for n in answer)
