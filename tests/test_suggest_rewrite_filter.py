import pytest

from analysis.suggest import _is_trivial_rewrite


@pytest.mark.parametrize("source, rewrite", [
    ("Members must be able to search the catalogue by title, author or ISBN.",
     "Members must be able to search the catalogue by title, author, or ISBN."),          # comma only
    ("Patients can book an appointment with a doctor online.",
     "Patients can book an appointment with a doctor online."),                           # verbatim
    ("Customers can buy tickets for an event online.",
     "Customers can purchase tickets for an event online."),                              # synonym
    ("Sales staff can create and update customer contacts.",
     "Sales staff can create and update customer contacts in the system."),               # filler
])
def test_cosmetic_rewrites_are_trivial(source, rewrite):
    assert _is_trivial_rewrite(source, rewrite)


@pytest.mark.parametrize("source, rewrite", [
    ("The website should be fast.", "The website must load each page within [TBD: seconds] seconds."),
    ("Users can reset their password.",
     "Registered users can reset their password through an emailed link that expires after [TBD: duration]."),
    ("Reports must be exported quickly.", "Reports must be exported within a measurable time limit."),
    ("Confirmation emails must be sent.", "Confirmation emails must be sent to the customer's email address."),
])
def test_real_rewrites_are_kept(source, rewrite):
    assert not _is_trivial_rewrite(source, rewrite)


def test_a_placeholder_always_counts_as_a_change():
    assert not _is_trivial_rewrite("Pages load fast.", "Pages load fast [TBD: limit].")