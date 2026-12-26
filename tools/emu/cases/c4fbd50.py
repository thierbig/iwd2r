"""0x4FBD50 CMessageContainerStatus::Run().

    do {
        rc = game->objectArray.GetDeny(m_targetId, THREAD_ASYNCH,
                                       &pContainer, INFINITE);
    } while (rc == SHARED || rc == DENIED);      (0x4fbd8d/0x4fbd9a -> 0x4fbd54)
    if (rc == SUCCESS) {                         ([0x85186c]; jne 0x4fbdfb skips)
        pContainer->SetFlags(m_dwFlags);         (call 0x481750 @0x4fbdb1)
        pContainer->SetTrapActivated(m_trapActivated); (0x481760 @0x4fbdc1)
        pContainer->SetTrapDetected(m_trapDetected);   (0x481770 @0x4fbdd1)
        game->objectArray.ReleaseDeny(m_targetId, THREAD_ASYNCH, INFINITE);
                                                 (call 0x59a010 @0x4fbdf6)
    }                                            (no release on non-SUCCESS)

Receivers: object array = [0x8cf6dc]+0x1c54 -> lea ecx,[eax+0x372c]
(0x4fbd73 GetDeny / 0x4fbdf0 ReleaseDeny -- ours m_cObjectArray resolved
live, c4fbb50 game_shift pattern).  Status codes are exe .data bytes read
natively: SUCCESS [0x85186c]=0, SHARED [0x851870]=4, DENIED [0x851871]=5,
THREAD_ASYNCH [0x851873]=2 -- baked identically both sides.

VC6 slot reuse: &pContainer lives in the saved-esi slot (lea ecx,[esp+8]
@0x4fbd69, read back [esp+4]/[esp+8] between the setter calls) -- masked 0
like row 7's ppObj; the container reaches the setters as the stub's
write-through (writes [(2, [pobj])]) and the setter receiver, which is the
same pobj block address both sides.

The three CGameContainer setters are stubbed (fixture reads of Bart-owned
classes are fine; no fix lands in that lane).  WORD args are zero-extended
by the exe (xor cx/cx + mov cx,[esi+0x12]/[esi+0x10]) but ours codegen may
push stale upper halves -- masked 0xFFFF at declared width (Task 165).
Returns 'void'.
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54    # CInfGame* off CBaldurChitin (exe constant)
GAME_ARRAY_ORIG = 0x372C     # embedded object array (exe constant)

CASE = {
    'name': 'CMessageContainerStatus::Run',
    'short': 'ContainerStatus::Run',
    'exe': 0x4FBD50,
    'ours': 'CMessageContainerStatus::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageContainerStatus',
    'this_size': 0x14,
    'members': ('m_targetId', 'm_sourceId', 'm_dwFlags', 'm_trapDetected',
                'm_trapActivated'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getdeny_orig': 0x599C70,
              'getdeny_ours': ('map',
                               '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'releasedeny_orig': 0x59A010,
              'releasedeny_ours': ('map',
                                   '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
              'setflags_orig': 0x481750,
              'setflags_ours': ('map', '?SetFlags@CGameContainer@@QAEXI@Z'),
              'setactive_orig': 0x481760,
              'setactive_ours': ('map',
                                 '?SetTrapActivated@CGameContainer@@QAEXG@Z'),
              'setdetected_orig': 0x481770,
              'setdetected_ours': ('map',
                                   '?SetTrapDetected@CGameContainer@@QAEXG@Z')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_array = layout.our_offsets(
            pdb, 'CInfGame')['m_cObjectArray'][0]
        game_shift = GAME_ARRAY_ORIG - game_array
    else:
        chitin_game, game_array = CHITIN_GAME_ORIG, GAME_ARRAY_ORIG
        game_shift = 0
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x20)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)
    pobj = blk_alloc(0x78)      # CGameContainer stand-in, setters stubbed
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14, [])
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['m_sourceId'], struct.pack('<I', 0xFEEDFACE))  # never read
    m.set_this(off['m_dwFlags'], struct.pack('<I', inp['flags']))
    m.set_this(off['m_trapDetected'], struct.pack('<H', inp['detected']))
    m.set_this(off['m_trapActivated'], struct.pack('<H', inp['activated']))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    hit = {'writes': [(2, [pobj])], 'ret': 0}
    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['getdeny_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': hit if inp['hit'] else {'ret': 2},
          'arg_masks': [None, None, 0xFF, 0, None]}   # BYTE flag; &pContainer
                                                      # slot address per-image
    if inp.get('retry'):
        gd['rets'] = inp['retry']           # e.g. [5, 0]: DENIED then SUCCESS
    m.add_stub(gd)
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['releasedeny_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})   # BYTE flag (arg 1)
    m.add_stub({'name': 'CGameContainer::SetFlags', 'kind': 'code',
                'addr': addrs['setflags_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameContainer::SetTrapActivated', 'kind': 'code',
                'addr': addrs['setactive_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                'arg_masks': [None, 0xFFFF]})   # WORD param, dead upper half
    m.add_stub({'name': 'CGameContainer::SetTrapDetected', 'kind': 'code',
                'addr': addrs['setdetected_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                'arg_masks': [None, 0xFFFF]})
    return m


SETS = {
    # hit: three setters then ReleaseDeny
    'set1-hit': dict(targetId=0x4001, flags=0xA5A5A5A5, detected=0x1234,
                     activated=0x5678, hit=True, retry=()),
    # rc=2 (fail): no setters, no ReleaseDeny
    'set2-fail': dict(targetId=0x4002, flags=0xFFFFFFFF, detected=0xFFFF,
                      activated=0xFFFF, hit=False, retry=()),
    # DENIED once then SUCCESS (loop back to GetDeny)
    'set3-retry-denied': dict(targetId=-2, flags=0x80000000, detected=0x8000,
                              activated=0x7FFF, hit=True, retry=(5, 0)),
    # SHARED once then SUCCESS (the other retry code, 0x4fbd8d branch)
    'set4-retry-shared': dict(targetId=-3, flags=0x01020304, detected=0x0102,
                              activated=0x0304, hit=True, retry=(4, 0)),
    # all-zero fields, plain hit
    'set5-zero': dict(targetId=0, flags=0, detected=0, activated=0,
                      hit=True, retry=()),
}
