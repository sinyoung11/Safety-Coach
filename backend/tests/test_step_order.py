from app.coach import order_steps


def test_medical_steps_go_last():
    steps = [
        {"text": "긴급 의료조치를 받으시오.", "source_ids": ["a"]},
        {"text": "오염된 옷과 신발을 제거하시오.", "source_ids": ["b"]},
        {"text": "피부를 물로 씻으시오.", "source_ids": ["c"]},
        {"text": "불편하면 의사의 진찰을 받으시오.", "source_ids": ["d"]},
    ]
    out = order_steps(steps)
    assert [s["source_ids"][0] for s in out] == ["b", "c", "a", "d"]
