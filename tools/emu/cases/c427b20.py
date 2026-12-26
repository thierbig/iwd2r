"""0x427B20 CBaldurEngine::CheckEnablePortaits(DWORD dwPanelId)
(ours src/CBaldurEngine.cpp:580, thiscall ret 4).

Differential contract, per the exe listing 0x427B20-0x427B5D: a
six-iteration loop (esi 0..5, unsigned `cmp esi, 6; jb` at 0x427B52)
that per iteration reads the g_pBaldurChitin global 0x8CF6DC
(0x427B2B), inlines GetObjectGame as [chitin+0x1C54] (0x427B31), and
inlines GetNumCharacters as `movsx ecx, word ptr [game+0x3846]`
(0x427B37 -- ours' static_assert pins offsetof(CInfGame,
m_nCharacters) == 0x3846); the exe never calls 0x453020 here.  The
bEnable compute is the unsigned compare at 0x427B40
(`cmp esi, ecx; sbb edx, edx; neg edx` = (DWORD)nPortrait <
(DWORD)(int)m_nCharacters, so a SHORT -1 count enables ALL six
portraits), fed with dwPanelId and nPortrait through the VIRTUAL
dispatch `call dword ptr [eax + 0x100]` at 0x427B4B -- EnablePortrait
(vtable slot +0x100) is row 9's verified body, stubbed here at its
body address on both sides.

Fixture (c428240 chitin seam + c427ac0 fake-vtable plant): fake
chitin pointer into the per-side global slot (exe 0x8CF6DC literal,
ours by map symbol), fake game constant at chitin+0x1C54 / ours' live
CBaldurChitin.m_pObjectGame (PDB), the 16-bit m_nCharacters planted
at game+0x3846 (exe) / ours' live CInfGame.m_nCharacters (PDB), and a
fake engine vtable at this+0 with slot +0x100 = the per-side
EnablePortrait address (pre-run plants are unrecorded).  ours'
GetNumCharacters (0x638C90 in our build) may be called or inlined
depending on the optimizer: the inline_ok stub covers the called
case without polluting the compared lane (the exe side is inlined and
never fires it).  SETS drive the count through the compare seams:
chars6 (all enabled), chars3 (first three enabled), chars0 (all
disabled), neg (SHORT -1 -> movsx 0xFFFFFFFF -> ALL enabled by the
unsigned compare).  The compared lane is the ordered EnablePortrait
sequence -- exactly six calls with (panel, nPortrait, bEnable).
All four sets must come out EQUAL.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurEngine::CheckEnablePortaits',
    'short': 'CheckEnablePortaits',
    'exe': 0x427B20,
    'ours': ('map', '?CheckEnablePortaits@CBaldurEngine@@UAEXI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurEngine',
    'this_size': 0x2000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'ep': 0x427AC0,     # exe EnablePortrait body (vtable slot +0x100)
        'ep_ours': ('map', '?EnablePortrait@CBaldurEngine@@UAEXIIH@Z'),
        'gn': 0x453020,     # exe CInfGame::GetNumCharacters (inlined here)
        'gn_ours': ('map', '?GetNumCharacters@CInfGame@@QAEFXZ'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}

EXE_GAME_IN_CHITIN = 0x1C54     # exe [ecx + 0x1C54] at 0x427B31
EXE_NCHARS = 0x3846             # exe movsx word [edx + 0x3846] at 0x427B37
EXE_EP_SLOT = 0x100             # exe call [eax + 0x100] at 0x427B4B


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    pid = blk_alloc(4)
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x3900)    # fake CInfGame: exe derefs word [+0x3846]
    vt = blk_alloc(0x110)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('pid', pid, 4, 'val')])
    w = m.uc.mem_write
    w(pid, struct.pack('<I', inp['pid']))

    # chitin seam (c428240): global slot per side, fake game block at
    # the live m_pObjectGame offset, 16-bit m_nCharacters per side
    # (exe 0x3846 literal; ours live from the PDB, never pinned)
    game_rel = EXE_GAME_IN_CHITIN
    nchars_rel = EXE_NCHARS
    if side == 'ours':
        import layout
        game_rel = (layout.our_offsets(pdb, 'CBaldurChitin')
                    ['m_pObjectGame'][0])
        nchars_rel = (layout.our_offsets(pdb, 'CInfGame')
                      ['m_nCharacters'][0])
    w(addrs['chitin_orig' if side == 'orig' else 'chitin_ours'],
      struct.pack('<I', chitin))
    w(chitin + game_rel, struct.pack('<I', game))
    w(game + nchars_rel, struct.pack('<H', inp['chars']))
    # engine vtable: slot +0x100 dispatches to the per-side
    # EnablePortrait body
    w(this, struct.pack('<I', vt))
    w(vt + EXE_EP_SLOT, struct.pack('<I', a('ep')))

    # EnablePortrait (row 9's verified body) stubbed at its body
    # address: the compared lane is the ordered six-call sequence
    m.add_stub({'name': 'CBaldurEngine::EnablePortrait', 'kind': 'code',
                'addr': a('ep'), 'conv': 'thiscall', 'nargs': 3,
                'pop': 12, 'arg_masks': [None, None, None, None]})
    # GetNumCharacters: exe inlines it (movsx word [game+0x3846]);
    # ours may call the real body -- inline_ok keeps that call out of
    # the compared lane either way
    m.add_stub({'name': 'CInfGame::GetNumCharacters', 'kind': 'code',
                'addr': a('gn'), 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'arg_masks': [None], 'inline_ok': True,
                'default': {'ret': inp['chars']}})
    return m


SETS = {
    'chars6': dict(pid=2, chars=6),
    'chars3': dict(pid=2, chars=3),
    'chars0': dict(pid=2, chars=0),
    'neg': dict(pid=2, chars=0xFFFF),
}
