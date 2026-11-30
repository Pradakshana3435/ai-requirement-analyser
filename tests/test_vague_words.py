from analysis.vague_words import find_vague_terms


def terms(text):
    return [h.term for h in find_vague_terms(text)]


def test_finds_common_vague_words():
    assert terms("The system shall be fast and user-friendly.") == ["fast", "user-friendly"]


def test_case_insensitive_and_offsets_point_at_the_word():
    text = "Reports must load QUICKLY."
    hit = find_vague_terms(text)[0]
    assert hit.term == "quickly" and text[hit.start:hit.end] == "QUICKLY"


def test_measured_wording_is_skipped():
    assert terms("Pages shall load quickly, within 2 seconds.") == []


def test_measure_in_a_later_sentence_does_not_hide_it():
    assert terms("The app must be fast. Users number 500.") == ["fast"]


def test_does_not_match_inside_other_words():
    assert terms("The breakfast menu and the fastener list are unchanged.") == []


def test_multiword_and_symbols():
    assert terms("Notify the manager and/or the owner if necessary, etc.") == ["and/or", "if necessary", "etc"]


def test_clean_requirement_has_no_hits():
    assert terms("The system shall lock an account after 5 failed logins.") == []


def test_empty_text():
    assert find_vague_terms("") == []