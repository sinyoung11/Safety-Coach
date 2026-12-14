import pytest

from app.retrieval.normalizer import SubstanceNormalizer

N = SubstanceNormalizer()


@pytest.mark.parametrize("text,name", [
    ("염싼이 손에 튀었어요", "염산"),
    ("진한 염산 6N 쏟았어요", "염산"),
    ("HCl 묻었어요", "염산"),
    ("질삼이 팔에 튀었어", "질산"),
    ("발연질산 냄새가 나요", "질산"),
    ("아세튼 쏟았어요", "아세톤"),
    ("Me2CO를 손에 흘림", "아세톤"),
    ("가성소다가 눈에 들어갔어요", "수산화나트륨"),
    ("양잿물 튀었어요", "수산화나트륨"),
    ("70% 에탄올이 눈에 튀었어요", "에탄올"),
    ("소독용 에탄올을 마셨어요", "에탄올"),
])
def test_known_aliases(text, name):
    m = N.identify(text)
    assert m.decision == "ok" and m.substances == [name], m


@pytest.mark.parametrize("text", ["엽산이 손에 튀었어요", "리무버를 쏟았어요", "알콜이 눈에 튀었어요"])
def test_ambiguous_not_auto_corrected(text):
    m = N.identify(text)
    assert m.substances == [] and m.decision == "ambiguous", m


@pytest.mark.parametrize("text", ["메탄올이 튀었어요", "황산이 손에 묻었어요", "아세토니트릴을 쏟았어요"])
def test_out_of_scope_not_replaced(text):
    m = N.identify(text)
    assert m.decision == "out_of_scope", m


def test_pellet_alone_is_unknown():
    assert N.identify("펠렛이 손에 묻었어요").decision == "unknown"
