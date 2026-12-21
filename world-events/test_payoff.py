"""Walk the compiled month-end routine from revenue through the payroll write."""
from campaign_patch import DEBT_ADDR, MAGIC_ADDR, MAGIC
from test_expedition_native import (
    CASH, HOURS, PARENT, STOP, UC_HOOK_CODE, UC_X86_REG_EAX, UC_X86_REG_ECX,
    UC_X86_REG_EIP, UC_X86_REG_ESP, name, r, ready, ret, state, tp, w,
)

BALANCE = 0x46e5e4
SP = 0x13e0000


def fixture(debt, cash=1000000):
    u = ready()
    # Native wages of 10,000 with one 5% upkeep research tier.
    w(u, state(u)+16, 1 << 14)
    w(u, PARENT+0x50, tp(1))
    w(u, 0x48cbb4, 0)
    w(u, BALANCE, debt)
    for address, value in zip(CASH, (cash, 153, 277)):
        w(u, address, value)

    def external(u, pc, size, _):
        sp = u.reg_read(UC_X86_REG_ESP)
        if pc == 0x438670:
            assert u.reg_read(UC_X86_REG_ECX) == tp(1)
            u.reg_write(UC_X86_REG_EAX, 10000)
            ret(u)
        elif pc == 0x413d50:
            u.reg_write(UC_X86_REG_EAX, 0)
            ret(u, 4)
        elif pc == 0x442ad0:
            u.month.append(name(u, r(u, sp+4)))
            ret(u, 12)
        elif pc == 0x45056b:
            u.bill = (name(u, r(u, sp+8)), r(u, sp+12), r(u, sp+16), r(u, sp+20))
            ret(u)
        elif pc == 0x4498d0:
            u.month.append(('ending', r(u, 0x48d398)))
            ret(u, 8)
        elif pc == 0x4056d0:
            u.month.append('bank voice')
            ret(u, 16)
        elif pc == 0x442a20:
            ret(u, 12)
        elif pc == 0x430229:
            u.month.append('repayment')
            assert r(u, BALANCE) > 0, ('bank visit with no debt', u.month)
        elif pc in (0x4303e2, 0x430661):
            u.emu_stop()
    for pc in (0x438670, 0x413d50, 0x442ad0, 0x45056b, 0x4498d0, 0x4056d0,
               0x442a20, 0x430229, 0x4303e2, 0x430661):
        u.hook_add(UC_HOOK_CODE, external, begin=pc, end=pc)
    return u


def settle(u, choice=3, failure=False):
    u.month = []
    u.bill = None
    u.data.update(answers=[choice], selections=[])
    w(u, HOURS, r(u, HOURS)+720)
    u.reg_write(UC_X86_REG_ECX, PARENT)
    u.reg_write(UC_X86_REG_ESP, SP)
    u.emu_start(0x43016b, STOP, count=100000)
    assert u.reg_read(UC_X86_REG_EIP) == (0x430661 if failure else 0x4303e2)
    assert u.reg_read(UC_X86_REG_ESP) == SP-16
    assert [r(u, i) for i in CASH[1:]] == [153, 277]


u = fixture(100000)
settle(u)
assert u.month == ['bank voice', '올브라이트', 'repayment', ('ending', 0), '올브라이트', '비서'], u.month
assert r(u, DEBT_ADDR) == 1 and r(u, BALANCE) == 0
assert r(u, CASH[0]) == 890500 and u.bill[1:] == (9500, 100000, 109500), u.bill
for i in range(1, 4):
    settle(u)
    assert u.month == ['비서'] and not u.data['selections'], u.month
    assert r(u, CASH[0]) == 890500-i*9500 and r(u, BALANCE) == 0
    assert '급료' in u.bill[0] and '상환' not in u.bill[0] and u.bill[1:] == (9500, 0, 9500)
print('PASS full payoff, one ending, three months of wages without banker, menu or rebuke')

# A zero balance also works with a save predating the ending marker.
u = fixture(0, 9500)
settle(u, failure=True)
assert u.month == ['비서', ('ending', 2)] and not u.data['selections'], u.month
assert r(u, CASH[0]) == 0 and r(u, BALANCE) == 0
# A real balance remains payable even when the campaign marker is stale.
u = fixture(100000)
w(u, MAGIC_ADDR, MAGIC)
w(u, DEBT_ADDR, 1)
settle(u, 2)
assert u.month.count('올브라이트') == 2 and len(u.data['selections']) == 1
assert r(u, CASH[0]) == 940500 and 50000 < r(u, BALANCE) < 100000
u = fixture(41000000)
settle(u, 1, failure=True)
assert u.month == ['bank voice', '올브라이트', 'repayment', ('ending', 1)], u.month
print('PASS legacy zero balance, partial payment, interest, payroll bankruptcy and debt-limit ending')
