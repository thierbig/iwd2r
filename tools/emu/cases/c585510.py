"""0x585510 IcewindMisc::CreateEffectImmunityToBackstab(CGameObject*,
DWORD) -> CGameEffect* [static].

ImmunityToBackstab-effect factory; same skeleton as CreateEffectSTR
(c5855b0), 2 scalar args, NO spellLevel/savingThrow args (both fields
written as constants), and the tail CLEARS m_flags bit 0 instead of
setting it:
  1. ClearItemEffect(&effect, 0x11F /*ImmunityToBackstab*/, call
     0x4A2E00 at 0x58551F) -- real on both sides.
  2. ITEM_EFFECT fills (exe, esp=E-0x50 with the 2 call pushes live):
     arg2 DWORD duration -> +0x0E as a DWORD (0x58552B mov
     edx,[esp+0x58] / 0x585547 mov [esp+0x36] with 2 pushes live --
     4 bytes, spills into +0x10/+0x11, unlike the word stores of the
     duration-gated factories), spellLevel +0x03 = constant 0
     (0x58552F xor eax,eax / 0x585536 mov [esp+0x23],al), savingThrow
     +0x24 = constant 0 (0x58553A mov [esp+0x44],eax), durationType =
     word [0x8491A8] (0) -> +0x0C UNCONDITIONALLY (0x585524/0x585531).
  3. two CPoint(-1,-1)-shaped -1 dwords (`or eax,-1` 0x58553E; stores
     0x58554F/0x585553/0x585557/0x58555B -> E-0x40/E-0x38) and
     DecodeEffect 0x48C800 at 0x58556A with FOUR stack pushes
     (0x585545/0x585546/0x58555F/0x585564) -- real on both sides;
     targetType = 2 -> +0x02 (0x585565 mov byte [esp+0x32],2).
     Caller's `add esp,0x18` (0x585575).
  4. tail 0x58556F..596: pObject read late ([esp+0x64] at
     esp=E-0x60); GetPos vcall [vt+0x1C] (0x58557C) -> m_source pair
     (+0x7C/+0x80), m_id DIRECT [pObject+0x5C] -> m_sourceID
     (+0x10C), then `and dword [esi+0x58],0xFFFFFFFE` (0x585596)
     CLEARING m_flags bit 0.  Bare `ret` (cdecl); every other vtable
     slot a named noreturn tripwire.

Fixture: fake CGameObject blob with synthetic vtable (GetPos hook at
the exe's slot +0x1C both sides), operator new returns a fixed planted
block, ClearItemEffect + DecodeEffect run REAL.  Return contract: the
decoded CGameEffect* (blk anchor, normalized).
"""

import struct

CASE = {
    'name': 'IcewindMisc::CreateEffectImmunityToBackstab',
    'short': 'CreateEffectImmunityToBackstab',
    'exe': 0x585510,
    'ours': ('map', '?CreateEffectImmunityToBackstab@IcewindMisc@@'
                    'SAPAVCGameEffect@@PAVCGameObject@@I@Z'),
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

_EXE_OFFS = {'id': 0x5C}        # CGameObject::m_id (direct read 0x58558D)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    pobj = blk_alloc(0x200)     # fake CGameObject (arg1, this-anchor)
    vt = blk_alloc(0x40)        # its synthetic vtable
    pos = blk_alloc(8)          # GetPos result CPoint
    efx = blk_alloc(0x200)      # operator new result = decoded effect
    cells = blk_alloc(0x10)     # the 2 scalar arg cells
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
                 ('duration', cells + 0x04, 4, 'val')])

    for i, val in enumerate((pobj, inp['duration'])):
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


_BASE = dict(duration=0x77)

SETS = {k: dict(_BASE, **v) for k, v in {
    # base: duration nonzero.
    's1-base':    dict(),
    # zero: pins the unconditional durationType word [0x8491A8] store,
    # the constant-0 spellLevel/savingThrow and the m_flags-bit0 CLEAR.
    's2-zero':    dict(duration=0),
    # full-width sentinel: the +0x0E store is a DWORD (spills into
    # +0x10/+0x11) -- pins the store width against a word-only ours.
    's3-variant': dict(duration=0x1234567),
}.items()}
