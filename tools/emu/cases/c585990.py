"""0x585990 IcewindMisc::CreateEffectImmunitySpell(CGameObject*, const
BYTE* res, DWORD dwFlags, DWORD duration, BYTE spellLevel, BYTE
targetType) -> CGameEffect* [static].

Immunity-to-spell factory; CreateEffectHitPoints (c5858d0) shape with
the resref copy added and the duration gate gone:
  1. ClearItemEffect(&effect /*esp0-0x30*/, 0xce
     /*CGAMEEFFECT_IMMUNITYSPELL*/, call 0x4A2E00 at 0x58599F).
  2. ITEM_EFFECT fills: targetType arg6 byte -> +0x02 (0x5859B0),
     spellLevel arg5 byte -> +0x03 (0x5859CA), dwFlags arg3 -> +0x08
     (0x5859BB), durationType = word [0x8491A8] (0) UNCONDITIONAL ->
     +0x0C (0x5859C5 -- no gate, unlike HitPoints 0x5858FC), duration
     arg4 -> +0x0E (0x5859D8), savingThrow = 0 -> +0x24 (0x585A04).
  3. _strncpy 0x7E83A0 (call 0x5859DC, push 8): dest = effect.res
     +0x14, src = arg2 res ptr, n = RESREF_SIZE.  Stubbed 'copy' both
     sides (exe code site 0x7E83A0, ours IAT import); every set seeds
     exactly 8 nonzero src bytes so copy == strncpy (dest pre-zeroed
     by ClearItemEffect, so the null-fill tail is moot too).
  4. two CPoint(-1,-1) temps (`or eax,-1` 0x5859E1) and DecodeEffect
     call 0x48C800 at 0x585A0C -- run REAL on both sides: the decoded
     CGameEffect block is the compared surface (full arg -> field pin
     via distinct sentinels, including the 8 resref bytes).
  5. tail 0x585A11..32: pObject read LATE (arg1), GetPos vcall
     [vt+0x1C] -> m_source (+0x7C/+0x80), m_id DIRECT [pObject+0x5C]
     -> m_sourceID (+0x10C).  NO `or [esi+0x58], 1` here (unlike
     HitPoints) -- matches our body; every other vtable slot a named
     noreturn tripwire.

Fixture: fake CGameObject blob with synthetic vtable (GetPos hook at
the exe's slot +0x1C both sides), operator new returns a fixed planted
block (size arg masked), ClearItemEffect + DecodeEffect + strncpy run
real-equivalent on both sides.  Return contract: decoded CGameEffect*
(blk anchor, normalized).
"""

import struct

CASE = {
    'name': 'IcewindMisc::CreateEffectImmunitySpell',
    'short': 'CreateEffectImmunitySpell',
    'exe': 0x585990,
    'ours': ('map', '?CreateEffectImmunitySpell@IcewindMisc@@'
                    'SAPAVCGameEffect@@PAVCGameObject@@PBEIIEE@Z'),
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
        'strn_orig': 0x7E83A0,  # exe CRT _strncpy (call 0x5859DC)
        'strn_ours': ('import', 'strncpy'),
        'mset_ours': ('import', 'memset'),      # ours-only inline plumbing
        'mcpy_ours': ('import', 'memcpy'),
    },
}

_EXE_OFFS = {'id': 0x5C}        # CGameObject::m_id (direct read 0x585A2F)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    pobj = blk_alloc(0x200)     # fake CGameObject (arg1, this-anchor)
    vt = blk_alloc(0x40)        # its synthetic vtable
    pos = blk_alloc(8)          # GetPos result CPoint
    res = blk_alloc(8)          # arg2: the 8-byte resref bytes
    efx = blk_alloc(0x200)      # operator new result = decoded effect
    cells = blk_alloc(0x18)     # the 6 scalar arg cells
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
                 ('res', cells + 0x04, 4, 'val'),
                 ('dwFlags', cells + 0x08, 4, 'val'),
                 ('duration', cells + 0x0C, 4, 'val'),
                 ('spellLevel', cells + 0x10, 4, 'val'),
                 ('targetType', cells + 0x14, 4, 'val')])

    for i, val in enumerate((pobj, res, inp['dwFlags'], inp['duration'],
                             inp['spellLevel'], inp['targetType'])):
        m.uc.mem_write(cells + 4 * i, pack('<I', val & 0xFFFFFFFF))
    r = inp['res']
    m.uc.mem_write(res, bytes(b if isinstance(b, int) else ord(b)
                              for b in r))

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
    m.add_stub({'name': 'strncpy', 'kind': 'code' if side == 'orig'
                else 'iat', 'addr': addrs['strn_' + side],
                'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'action': 'copy',
                'inline_ok': True, 'default': {'ret': 0}})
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


_BASE = dict(res=b'RESREF01', dwFlags=0x21, duration=0x77,
             spellLevel=2, targetType=3)

SETS = {k: dict(_BASE, **v) for k, v in {
    # plain path: nonzero duration still takes durationType 0 (no gate).
    's1-base':      dict(),
    # zero-everything variant with a distinct full-8-byte resref.
    's2-zero':      dict(res=b'IMMUNITY', dwFlags=0, duration=0,
                         spellLevel=0xFF, targetType=0),
    # sentinel variant through the same path (field-mapping pin).
    's3-variant':   dict(res=bytes(range(1, 9)), dwFlags=0xDEADBEEF,
                         duration=0x1FFFF, spellLevel=7, targetType=0xFF),
}.items()}
