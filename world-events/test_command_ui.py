"""Run the compiled selector, native font rasterizer and mouse hit-test in Unicorn.

Run with --preview ../checks/command to save the menus and hover states.
The labels are deterministic test data. No game process or save is opened.
"""
import argparse
from pathlib import Path

from PIL import Image
from quest_art import HEADER, WIDTH, HEIGHT, RAW
from test_patch import (ROOT, manifest, pe, setup, r, w, ret, UC_HOOK_CODE,
                        UC_X86_REG_ESP, UC_X86_REG_ECX, UC_X86_REG_EAX, UC_X86_REG_EIP)

EXPORTS = manifest["world_events"]["exports"]
SEL, PARENT, HEAD, NODES, BUTTONS = 0x1000000, 0x1000100, 0x1000200, 0x1000300, 0x1000400
LABELS, TITLE, POINT, KEYBOARD, SURFACE = 0x1001000, 0x1002000, 0x1002100, 0x1002200, 0x1010000
BITS, HANGUL, LATIN, STACK, STOP = 0x1100000, 0x1200000, 0x1260000, 0x13f0000, 0x13df000
PITCH = 672  # Deliberately different from the 640 visible pixels.
MENUS = {
    1: ("작전 수첩", ["본편 사건 / 진행과 조건", "전역 의뢰 / 소식 1 · 진행 1 · 정산 1",
                   "도시 찾기 / 공연 · 행사 · 저장", "해외 파견 / 유적 · 설계도", "다음 목표 / 제국 · 포로 · 연구"]),
    2: ("다음 목표", ["의뢰 / 진행 1 · 소식 2", "제국 선포 / 본거지 2/3",
                 "포로 영입 3명 / 주점", "전투·연구·생산·강화", "닫기"]),
    3: ("군단 관리", ["자동 전투 / SKIP", "군사 연구", "기체 생산 / 훈련", "정비창 기체 강화", "닫기"]),
    4: ("용병단 본거지", ["[점령] 블랙파워용병단", "[해방 필요 3곳] 화이트저스용병단",
                   "[공격 가능] 블랙크로우용병단", "다음 용병단 · 1/2", "닫기"]),
    5: ("포룸", ["군사 연구", "해외 파견 / 정산 대기 1팀", "교역소 / 상품 8종 · 운행 2팀",
                 "전승 / 레이드 2곳 / 영입", "F6 지휘 본부 · 포로 3명"]),
    6: ("지휘 본부", ["훈련 예약 2명 · 진행 중","기체 생산 예약 2대 · 부품 3건",
                    "인사 / 포로 3명 · 집중 공격 켬","[방어] 렛삼 · 4일 남음","설정 / 주간 자동 저장 켬"]),
    9: ("제국 선포", ["본거지 2/3 · 해방 도시 찾기","포룸 정부청사 완공 · 귀환","선포 회의 · 부족 3000000겔더","선포 조건 1/3 / 자세히 보기","닫기"]),
    13: ("제국 통치", ["본거지 / 해방 도시 찾기","수도 공략 / 출격 · 영주 임명","영지와 통치 / 연합 전선 · 전리품","다음 통치 목표 / 종전 1/6 · 안정화 0/10","닫기"]),
    10: ("해방 도시", ["해방 / 렛샴","해방 / 브레이스","해방 / 카라돈","다음 도시 · 1/2","본거지 목록으로 / 블랙파워용병단 · 4곳"]),
    14: ("영지와 통치", ["제국 현황 / 본거지 4곳 · 월 24만","연합 전선 / 격파 3/6","전리품 / 5개 · 군단에 전달","수도 공략 / 영주 임명 3/10","닫기"]),
    15: ("교역소", ["상품 매입 / 포룸 · 8종","화물 매각 / 현지 0개","시세표 / 추천 판매처","화물 장부 / 군단별 운송","조합 기체 납품 / 포룸 정비창"]),
    16: ("상품 시세", ["비단 [산지] / 매입 9600 · 매각 7100","향신료 / 매입 29000 · 매각 25100","차 잎 / 매입 10300 · 매각 8700","다음 상품 / 1 · 3","닫기"]),
    17: ("추천 판매처", ["렛샴 / 매각 22000 · 차익 12500","브레이스 / 매각 20700 · 차익 11200","카라돈 / 매각 18700 · 차익 9200","직접 선택 / 비단 · 원가 9500","닫기"]),
    18: ("공성", ["본거지 1단계 외곽 Lv35","제1군단 / 0단계 돌파 · 후퇴해도 유지","정비 후 재도전"]),
    19: ("수도 공략", ["미디어웨이브 / 라이트웨이브 수비 0/1","칸지스 / 성문 돌파 1/3","사미드힐 / 최종 수비대 2/3","다음 국가 1/4","닫기"]),
    21: ("도시 찾기", ["국제은행 ~ 벨키카","보노니아 ~ 악티움","안제로스 ~ 카란토","카르타고 ~ 화이트저스용병단","뒤로"]),
    0: ("이동 명령", ["이 군단을 이동", "취소"]),
}


def box(i):
    return 76, 274 + 33*i, 488, 32


def button(i):
    return BUTTONS + i*0x100


def call(u, address, *args, this=0):
    for i, value in enumerate((STOP, *args)):
        w(u, STACK+4*i, value)
    u.reg_write(UC_X86_REG_ESP, STACK)
    u.reg_write(UC_X86_REG_ECX, this)
    u.emu_start(address, STOP, count=12000000)
    assert u.reg_read(UC_X86_REG_EIP) == STOP, hex(u.reg_read(UC_X86_REG_EIP))
    assert u.reg_read(UC_X86_REG_ESP) == STACK+4*(1+len(args))
    return u.reg_read(UC_X86_REG_EAX)


def backdrop(scene):
    data = (ROOT / "QuestScenes.sqa").read_bytes()
    assert data[:16] == HEADER
    start = 16 + scene*RAW
    frame = Image.new("P", (PITCH, 480), 0x5b)
    frame.paste(Image.frombytes("P", (WIDTH, HEIGHT), data[start:start+RAW]), (206, 54))
    return frame.tobytes()


def fixture(u=None):
    if u is None:
        u = setup()
    fonts = next(x for x in pe.DIRECTORY_ENTRY_RESOURCE.entries if str(x.name) == "FONTS")
    for code, addr in ((128, HANGUL), (127, LATIN)):
        rec = next(x for x in fonts.directory.entries if x.id == code).directory.entries[0].data.struct
        u.mem_write(addr, bytes(pe.get_data(rec.OffsetToData, rec.Size)[8:]))
    for pc in (0x403a70, 0x403a90):  # DirectDraw lock and unlock.
        u.hook_add(UC_HOOK_CODE, lambda u, *args: ret(u), begin=pc, end=pc)
    # Native 405b40 copies 24 bytes from Mouse+18. 406390 consumes key edges.
    w(u, 0x487738, POINT-0x18)
    w(u, POINT-0x18+4, 1)
    w(u, 0x487f3c, KEYBOARD)
    u.hook_add(UC_HOOK_CODE, lambda u, *args: ret(u, 16), begin=0x4056d0, end=0x4056d0)  # sound
    return u


def window(u, obj, parent, rect, sf, head):
    x, y, width, height = rect
    for i, value in enumerate((x, y, width, height, sf, parent)):
        w(u, obj+4+4*i, value)
    w(u, obj+0x20, head)
    w(u, head, head)
    w(u, head+4, head)
    for offset, value in ((0, 1), (4, 1), (12, 2), (16, 1), (20, HANGUL), (24, LATIN),
                          (28, 12), (32, 12), (36, 6), (40, 12), (0x34, PITCH),
                          (0x38, x), (0x3c, y), (0x40, x+width-1), (0x44, y+height-1),
                          (0x48, x), (0x4c, y), (0x50, BITS), (0x54, x), (0x58, y),
                          (0x5c, x+width-1), (0x60, y+height-1), (0x64, 640),
                          (0x68, 480), (0x6c, PITCH)):
        w(u, sf+offset, value)


def menu(u, menu_id, title, labels):
    window(u, PARENT, 0, (0, 0, 640, 480), SURFACE+0x100, PARENT+0x80)
    window(u, SEL, PARENT, (88, 235, 463, 121), SURFACE, HEAD)
    w(u, SEL, 0x460c48)
    w(u, SEL+0x34, HEAD)
    w(u, SEL+0x38, len(labels))
    for i, label in enumerate(labels):
        child, node, ptr = button(i), NODES+16*i, LABELS+256*i
        window(u, child, SEL, (108, 255+20*i, 288, 20), SURFACE+0x200+256*i, child+0x80)
        w(u, child, 0x460aac)
        w(u, child+0x28, 0x80000000)
        w(u, child+0x2c, 0x120)
        w(u, child+0x30, i)
        w(u, child+0x38, 0)
        w(u, child+0x34, ptr)
        w(u, child+0x3c, 0)
        w(u, child+0x40, 0)
        u.mem_write(ptr, label.encode("cp949")+b"\0")
        prev = r(u, HEAD+4)
        w(u, prev, node)
        w(u, node, HEAD)
        w(u, node+4, prev)
        w(u, node+8, child)
        w(u, HEAD+4, node)
    call(u, int(EXPORTS["we_command_setup"], 16), SEL)
    if menu_id==20:
        return  # variable-height portrait buttons checked by test_roster_ui
    wings=207 if menu_id in (1,2,4,5,6,9,10,13,14,15) else 0
    expected=(64,244-wings,512,51+33*len(labels)+wings)
    for obj, rect in [(SEL, expected)] + [(button(i), box(i)) for i in range(len(labels))]:
        actual = tuple(r(u, obj+4+4*j) for j in range(4))
        assert actual == rect, (menu_id, hex(obj), actual, rect)
    assert r(u, SEL+0x40)==menu_id and r(u, SEL+0x3c)
    assert bool(r(u,button(0)+0x38))==bool(menu_id and menu_id != 18)
    if wings:
        assert bytes(u.mem_read(SEL+0x44,6))==bytes([254]*6)
        u.mem_write(SEL+0x44,bytes([255,3,0,255,1,0]))
    for i,v in enumerate([2000000,8500,1250]):w(u,0x46e5d8+4*i,v)


def check_hits(u, count):
    def hit(x, y):
        w(u, POINT, x)
        w(u, POINT+4, y)
        return call(u, 0x413b70, POINT, this=SEL)

    assert hit(63, 244) == 0 and hit(64, 244) == SEL
    if r(u,button(0)+0x38) and r(u,SEL+0x40)!=21:
        w(u,SEL+0x28,1)
        w(u,KEYBOARD+0x404+27*4,1)
        call(u,r(u,r(u,SEL)+8),this=SEL)
        assert r(u,SEL+0x2c)==0xffffffff and not r(u,SEL+0x28)
    else:
        # An unnumbered dialog leaves by its own exit row, or ignores Esc.
        words = ("닫기", "취소", "뒤로", "나중에", "보류", "돌아가기")
        rows = [bytes(u.mem_read(LABELS+256*i, 200)).split(b"\0")[0].decode("cp949") for i in range(count)]
        leave = [i for i, row in enumerate(rows) if row.startswith(words)]
        w(u, SEL+0x28, 1)
        w(u, SEL+0x2c, 77)
        w(u, KEYBOARD+0x404+27*4, 1)
        call(u, r(u, r(u, SEL)+8), this=SEL)
        if leave and r(u, SEL+0x40) in (0, 21):
            assert (r(u, SEL+0x2c), r(u, SEL+0x28)) == (leave[-1], 0), rows
        else:
            assert (r(u, SEL+0x2c), r(u, SEL+0x28)) == (77, 1), rows
        w(u, KEYBOARD+0x404+27*4, 0)
    for i in range(count):
        x, y, width, height = box(i)
        assert hit(x, y) == hit(x+width-1, y+height-1) == button(i)
        assert hit(x+width, y) == hit(x, y+height) == SEL
        w(u, SEL+0x28, 1)
        target = hit(x+width//2, y+height//2)
        assert target == button(i)
        call(u, 0x40ea50, this=target)
        assert r(u, target+0x3c)
        w(u, POINT+0x14, 2)
        call(u, 0x40e980, POINT, this=target)
        assert r(u, 0x4880e0) == target and r(u, target+0x40)
        w(u, POINT+0x14, 4)
        call(u, 0x40e980, POINT, this=target)
        assert not r(u, 0x4880e0) and not r(u, target+0x40)
        assert r(u, SEL+0x28) == 0 and r(u, SEL+0x2c) == i
        w(u, POINT+0x14, 0)
        hit(64, 244)
        call(u, 0x40ea50, this=target)
        assert not r(u, target+0x3c)

    if r(u, button(0)+0x38):
        for i in range(count):
            assert r(u, button(i)+0x38) == ord('1')+i
            other = (i+1) % count
            hit(*box(other)[:2])
            w(u, SEL+0x28, 1)
            w(u, SEL+0x2c, 0xffffffff)
            edge = KEYBOARD+0x404+4*(ord('1')+i)
            w(u, edge, 1)
            call(u, 0x413bf0, this=SEL)
            assert not r(u, edge)
            assert r(u, button(other)+0x3c) and not r(u, button(i)+0x3c)
            assert not r(u, SEL+0x28) and r(u, SEL+0x2c) == i
        edge = KEYBOARD+0x404+4*ord('6')
        w(u, edge, 1)
        hit(64, 244)
        w(u, SEL+0x28, 1)
        call(u, 0x413bf0, this=SEL)
        assert r(u, SEL+0x28) and r(u, edge)
        w(u, edge, 0)
        return True
    return False


def main(preview=None, title=None):
    u = fixture()
    jump = int(manifest["event_journal"]["command_setup_cell"], 16)
    assert r(u, jump) == int(EXPORTS["we_command_setup"], 16)
    scenes = {1:122, 2:122, 3:121, 4:60, 5:120, 6:121, 9:80, 10:122, 13:80, 14:80, 15:124, 16:15, 17:26, 18:60, 19:80, 21:26, 0:26}

    def draw(name=None):
        u.mem_write(BITS, background)
        limits = tuple(r(u, SURFACE+i) for i in (0x54, 0x58, 0x5c, 0x60))
        call(u, int(EXPORTS["we_command_draw"], 16), SEL)
        data = bytes(u.mem_read(BITS, len(background)))
        assert limits == tuple(r(u, SURFACE+i) for i in (0x54, 0x58, 0x5c, 0x60))
        left, top, right, bottom = limits
        for y in range(480):
            line = y*PITCH
            a, b = (left, right+1) if top <= y <= bottom else (0, 0)
            assert data[line:line+a] == background[line:line+a], y
            assert data[line+b:line+PITCH] == background[line+b:line+PITCH], y
        if name and preview:
            image = Image.frombytes("P", (PITCH, 480), data).crop((0, 0, 640, 480))
            image.putpalette((ROOT / "extracted/Data.pak/steel.pal").read_bytes()[:768])
            image.save(preview / f"{name}.png")
        return data

    if preview:
        preview.mkdir(exist_ok=True, parents=True)
    keys_checked = False
    for menu_id, (label, labels) in MENUS.items():
        background = backdrop(scenes[menu_id])
        menu(u, menu_id, title or label, labels)
        base = draw(f"menu-{menu_id}")
        assert base != background
        keys_checked |= check_hits(u, len(labels))
        if menu_id == 1:
            for i in range(5):
                w(u, button(i)+0x3c, 1)
                hover = draw("hover" if i == 1 else None)
                y = box(i)[1]
                row = slice(y*PITCH, (y+32)*PITCH)
                assert hover[row] != base[row], ("hover", i)
                w(u, button(i)+0x40, 1)
                pressed = draw("pressed" if i == 1 else None)
                assert pressed[row] != hover[row], ("pressed", i)
                w(u, button(i)+0x3c, 0)
                w(u, button(i)+0x40, 0)
            assert draw() == base
            for offset, limit in [(0x54, 153), (0x58, 302), (0x5c, 429), (0x60, 383)]:
                saved = r(u, SURFACE+offset)
                w(u, SURFACE+offset, limit)
                draw()
                w(u, SURFACE+offset, saved)
    assert keys_checked, "No recognized menu had number shortcuts"
    print("PASS command UI: geometry, mouse, numeric keys, hover, press, clip, native font rendering")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", type=Path)
    parser.add_argument("--title")
    main(**vars(parser.parse_args()))
