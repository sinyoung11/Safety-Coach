"""물질명 정규화: 입력 문장에서 대상 5종 / 범위 밖 / 모호한 물질을 찾는다."""
import json
from dataclasses import dataclass, field
from pathlib import Path

from ..triage.normalize import normalize

CONFIG_PATH = Path(__file__).resolve().parents[3] / "config" / "substances.json"


@dataclass
class SubstanceMatch:
    substances: list[str] = field(default_factory=list)    # 대상 5종 중 매칭된 것
    out_of_scope: list[str] = field(default_factory=list)  # 알려진 5종 외 물질
    ambiguous: list[str] = field(default_factory=list)     # "알코올"처럼 하나로 못 정하는 표현

    @property
    def decision(self) -> str:
        if self.out_of_scope:
            return "out_of_scope"      # 5종 외 물질이 섞이면 보류 권장
        if len(self.substances) == 1:
            return "ok"
        if len(self.substances) > 1:
            return "multiple"          # 후보 선택 UI(최대 3개)
        if self.ambiguous:
            return "ambiguous"
        return "unknown"


class SubstanceNormalizer:
    def __init__(self, path: Path = CONFIG_PATH):
        cfg = json.loads(path.read_text(encoding="utf-8"))
        self.cfg = cfg
        self.alias_to_name: dict[str, str] = {}
        for s in cfg["substances"]:
            for a in s["aliases"] + [s["name"]]:
                self.alias_to_name[normalize(a)] = s["name"]
        self.ambiguous = {normalize(k): v for k, v in cfg["ambiguous_aliases"].items()}
        self.out = {normalize(a): a for a in cfg["out_of_scope_aliases"]}
        self.cas = {s["name"]: s["cas"] for s in cfg["substances"]}
        self.names = [s["name"] for s in cfg["substances"]]
        self.route_hints = {r: [normalize(h) for h in hs] for r, hs in cfg["route_hints"].items()}

    def identify(self, text: str) -> SubstanceMatch:
        t = normalize(text)
        m = SubstanceMatch()
        for alias, name in self.alias_to_name.items():
            if alias and alias in t and name not in m.substances:
                m.substances.append(name)
        for alias, original in self.out.items():
            if alias in t and original not in m.out_of_scope:
                m.out_of_scope.append(original)
        if not m.substances:
            for alias in self.ambiguous:
                if alias in t and alias not in m.ambiguous:
                    m.ambiguous.append(alias)
        return m

    def route_hint(self, text: str) -> list[str]:
        t = normalize(text)
        return [r for r, hs in self.route_hints.items() if any(h and h in t for h in hs)]
