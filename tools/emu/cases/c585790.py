"""0x585790 IcewindMisc::CreateEffectDisplayString(CGameObject*, int,
BYTE, DWORD) -> CGameEffect* [static].

DisplayString-effect factory; same skeleton as CreateEffectSTR
(c5855b0):
  1. ClearItemEffect(&effect, 0x8B /*DisplayString*/, call 0x4A2E00
     at 0x58579F) -- real on both sides.
  2. ITEM_EFFECT fills (exe, esp=E-0x50 with the 2 call pushes live):
     arg2 int -> effectAmount +0x04 (0x5857AA mov edx,[esp+0x58] /
     0x5857B2 mov [esp+0x24]), arg3 BYTE low byte -> spellLevel +0x03
     (0x5857AE mov cl,[esp+0x5C] / 0x5857C3 mov [esp+0x27] with the
     third push live), arg4 DWORD -> savingThrow +0x24 (0x5857C7 mov
     ecx,[esp+0x64] / 0x5857E0 mov [esp+0x4C]), durationType = word
     [0x8491AA] (1) -> +0x0C UNCONDITIONALLY (0x5857A4/0x5857B6 -- no
     HitPoints-style duration gate).
  3. two CPoint(-1,-1)-shaped -1 dwords (`or eax,-1` 0x5857C0; stores
     0x5857CC/0x5857D0/0x5857D4/0x5857D8 -> E-0x40/E-0x38) and
     DecodeEffect 0x48C800 at 0x5857EF with FOUR stack pushes
     (0x5857BF/0x5857CB/0x5857E4/0x5857E9) -- real on both sides;
     targetType = 2 -> +0x02 (0x5857EA mov byte [esp+0x32],2).
     Caller's `add esp,0x18` (0x5857FA) = 4 pushes + ClearItemEffect's
     8 cdecl leftovers.
  4. tail 0x5857F4..81B: pObject read late ([esp+0x64] at
     esp=E-0x60); GetPos vcall [vt+0x1C] (0x585801) -> m_source pair
     (+0x7C/+0x80), m_id DIRECT [pObject+0x5C] -> m_sourceID
     (+0x10C).  NO `or [esi+0x58],1` flag store here.  Bare `ret`
     (cdecl); every other vtable slot a named noreturn tripwire.

Fixture: fake CGameObject blob with synthetic vtable (GetPos hook at
the exe's slot +0x1C both sides), operator new returns a fixed planted
block, ClearItemEffect + DecodeEffect run REAL.  Return contract: the
decoded CGameEffect* (blk anchor, normalized).
"""

import struct

CASE = {
    'name': 'IcewindMisc::CreateEffectDisplayString',
    'short': 'CreateEffectDisplayString',
    'exe': 0x585790,
    'ours': ('map', '?CreateEffectDisplayString@IcewindMisc@@'
                    'SAPAVCGameEffect@@PAVCGameObject@@HEI@Z'),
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

_EXE_OFFS = {'id': 0x5C}        # CGameObject::m_id (direct read 0x585812)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    pobj = blk_alloc(0x200)     # fake CGameObject (arg1, this-anchor)
    vt = blk_alloc(0x40)        # its synthetic vtable
    pos = blk_alloc(8)          # GetPos result CPoint
    efx = blk_alloc(0x200)      # operator new result = decoded effect
    cells = blk_alloc(0x10)     # the 4 scalar arg cells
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
                 ('effectAmount', cells + 0x04, 4, 'val'),
                 ('byte03', cells + 0x08, 4, 'val'),
                 ('savingThrow', cells + 0x0C, 4, 'val')])

    for i, val in enumerate((pobj, inp['effectAmount'], inp['byte03'],
                             inp['savingThrow'])):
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


_BASE = dict(effectAmount=0x15, byte03=3, savingThrow=0x51)

SETS = {k: dict(_BASE, **v) for k, v in {
    # base: every arg nonzero -- each field gets its own sentinel.
    's1-base':    dict(),
    # zero: pins the unconditional durationType word [0x8491AA] store
    # and the arg-independent targetType 2 / CPoint(-1,-1) locals.
    's2-zero':    dict(effectAmount=0, byte03=0, savingThrow=0),
    # sentinels with truncation + masking pins: effectAmount negative
    # (dword store), savingThrow full dword, byte03 low-byte-only.
    's3-variant': dict(effectAmount=-0x40, byte03=0xFF,
                       savingThrow=0x1234567),
}.items()}
