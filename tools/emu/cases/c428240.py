"""0x428240 CBaldurEngine::UpdateCharacterStatus(LONG nCharacterId)
(ours src/CBaldurEngine.cpp:743, thiscall ret 4).

Differential contract, per the exe listing 0x428240-0x428296: the
body reads the g_pBaldurChitin global 0x8CF6DC (0x428240) and inlines
GetObjectGame as [eax+0x1C54] (0x428246); NULL pGame fires the
CUtil::UtilAssert 0x780C00 noreturn tripwire at 0x428260 (line 0x10B1,
pExpr "pGame != NULL" 0x8A76D0, pFile the same VC6 __FILE__
CBaldurChitin.cpp artifact -- file/line masked, pExpr compared by
content).  Then CInfGame::GetCharacterPortraitNum 0x5AF4E0 at
0x42826F (thiscall(pGame, nCharacterId), SHORT in AX) guarded by the
16-bit sign test at 0x428274 (`test ax, ax; jl 0x428295`), and on
non-negative CInfGame::UpdatePortrait 0x5AF360 at 0x428290 with
(nPortrait, 1).  The cmp at 0x428285 (chitin +0x3C4 vs +0x1C88) sets
flags only -- no jcc follows, no writes -- so it is invisible to every
compared lane (write-seq, final_state, calls, ret) as long as its two
reads do not fault: the fake chitin blk is 0x2000 bytes, covering
+0x1C8C.

Fixture (c405f60/c4c83f0 chitin seam): plant the fake chitin pointer
into the per-side global slot (exe 0x8CF6DC literal, ours resolved by
map symbol ?g_pBaldurChitin@@3PAVCBaldurChitin@@A) and the fake game
constant into chitin+0x1C54 / ours' live CBaldurChitin.m_pObjectGame
(PDB, never pinned).  Both CInfGame callees are stubbed read-only
(CInfGame is Bart's lane; nothing there is edited).  SETS: on/zero
drive UpdatePortrait through the >= 0 boundary (2 and 0), neg drives
the jl skip (0xFFFF = SHORT -1), chitin-null fires the tripwire.
All four sets must come out EQUAL.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurEngine::UpdateCharacterStatus',
    'short': 'UpdateCharacterStatus',
    'exe': 0x428240,
    'ours': ('map', '?UpdateCharacterStatus@CBaldurEngine@@UAEXH@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurEngine',
    'this_size': 0x2000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'gcpn': 0x5AF4E0,   # exe CInfGame::GetCharacterPortraitNum
        'gcpn_ours': ('map',
                      '?GetCharacterPortraitNum@CInfGame@@QAEFH@Z'),
        'up': 0x5AF360,     # exe CInfGame::UpdatePortrait
        'up_ours': ('map', '?UpdatePortrait@CInfGame@@QAEXFI@Z'),
        'ua': 0x780C00,     # exe CUtil::UtilAssert (noreturn tripwire)
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}

EXE_GAME_IN_CHITIN = 0x1C54   # exe [eax + 0x1C54] at 0x428246


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    cid = blk_alloc(4)
    chitin = blk_alloc(0x2000)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('cid', cid, 4, 'val')])
    w = m.uc.mem_write
    w(cid, struct.pack('<I', inp['cid']))

    # pGame slot: exe reads chitin+0x1C54; ours reads its live
    # m_pObjectGame offset (never pinned).  chitin-null leaves it 0.
    game = 0x63000000
    game_rel = EXE_GAME_IN_CHITIN
    if side == 'ours':
        import layout
        game_rel = (layout.our_offsets(pdb, 'CBaldurChitin')
                    ['m_pObjectGame'][0])
    w(addrs['chitin_orig' if side == 'orig' else 'chitin_ours'],
      struct.pack('<I', chitin))
    if not inp.get('chitin_null'):
        w(chitin + game_rel, struct.pack('<I', game))

    # UtilAssert noreturn tripwire (c427ac0 shape): nLine/file/4th
    # masked, pExpr compared by content
    m.add_stub({'name': 'ua', 'kind': 'code', 'addr': a('ua'),
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0],
                'arg_cstr': [False, False, True, False],
                'noreturn': True, 'default': {'ret': 0}})
    # CInfGame::GetCharacterPortraitNum -- per-set SHORT result
    m.add_stub({'name': 'CInfGame::GetCharacterPortraitNum',
                'kind': 'code', 'addr': a('gcpn'), 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': inp['portrait']}})
    # CInfGame::UpdatePortrait(SHORT, DWORD) -- only reached when the
    # 16-bit sign test falls through (exe) / nPortrait >= 0 (ours)
    m.add_stub({'name': 'CInfGame::UpdatePortrait', 'kind': 'code',
                'addr': a('up'), 'conv': 'thiscall', 'nargs': 2,
                'pop': 8, 'arg_masks': [None, None, None]})
    return m


SETS = {
    'on': dict(cid=4, portrait=2),
    'zero': dict(cid=4, portrait=0),
    'neg': dict(cid=4, portrait=0xFFFF),
    'chitin-null': dict(cid=4, portrait=2, chitin_null=True),
}
