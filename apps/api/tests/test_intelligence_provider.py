from app.intelligence_provider import _story_key


def test_story_key_normalises_case_and_punctuation() -> None:
    assert _story_key("AI: A New Era!") == _story_key("ai a new era")


def test_story_key_preserves_non_latin_letters() -> None:
    assert _story_key("කෘත්‍රිම බුද්ධිය") != _story_key("தமிழ் செயற்கை நுண்ணறிவு")
    assert _story_key("සිංහල පුවත්") != _story_key("தமிழ் செய்திகள்")
