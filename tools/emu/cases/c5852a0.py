"""0x5852A0 IcewindMisc::sub_5852A0(CGameSprite*, CGameSprite*) -> BOOLEAN.

Opposition test (end 0x585301): TRUE iff the two sprites sit at
opposite ends of the ally spectrum (one good, one evil, either order).
  1. arm 1: sprite1 GetAIType (0x5852aa) -> `mov cl,[eax+4]`
     (0x5852ad) m_nEnemyAlly; `cmp cl,[0x847c3b]` (EA_GOODCUTOFF 30)
     `ja 0x5852c5`; sprite2 (0x5852b8 call) `cmp al,[0x847c42]`
     (EA_EVILCUTOFF 200) -> sprite1 <= 30 AND sprite2 >= 200 -> TRUE.
  2. arm 2 (0x5852c5..): mirrored -- sprite1 >= 200 AND
     sprite2 <= 30 -> TRUE.
  3. otherwise FALSE.
Both arms re-call GetAIType per sprite (4 vcalls total); the per-sprite
stubs return fixed blocks, which holds.

Fixture: identical shape to sub_585230 (c585230) -- two fake
CGameSprite blobs, two synthetic vtables (slot +0x10 hooked per sprite
to AIV1/AIV2, rest named noreturn tripwires), two aitype blocks with
the m_nEnemyAlly byte seeded per set (exe literal +4 = 0x5852ad; ours
layout.our_offsets(CAIObjectType)['m_nEnemyAlly']).  Return BOOLEAN al.
"""

import struct

CASE = {
    'name': 'IcewindMisc::sub_5852A0',
    'short': 'sub_5852A0',
    'exe': 0x5852A0,
    'ours': ('map', '?sub_5852A0@IcewindMisc@@SAEPAVCGameSprite@@0@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x100,         # fake sprite1 blob (arg1 + state anchor)
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'vptr_norm': False,
    'extra': {},
}

# exe literals: m_nEnemyAlly inside the GetAIType result (0x5852ad).
_EXE_AI_ENEMY_ALLY = 4
ST_GOOD = 30     # ours CAIObjectType::EA_GOODCUTOFF == exe [0x847c3b]
ST_EVIL = 200    # ours CAIObjectType::EA_EVILCUTOFF == exe [0x847c42]


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    spr1 = blk_alloc(0x100)     # fake sprite1 (arg1 + this anchor)
    spr2 = blk_alloc(0x100)     # fake sprite2 (arg2)
    vt1 = blk_alloc(0x40)
    vt2 = blk_alloc(0x40)
    ai1 = blk_alloc(0x10)       # GetAIType result for sprite1
    ai2 = blk_alloc(0x10)       # GetAIType result for sprite2
    cells = blk_alloc(8)        # the 2 scalar arg cells
    AIV1, AIV2, TRIPV = STUB_PAGE + 0x400, STUB_PAGE + 0x440, STUB_PAGE + 0x480

    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        ai_ea = layout.our_offsets(pdb, 'CAIObjectType')['m_nEnemyAlly'][0]
    else:
        ai_ea = _EXE_AI_ENEMY_ALLY

    m = Machine(side, pe, addrs[side], 'cdecl', spr1, 0x100,
                [('pSprite1', cells, 4, 'val'),
                 ('pSprite2', cells + 4, 4, 'val')])
    m.uc.mem_write(cells, pack('<II', spr1, spr2))

    # seed each aitype block's m_nEnemyAlly byte; rest stays zero.
    m.uc.mem_write(ai1 + ai_ea, bytes([inp['ea1']]))
    m.uc.mem_write(ai2 + ai_ea, bytes([inp['ea2']]))

    # synthetic vtables: slot +0x10 hooked per sprite, rest tripwires.
    m.uc.mem_write(spr1, pack('<I', vt1))
    m.uc.mem_write(spr2, pack('<I', vt2))
    for vt in (vt1, vt2):
        for k in range(16):
            m.uc.mem_write(vt + 4 * k, pack('<I', TRIPV))
    m.uc.mem_write(vt1 + 0x10, pack('<I', AIV1))
    m.uc.mem_write(vt2 + 0x10, pack('<I', AIV2))

    m.add_stub({'name': 'CGameObject::GetAIType#1', 'kind': 'code',
                'addr': AIV1, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': ai1}})
    m.add_stub({'name': 'CGameObject::GetAIType#2', 'kind': 'code',
                'addr': AIV2, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': ai2}})
    m.add_stub({'name': 'CGameObject::vtable-unhooked-slot', 'kind': 'code',
                'addr': TRIPV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'noreturn': True})
    return m


_BASE = dict(ea1=0, ea2=0)

SETS = {k: dict(_BASE, **v) for k, v in {
    # arm 1: sprite1 good, sprite2 evil -> TRUE.
    's1-good-evil':     dict(ea1=30, ea2=200),
    's2-zero-max':      dict(ea1=0, ea2=255),
    's3-evil-bound':    dict(ea1=15, ea2=201),
    # arm 2 mirrored: sprite1 evil, sprite2 good -> TRUE.
    's4-evil-good':     dict(ea1=200, ea2=30),
    's5-max-zero':      dict(ea1=255, ea2=0),
    's6-bound-evil':    dict(ea1=201, ea2=15),
    # just outside either cutoff -> FALSE.
    's7-good-under':    dict(ea1=30, ea2=199),
    's8-evil-over':     dict(ea1=31, ea2=200),
    's9-under-good':    dict(ea1=15, ea2=199),
    's10-over-evil':    dict(ea1=199, ea2=15),
    # same side pairs -> FALSE.
    's11-both-good':    dict(ea1=30, ea2=30),
    's12-both-evil':    dict(ea1=200, ea2=200),
}.items()}
