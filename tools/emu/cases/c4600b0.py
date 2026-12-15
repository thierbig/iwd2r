"""0x4600B0 CGameAIBase::Wait(this)

Evidence docs/evidence/4600B0.md: if *(short*)(this+0x474)
(m_actionCount) == 0, *(int*)(this+0x52c) *= 0xf -- the first-run x15
stretch of the WAIT duration, signed 32-bit and allowed to wrap; then
the shared SmallWait tail: decrement this+0x52c, store it back, and
EAX = (hi16(new) << 16) | (1 if new > 0 else 0xFFFF)
(ACTION_INTERRUPTABLE vs ACTION_DONE; callers read the low word).

Expected behaviour is the exe's, including the multiply arm's wrap
edges: 0x11111112 x15 -> 0x0000000E, 0x11111111 x15 -> 0xFFFFFFFF
(done), 0x20000000 x15 -> 0xE0000000 -- a positive counter stretched
negative, so the stretched wait reports done.  The gate reads a SHORT
m_actionCount: zero takes the arm, negative does not.  'returns': 'u16'
for the AX-boundary width (see c4600f0).

Vanilla body: 0x4600B0 (callers 0x44E225, 0x72AA20, 0x72B1A3).  Ours:
map name CGameAIBase::Wait (src/CGameAIBase.h:101, SHORT return);
m_actionCount and m_curAction offsets from each side's layout.

MEASURED (NEEDS-STATE): every set is DIFF on origin/main 5d44912b5
after #249 packed CAIObjectType to 0x3C, but the divergence is still
a pre-existing compiled-layout one, not this port.  With CAIObjectType
packed, CAIAction is still unpacked: m_specificID rounds to 0xB8
against the exe's 0xB6, and CGameAIBase::m_curAction is 0x480 against
the exe's 0x476 -- the exe decrements [this+0x52C], ours [this+0x538].
run_case's field_map is member-base granular and cannot reconcile a
shift inside one member.  PR #310's pack(2) fixes for CGameObject /
CAIAction / CGameAIBase land both offsets on the exe values; against
the #310 head build (df5335d70) this case is 8/8 EQUAL(layout).  Flip
to trace when #310 merges.  The port itself is proven semantically
equal by an address-shimmed probe (each side seeded at its own true
dec target): u16 return and dec'd value identical on 8/8 sets,
including all three x15 wrap arms.
"""

import struct


CASE = {
    'name': 'CGameAIBase::Wait',
    'short': 'CGameAIBase::Wait',
    'exe': 0x4600B0,
    'ours': 'CGameAIBase::Wait',
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x598,
    'members': ('m_actionCount', 'm_curAction'),
    'field_mapped': True,
    'extra': {},
    'returns': 'u16',
}

SPECIFICID = 0xB6          # CAIAction::m_specificID, src/CAIAction.h:92


def build(side, inp, pe, addrs, ctx):
    import machine
    from machine import Machine, blk_alloc
    machine.BLK_PTR[0] = machine.BLK_LO          # same addresses on both sides
    off = ctx['off'][side]
    this = blk_alloc(0x598)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x598, [])
    m.set_this(off['m_curAction'] + SPECIFICID, struct.pack('<i', inp['counter']))
    m.set_this(off['m_actionCount'], struct.pack('<h', inp['count']))
    return m


SETS = {
    'set1-first-run-zero':  dict(counter=0, count=0),           # 0x15 = 0 -> -1 done
    'set2-first-run-1':     dict(counter=1, count=0),           # 15 -> 14 interruptable
    'set3-first-run-2':     dict(counter=2, count=0),           # 30 -> 29 interruptable
    'set4-mult-wrap-down':  dict(counter=0x11111112, count=0),  # x15 -> 0xE -> 13
    'set5-mult-wrap-neg':   dict(counter=0x11111111, count=0),  # x15 -> -1 -> -2 done
    'set6-mult-pos-to-neg': dict(counter=0x20000000, count=0),  # x15 -> 0xE0000000
    'set7-repeat-run':      dict(counter=5, count=7),           # gate false -> 4
    'set8-count-neg':       dict(counter=3, count=-3),          # SHORT != 0 -> 2
}
