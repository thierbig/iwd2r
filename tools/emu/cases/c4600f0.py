"""0x4600F0 CGameAIBase::SmallWait(this)

Evidence docs/evidence/4600F0.md: loads the dword at this+0x52C
(m_curAction.m_specificID -- the WAIT action's remaining duration),
decrements it, stores it back; EAX = (hi16(new) << 16) | (1 if new > 0
else 0xFFFF).  No branch on m_actionCount -- that gate is Wait
0x4600B0's x15 arm, not SmallWait's.

Expected behaviour is the exe's: a signed dword decrement with the sign
test on the NEW value (set1 hits the 0 -> -1 DONE edge, set5 the most-
negative counter wrapping to the most-positive, set6 the most-positive).
The call-boundary return is the low word (callers read AX; the exe's
upper half is the deterministic hi16 of the counter while our SHORT
return leaves it to the codegen), so 'returns': 'u16'.  m_actionCount
(this+0x474) is seeded per set to prove it does not influence
SmallWait.

Vanilla body: 0x4600F0 (caller CGameAIBase::ExecuteAction 0x44DC10 at
0x44E6BB).  Ours: map name CGameAIBase::SmallWait -- SHORT return
(src/CGameAIBase.h:102), m_specificID at CAIAction+0xB6
(src/CAIAction.h:92); takes no stack args.

MEASURED (NEEDS-STATE): every set is DIFF on origin/main 5d44912b5
after #249 packed CAIObjectType to 0x3C, but the divergence is still
a pre-existing compiled-layout one, not this port.  With CAIObjectType
packed, CAIAction is still unpacked: m_specificID rounds to 0xB8
against the exe's 0xB6, and CGameAIBase::m_curAction is 0x480 against
the exe's 0x476 -- the exe decrements [this+0x52C], ours [this+0x538].
run_case's field_map is member-base granular and cannot reconcile a
shift inside one member.  PR #310's pack(2) fixes for CGameObject /
CAIAction / CGameAIBase land both offsets on the exe values; against
the #310 head build (df5335d70) this case is 7/7 EQUAL(layout).  Flip
to trace when #310 merges.  The port itself is proven semantically
equal by an address-shimmed probe (each side seeded at its own true
dec target): u16 return and dec'd value identical on 7/7 sets,
including the most-negative wrap.
"""

import struct


CASE = {
    'name': 'CGameAIBase::SmallWait',
    'short': 'CGameAIBase::SmallWait',
    'exe': 0x4600F0,
    'ours': 'CGameAIBase::SmallWait',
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
    'set1-counter-0':   dict(counter=0, count=0),            # -> -1, done
    'set2-counter-1':   dict(counter=1, count=5),            # -> 0, done
    'set3-counter-2':   dict(counter=2, count=5),            # -> 1, interruptable
    'set4-counter-neg': dict(counter=-1, count=5),           # -> -2, done
    'set5-counter-min': dict(counter=-0x80000000, count=5),  # -> 0x7FFFFFFF
    'set6-counter-max': dict(counter=0x7FFFFFFF, count=0),   # -> 0x7FFFFFFE
    'set7-count-neg':   dict(counter=3, count=-2),           # count must not matter
}
