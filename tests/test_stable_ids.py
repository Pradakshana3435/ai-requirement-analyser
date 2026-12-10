import json

from models import AnalysisResult, Document, Requirement
from stable_ids import assign_stable_ids, normalise


def make(*texts):
    return AnalysisResult(
        document=Document(raw_text=" ".join(texts)),
        requirements=[Requirement(req_id=f"REQ-{i + 1:03d}", text=t) for i, t in enumerate(texts)],
    )


def ids(result):
    return [r.stable_id for r in result.requirements]


def test_same_wording_gives_same_id_whatever_the_position():
    a = make("The site must be fast.", "Users can log in.")
    b = make("Users can log in.", "The site must be fast.")
    assign_stable_ids(a)
    assign_stable_ids(b)
    assert ids(a) == list(reversed(ids(b)))
    assert all(i.startswith("RQ-") for i in ids(a))


def test_formatting_changes_do_not_change_the_id():
    assert normalise("  The SITE must be fast!! ") == normalise("The site must be fast.")
    a, b = make("The site must be fast."), make("the  site must be FAST")
    assign_stable_ids(a), assign_stable_ids(b)
    assert ids(a) == ids(b)


def test_repeated_requirements_get_distinct_ids():
    r = make("Users can log in.", "Users can log in.", "Users can log in.")
    assign_stable_ids(r)
    assert len(set(ids(r))) == 3 and ids(r)[1].endswith("-2") and ids(r)[2].endswith("-3")


def test_unchanged_requirements_keep_their_ids_in_a_new_run():
    old = make("The site must be fast.", "Users can log in.")
    assign_stable_ids(old)
    new = make("Users can log in.", "A brand new rule.", "The site must be fast.")
    how = assign_stable_ids(new, previous=old)
    assert new.requirements[0].stable_id == old.requirements[1].stable_id
    assert new.requirements[2].stable_id == old.requirements[0].stable_id
    assert how == {"REQ-001": "same", "REQ-002": "new", "REQ-003": "same"}


def test_reworded_requirement_inherits_the_old_id():
    old = make("Customers must be able to pay by credit card or UPI.")
    assign_stable_ids(old)
    new = make("Customers must be able to pay by credit card, UPI or net banking.")
    how = assign_stable_ids(new, previous=old)
    assert ids(new) == ids(old) and how["REQ-001"] == "reworded"


def test_unrelated_requirement_does_not_inherit():
    old = make("Customers must be able to pay by credit card or UPI.")
    assign_stable_ids(old)
    new = make("Administrators can export the monthly audit report.")
    how = assign_stable_ids(new, previous=old)
    assert ids(new) != ids(old) and how["REQ-001"] == "new"


def test_an_old_requirement_is_matched_only_once():
    old = make("Users can reset their password by email.")
    assign_stable_ids(old)
    new = make("Users can reset their password by email.", "Users can reset their password by email link.")
    assign_stable_ids(new, previous=old)
    assert ids(new)[0] == ids(old)[0] and ids(new)[1] != ids(old)[0]
    assert len(set(ids(new))) == 2


def test_new_id_never_collides_with_an_inherited_one():
    old = make("Alpha rule one.")
    assign_stable_ids(old)
    new = make("Totally different text.")
    new.requirements[0].text = "Alpha rule one."          # same as old, but listed after a reworded one
    new.requirements.insert(0, Requirement(req_id="REQ-000", text="Alpha rule one!!"))
    assign_stable_ids(new, previous=old)
    assert len(set(ids(new))) == 2


def test_previous_result_without_ids_is_ignored():
    old = make("The site must be fast.")          # never had IDs assigned
    new = make("The site must be fast.")
    how = assign_stable_ids(new, previous=old)
    assert how == {"REQ-001": "new"} and new.requirements[0].stable_id


def test_survives_save_and_load_and_old_sessions_still_load():
    r = make("The site must be fast.")
    assign_stable_ids(r)
    again = AnalysisResult.model_validate_json(r.model_dump_json())
    assert ids(again) == ids(r)
    data = json.loads(r.model_dump_json())
    del data["requirements"][0]["stable_id"]
    assert AnalysisResult.model_validate(data).requirements[0].stable_id is None


def test_empty_result():
    assert assign_stable_ids(make()) == {}