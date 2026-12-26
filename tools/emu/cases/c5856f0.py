"""0x5856F0 IcewindMisc::CreateEffectPortraitIcon(CGameObject*, DWORD,
DWORD, BYTE, DWORD) -> CGameEffect* [static].

PortraitIcon-effect factory; same skeleton as CreateEffectSTR
(c5855b0)/CreateEffectHitPoints (c5858d0):
  1. ClearItemEffect(&effect, 0x8E /*PortraitIcon*/, call 0x4A2E00 at
     0x5856FF) -- real on both sides.
  2. ITEM_EFFECT fills (exe): arg2 dwFlags -> +0x08 (0x58570E/0x58571A
     via [esp+0x58]), arg3 duration -> +0x0E dword (0x585716/0x585722
     via [esp+0x5C]), arg4 spellLevel low byte -> +0x03 (0x58570A
     mov cl,[esp+0x60] -> 0x585712 mov [esp+0x23]), arg5 savingThrow
     -> +0x24 (0x58571E/0x585734 via [esp+0x64]), targetType = 2 ->
     +0x02 (0x585752 mov byte [esp+0x32],2), durationType = word
     [0x8491A8] (0) -> +0x0C UNCONDITIONALLY (0x585704/0x585726 -- no
     duration gate, unlike 0x5858FC).
  3. two CPoint(-1,-1)-shaped -1 dwords (`or eax,-1` 0x58572B) and
     DecodeEffect 0x48C800 at 0x585757 with FOUR stack pushes
     (0x585732/0x585733/0x58574C/0x585751) -- real on both sides; the
     decoded block's bytes are the compared surface (full arg -> field
     pin via distinct sentinels).  Caller's `add esp,0x18` (0x585762)
     = 4 pushes + ClearItemEffect's 8 cdecl leftovers.
  4. tail 0x58575C..87: pObject read late ([esp+0x64]); GetPos vcall
     [vt+0x1C] -> m_source pair (+0x7C/+0x80), m_id DIRECT
     [pObject+0x5C] -> m_sourceID (+0x10C), `or [esi+0x58], 1`
     (m_flags bit 0).  Bare `ret` (cdecl); every other vtable slot a
     named noreturn tripwire.

Fixture: fake CGameObject blob with synthetic vtable (GetPos hook at
the exe's slot +0x1C both sides), operator new returns a fixed planted
block, ClearItemEffect + DecodeEffect run REAL.  Return contract: the
decoded CGameEffect* (blk anchor, normalized).
"""

import struct

CASE = {
    'name': 'IcewindMisc::CreateEffectPortraitIcon',
    'short': 'CreateEffectPortraitIcon',
    'exe': 0x5856F0,
    'ours': ('map', '?CreateEffectPortraitIcon@IcewindMisc@@'
                    'SAPAVCGameEffect@@PAVCGameObject@@IIEI@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x200,         # fake CGameObject blob: spans the m_id read
    'members': (),
    'field_mapped': False,
    'returns': 'ptr',
    'vptr_norm': True,          # DecodeEffect ctor stores each side's vtable
    'extra': {
        'clr_orig': 0x4A2E00,   # CGameEffect::ClearItemEffect
        'clr_ours': ('map', '?ClearItemEffect@CGameEffect@@'
                            'SAXPAUItem_effect_st@@G@Z'),
        'nw_orig': 0x7FC95B,    # operator new
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'del_orig': 0x7FC984,   # operator delete (insurance; not on path)
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'mset_ours': ('import', 'memset'),      # ours-only inline plumbing
        'mcpy_ours': ('import', 'memcpy'),
    },
}

_EXE_OFFS = {'id': 0x5C}        # CGameObject::m_id (direct read 0x58577A)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    pobj = blk_alloc(0x200)     # fake CGameObject (arg1, this-anchor)
    vt = blk_alloc(0x40)        # its synthetic vtable
    pos = blk_alloc(8)          # GetPos result CPoint
    efx = blk_alloc(0x200)      # operator new result = decoded effect
    cells = blk_alloc(0x14)     # the 5 scalar arg cells
    POSV, TRIPV = STUB_PAGE + 0x400, STUB_PAGE + 0x440

    if side == 'ours':
        import layout
        from pathlib import Path
        o_id = layout.our_offsets(Path(pe.path).with_suffix('.pdb'),
                                  'CGameObject')['m_id'][0]
    else:
        o_id = _EXE_OFFS['id']

    m = Machine(side, pe, addrs[side], 'cdecl', pobj, 0x200,
                [('pObject', cells + 0x00, 4, 'val'),
                 ('dwFlags', cells + 0x04, 4, 'val'),
                 ('duration', cells + 0x08, 4, 'val'),
                 ('spellLevel', cells + 0x0C, 4, 'val'),
                 ('savingThrow', cells + 0x10, 4, 'val')])

    for i, val in enumerate((pobj, inp['dwFlags'], inp['duration'],
                             inp['spellLevel'], inp['savingThrow'])):
        m.uc.mem_write(cells + 4 * i, pack('<I', val & 0xFFFFFFFF))

    # fake CGameObject: synthetic vtable at the EXE's slot indices on both
    # sides (slot 7 = GetPos, rest tripwires) and the m_id sentinel.
    m.uc.mem_write(pobj, pack('<I', vt))
    m.uc.mem_write(pobj + o_id, pack('<I', 0x51D3AD5))
    for k in range(16):
        m.uc.mem_write(vt + 4 * k, pack('<I', TRIPV))
    m.uc.mem_write(vt + 0x1C, pack('<I', POSV))
    m.uc.mem_write(pos, pack('<ii', 0x321, 0x765))

    # ClearItemEffect + DecodeEffect NOT stubbed: both sides run their
    # real bodies (see c585440 for why a ret-only stub faults).
    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': POSV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': pos}})
    m.add_stub({'name': 'CGameObject::vtable-unhooked-slot', 'kind': 'code',
                'addr': TRIPV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'noreturn': True})
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['nw_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': efx}})
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['mset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True, 'default': {'ret': 0}})
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['mcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True, 'default': {'ret': 0}})
    return m


_BASE = dict(dwFlags=0xDEADBEEF, duration=0x77, spellLevel=3,
             savingThrow=0x51)

SETS = {k: dict(_BASE, **v) for k, v in {
    # base: every arg nonzero -- each field gets its own sentinel and the
    # unconditional durationType 0 (word [0x8491A8]) store is pinned by
    # the s2-zero arm below.
    's1-base':    dict(),
    # zero arm: whole effect block zero except the fixed fills.
    's2-zero':    dict(dwFlags=0, duration=0, spellLevel=0, savingThrow=0),
    # sentinels with masking pins: spellLevel low-byte-only, negatives
    # dword-masked, duration dword store.
    's3-variant': dict(dwFlags=0x12345, duration=0x1FFFF, spellLevel=0xFF,
                       savingThrow=-0x40),
}.items()}
