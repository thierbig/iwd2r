"""0x585440 IcewindMisc::CreateEffectDamage(CGameObject*, DWORD dwFlags,
DWORD numDice, DWORD diceSize, LONG effectAmount, BYTE spellLevel,
DWORD savingThrow) -> CGameEffect* [static].

Damage-effect factory.  exe (0x585440..0x58552A, cdecl, 7 stack args,
callee pops nothing -- the caller cleans 0x18 in one batch at 0x5854C8,
so ClearItemEffect's two pushes stay live through the whole fill block
and the arg reads at [esp+0x58..0x70] are shifted by those 8 bytes):
  1. ClearItemEffect(&effect /*esp0-0x30*/, 12 /*CGAMEEFFECT_DAMAGE*/,
     call 0x4A2E00 at 0x585450).
  2. nine stack-struct fills into the ITEM_EFFECT at esp0-0x30:
     effectAmount arg5 -> +0x04 (0x585451), dwFlags arg2 -> +0x08
     (0x585455), spellLevel arg6 byte -> +0x03 (0x585459), numDice arg3
     -> +0x1C (0x585459..61), diceSize arg4 -> +0x20 (0x585469),
     durationType = word [0x8491AA] == 1 -> +0x10 (0x585471),
     savingThrow arg7 -> +0x2C (0x58548D), targetType = 2 -> +0x06
     (0x5854B0), duration = 0 -> +0x12 (0x5854B5).
  3. two CPoint(-1,-1) temps at esp0-0x38/-0x40 (`or eax,-1` fills) and
     DecodeEffect(&effect, &ptA, -1, &ptB) call 0x48C800 at 0x5854AC --
     run REAL on both sides: the decoded object's ctor field copy into
     the operator-new block is the compared surface (the whole
     Item_effect_st -> CGameEffect transfer, at the class offsets).
  4. pObject = [esp0+4] (arg1) read late at 0x5854C2; tail:
     GetPos vcall [vt+0x1C] -> m_source pair (+0x7C/+0x80), m_id read
     DIRECT [pObject+0x5C] (inlined GetId) -> m_sourceID (+0x10C),
     GetObjectType vcall [vt+0x4] cmp al,[0x84C507] (TYPE_SPRITE byte),
     and only on sprite: sub_5860F0(pObject, pEffect) call 0x5860F0.

Fixture: fake CGameObject blob as the Machine this-anchor with a
synthetic vtable -- GetPos hook at slot +0x1C and GetObjectType at slot
+0x4 are planted AT THE EXE'S SLOT INDICES on both sides, every other
slot a named noreturn tripwire, so a vtable-order divergence on ours is
a named termination, not a silent pass.  operator new returns a fixed
planted block (size arg masked: sizeof differs per side).  sub_5860F0
is a stub; its CALL PRESENCE per set is the sprite-gate observable.
All seven args are distinct sentinel values; the decoded block's field
values pin the full arg -> field mapping through the real decode.

Return contract: the decoded CGameEffect* (blk anchor, normalized).
"""

import struct

CASE = {
    'name': 'IcewindMisc::CreateEffectDamage',
    'short': 'CreateEffectDamage',
    'exe': 0x585440,
    'ours': ('map', '?CreateEffectDamage@IcewindMisc@@SAPAVCGameEffect@@'
                    'PAVCGameObject@@IIIHEI@Z'),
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
        'sub_orig': 0x5860F0,   # IcewindMisc::sub_5860F0 (sprite-only tail)
        'sub_ours': ('map', '?sub_5860F0@IcewindMisc@@'
                            'SAXPAVCGameSprite@@PAVCGameEffect@@@Z'),
        'nw_orig': 0x7FC95B,    # operator new
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'del_orig': 0x7FC984,   # operator delete (insurance; not on path)
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'mset_ours': ('import', 'memset'),      # ours-only inline plumbing
        'mcpy_ours': ('import', 'memcpy'),
    },
}

_EXE_OFFS = {'id': 0x5C}        # CGameObject::m_id (direct read 0x5854D2)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    pobj = blk_alloc(0x200)     # fake CGameObject (arg1, this-anchor)
    vt = blk_alloc(0x40)        # its synthetic vtable
    pos = blk_alloc(8)          # GetPos result CPoint
    efx = blk_alloc(0x200)      # operator new result = decoded effect
    cells = blk_alloc(0x1C)     # the 7 scalar arg cells
    POSV, GOTV, TRIPV = STUB_PAGE + 0x400, STUB_PAGE + 0x420, STUB_PAGE + 0x440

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
                 ('numDice', cells + 0x08, 4, 'val'),
                 ('diceSize', cells + 0x0C, 4, 'val'),
                 ('effectAmount', cells + 0x10, 4, 'val'),
                 ('spellLevel', cells + 0x14, 4, 'val'),
                 ('savingThrow', cells + 0x18, 4, 'val')])

    # arg cells ('val' mode pushes the CONTENT; the pObject cell carries
    # the blob pointer itself)
    for i, val in enumerate((pobj, inp['dwFlags'], inp['numDice'],
                             inp['diceSize'], inp['effectAmount'],
                             inp['spellLevel'], inp['savingThrow'])):
        m.uc.mem_write(cells + 4 * i, pack('<I', val))

    # fake CGameObject: synthetic vtable at the EXE's slot indices on both
    # sides (slot 7 = GetPos, slot 1 = GetObjectType, rest tripwires) and
    # the m_id sentinel the inlined GetId read picks up
    m.uc.mem_write(pobj, pack('<I', vt))
    m.uc.mem_write(pobj + o_id, pack('<I', 0x51D3AD5))
    for k in range(16):
        m.uc.mem_write(vt + 4 * k, pack('<I', TRIPV))
    m.uc.mem_write(vt + 0x1C, pack('<I', POSV))
    m.uc.mem_write(vt + 0x04, pack('<I', GOTV))
    m.uc.mem_write(pos, pack('<ii', 0x321, 0x765))

    # stubs ------------------------------------------------------------
    # ClearItemEffect NOT stubbed: it must actually zero the ITEM_EFFECT
    # (both sides run their own real body; a ret-only stub lets stack
    # garbage flow into DecodeEffect and the CString members fault).
    m.add_stub({'name': 'IcewindMisc::sub_5860F0', 'kind': 'code',
                'addr': addrs['sub_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': POSV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': pos}})
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': GOTV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'rets': inp['gotRets'], 'default': {'ret': 0}})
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


_BASE = dict(dwFlags=0x20000, numDice=3, diceSize=6, effectAmount=0x15,
             spellLevel=2, savingThrow=0x11)

SETS = {k: dict(_BASE, **v) for k, v in {
    # sprite: GetObjectType -> TYPE_SPRITE(49), sub_5860F0 tail taken
    's1-sprite':    dict(gotRets=[49]),
    # non-sprite object: gate misses, sub_5860F0 skipped
    's2-nonsprite': dict(gotRets=[0]),
    # different sentinel set through the same path (field-mapping pin)
    's3-variant':   dict(numDice=1, diceSize=2, effectAmount=0x9,
                         dwFlags=0x400, savingThrow=0x20, gotRets=[49]),
}.items()}
