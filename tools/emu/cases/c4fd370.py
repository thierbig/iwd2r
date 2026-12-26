"""0x4FD370 CMessageDoorStatus::CMessageDoorStatus(pDoor, caller, target).

Evidence docs/evidence/4FD370.md: thiscall ret 0xc (pDoor, caller,
target), no callees -- the whole body is inline field copies.  Shape (exe
0x4FD370 vs ours src/CMessage.cpp 13942): base CMessage(caller, target)
(vptr + m_targetId +4 + m_sourceId +8), then the pDoor guard:
- pDoor != 0: m_dwFlags (+0xC) = [pDoor+0x5C4]; m_trapDetected (+0x10,
  word) = word [pDoor+0x64E]; m_trapActivated (+0x12, word) = word
  [pDoor+0x64C]; m_bOpen (+0x14, byte) = byte [pDoor+0x5C4] & 1.
- pDoor == 0: all four fields zeroed.
Matches ours CGameDoor offsets exactly (m_dwFlags 0x5C4,
m_trapActivated 0x64C, m_trapDetected 0x64E -- src/CGameDoor.h), and
ours' member order m_dwFlags/m_trapDetected/m_trapActivated/m_bOpen
(src/CMessage.h 957-960, pack(2), byte at +0x14).  ours resolves the
three door offsets live via layout.our_offsets(pdb, 'CGameDoor'); the
exe literals 0x5C4/0x64C/0x64E are pinned here and prove the parity
when the same planted door bytes show up in this on both sides.

Comparison surface:
- base CMessage(caller, target): the exe inlines it; ours calls the real
  base ctor (extra out-of-line vtbl store at this+0) -- zapped by
  vptr_norm on both sides, same stores of caller/target.  Expect
  EQUAL(state) (c4fb3c0 precedent), not plain EQUAL.
- no stubs at all: the exe lists no callees and ours' base ctor runs
  natively, so any stray call on either side errors the set instead of
  silently comparing zeros (regression tripwire).

Sets: plain (bOpen=1), wide-flags (0x8000ABCD -- bOpen still 1, proves
the &1 byte read not a full-byte copy), closed (bit0 clear -> bOpen=0),
null-door (pDoor NULL, caller/target nonzero so the base-ctor stores
still run; all four fields zero).  Vacuity: m_bOpen flips 1/0 across
plain/closed and the whole field source flips between door data and
zeros on null-door (visible with --verbose).

SEEDS: caller/target stay above ours' image span (c4fb3c0 lesson --
vptr_norm zaps any this/heap write whose VALUE lands inside that side's
image span).
"""

import struct

CASE = {
    'name': 'CMessageDoorStatus::CMessageDoorStatus',
    'short': 'door-status ctor: base(caller,target) + flag/trap field copies, NULL guard',
    'exe': 0x4fd370,
    'ours': 'CMessageDoorStatus::CMessageDoorStatus',
    'convention': 'thiscall',
    'this_class': 'CMessageDoorStatus',
    'this_size': 0x16,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {},
    'returns': 'void',
}

# Exe-side CGameDoor offsets (exe literals are legal; ours-side twins come
# from layout at build time).
DOOR_FLAGS_ORIG = 0x5C4     # CGameDoor::m_dwFlags
DOOR_TACT_ORIG = 0x64C      # CGameDoor::m_trapActivated
DOOR_TDET_ORIG = 0x64E      # CGameDoor::m_trapDetected


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    pack = struct.pack
    if inp['door_null']:
        door = None
        door_cell = blk_alloc(4)
        blocks = [('pDoor', door_cell, 4, 'val')]
    else:
        door_cell = None
        door = blk_alloc(0x700)
        blocks = [('pDoor', door, 4, 'ref')]
    caller = blk_alloc(4)
    target = blk_alloc(4)
    blocks += [('caller', caller, 4, 'val'),
               ('target', target, 4, 'val')]
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, blocks)
    if inp['door_null']:
        m.uc.mem_write(door_cell, pack('<I', 0))
    else:
        if side == 'ours':
            import layout
            pdb = Path(pe.path).with_suffix('.pdb')
            off = layout.our_offsets(pdb, 'CGameDoor')
            r_flags = off['m_dwFlags'][0]
            r_tact = off['m_trapActivated'][0]
            r_tdet = off['m_trapDetected'][0]
        else:
            r_flags, r_tact, r_tdet = (DOOR_FLAGS_ORIG, DOOR_TACT_ORIG,
                                       DOOR_TDET_ORIG)
        m.uc.mem_write(door + r_flags, pack('<I', inp['flags']))
        m.uc.mem_write(door + r_tact, pack('<H', inp['tact']))
        m.uc.mem_write(door + r_tdet, pack('<H', inp['tdet']))
    m.uc.mem_write(caller, pack('<I', inp['caller']))
    m.uc.mem_write(target, pack('<I', inp['target']))
    return m


SETS = {
    'plain': dict(flags=0x00000001, tdet=0xBEEF, tact=0xCAFE,
                  caller=0x22222222, target=0x33333333, door_null=False),
    'wide-flags': dict(flags=0x8000ABCD, tdet=0x1234, tact=0x5678,
                       caller=0x11111111, target=0x77777777,
                       door_null=False),
    'closed': dict(flags=0x00000002, tdet=0x0001, tact=0x0002,
                   caller=0x66666666, target=0x55555555, door_null=False),
    'null-door': dict(flags=0x00000001, tdet=0xBEEF, tact=0xCAFE,
                      caller=0x44444444, target=0x22224444, door_null=True),
}
