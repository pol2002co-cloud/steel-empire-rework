"""Exercise illustrated expedition, production, research, and trade menus in the x86 game fixture."""
from test_expedition_native import (
    CASH, PARENT, HEROES, army, invoke, r, ready, run, shift, state, station, tp, w,
)


def route(game, *answers):
    game.data["answers"] = list(answers)
    assert invoke(game, "we_router", PARENT) == 1
    assert not game.data["answers"]


def menu_contains(game, label):
    return any(label in option for choices in game.data["selections"] for option in choices)


def scene_contains(game, fragment):
    return any(fragment in text for _, text in game.data["texts"])


def main():
    game = ready()
    route(game, 3, 3)
    assert scene_contains(game, "일반 2/19 / 전설 0/4")
    w(game, state(game) + 12, 6)
    for count in (3, 100):
        w(game, state(game) + 20, count)
        route(game, 3, 3)
        assert scene_contains(game, "전설 1/4")
    assert scene_contains(game, "일반 19/19")

    game = ready(heroes=1, generics=1)
    w(game, HEROES + 0x38, 11)
    cash = r(game, CASH[0])
    route(game, 3, 0, 0, 1, 1, 3)
    assert menu_contains(game, "엑제로스 기술 협력 / 30일")
    assert scene_contains(game, "기술자 1명")
    assert menu_contains(game, "대장 Hero30 /")
    assert r(game, CASH[0]) == cash and not r(game, run(game))
    assert 26 in game.data["art_menus"] and 14 in game.data["art_menus"]
    route(game, 3, 0, 0, 1, 0, 3)
    shift(game, 4)
    route(game, 3, 1, -1, 3)
    assert menu_contains(game, "엑제로스 기술 협력 / 진행 26일")

    game = ready()
    route(game, 3, 2, 1, 3, 4, 3)
    assert 28 in game.data["art_menus"]
    assert any(len(row) == 5 and row[0].startswith("철왕") and row[4] == "닫기"
               for row in game.data["selections"])

    game = ready()
    w(game, PARENT + 0x50, tp(1))
    route(game, 3, 2, 4, 2, 0, 0, 0, 3)
    route(game, 3, 2, 4, 2, 0, 3)
    assert scene_contains(game, "군단 운용 최적화 1단계 / 남은 기간 10일")
    shift(game, 11)
    route(game, 3, 2, 4, 2, 0, 3)
    assert scene_contains(game, "군단 운용 최적화 1단계 / 남은 기간 0일")

    game = ready()
    w(game, PARENT + 0x50, tp(1))
    station(game, army(1), 1)
    w(game, r(game, army(1) + 0x34), 14)
    w(game, state(game) + 20, 16384)
    cash = r(game, CASH[0])
    route(game, 3, 2, 4, 0, 0, 1, 0, 0, 3)
    assert r(game, CASH[0]) == cash - 30000
    assert menu_contains(game, "정제 연료 / 30000겔더")
    assert {10, 15, 26}.issubset(game.data["art_menus"])
    route(game, 3, 2, 4, 0, 1, 3)
    assert menu_contains(game, "정제 연료 ->") and menu_contains(game, "운송 군단 선택")
    assert r(game, CASH[0]) == cash - 30000
    print("PASS v0.18.7 expedition, ruin, research, and trade decision screens")


if __name__ == "__main__":
    main()
