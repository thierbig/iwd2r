"""0x5858D0 IcewindMisc::CreateEffectHitPoints(CGameObject*, int
effectAmount, DWORD duration, BYTE spellLevel, BYTE targetType)
-> CGameEffect* [static].

Hit-points-effect factory; same skeleton as CreateEffectDamage
(c585440) minus the sprite tail:
  1. ClearItemEffect(&effect /*esp0+0x10 pre-pushes*/, 0x12
     /*CGAMEEFFECT_HITPOINTS*/, call 0x4A2E00 at 0x5858DA).
  2. ITEM_EFFECT fills: targetType arg5 byte -> +0x06 (0x5858EB),
     effectAmount arg2 -> +0x04 (0x5858F3), dwFlags = 0 -> +0x08
     (0x585902), spellLevel arg4 byte -> +0x03 (0x5858FE).
  3. duration gate 0x5858FC: arg3 != 0 -> durationType = word
     [0x8491A8] (0) at 0x585916 + duration = arg3 -> +0x12; == 0 ->
     durationType = word [0x8491AA] (1) only (0x585908).
  4. numDice/diceSize/savingThrow zeroed by ClearItemEffect path
     (0x585928..0x585934 region: +0x1C/+0x20/+0x2C = 0).
  5. two CPoint(-1,-1) temps (`or eax,-1` 0x585934) and DecodeEffect
     call 0x48C800 at 0x585957 -- run REAL on both sides: the decoded
     block's field copy is the compared surface (full arg -> field
     pin via distinct sentinel values).
  6. tail 0x58595C..8E: pObject = arg1 read late; GetPos vcall
     [vt+0x1C] -> m_source pair (+0x7C/+0x80), m_id DIRECT
     [pObject+0x5C] -> m_sourceID (+0x10C), `or [esi+0x58], 1`
     (m_flags bit 0).  NO GetObjectType call, NO sub_5860F0 -- the
     c585440 sprite stubs are gone; every other vtable slot a named
     noreturn tripwire.

Fixture: fake CGameObject blob with synthetic vtable (GetPos hook at
the exe's slot +0x1C both sides), operator new returns a fixed planted
block (size arg masked), ClearItemEffect + DecodeEffect run REAL.
Return contract: the decoded CGameEffect* (blk anchor, normalized).
"""

import struct

CASE = {
    'name': 'IcewindMisc::CreateEffectHitPoints',
    'short': 'CreateEffectHitPoints',
    'exe': 0x5858D0,
    'ours': ('map', '?CreateEffectHitPoints@IcewindMisc@@'
                    'SAPAVCGameEffect@@PAVCGameObject@@HIEE@Z'),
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

_EXE_OFFS = {'id': 0x5C}        # CGameObject::m_id (direct read 0x58597A)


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
                 ('effectAmount', cells + 0x04, 4, 'val'),
                 ('duration', cells + 0x08, 4, 'val'),
                 ('spellLevel', cells + 0x0C, 4, 'val'),
                 ('targetType', cells + 0x10, 4, 'val')])

    for i, val in enumerate((pobj, inp['effectAmount'], inp['duration'],
                             inp['spellLevel'], inp['targetType'])):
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


_BASE = dict(effectAmount=0x15, duration=0x77, spellLevel=2, targetType=3)

SETS = {k: dict(_BASE, **v) for k, v in {
    # nonzero duration: durationType 0 arm + duration stored.
    's1-duration':   dict(),
    # zero duration: durationType 1 arm, duration NOT written.
    's2-instant':    dict(duration=0),
    # sentinel variant through the same path (field-mapping pin).
    's3-variant':    dict(effectAmount=-0x40, duration=0x1FFFF,
                          spellLevel=0xFF, targetType=0),
}.items()}
