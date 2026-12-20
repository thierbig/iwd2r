"""0x585230 IcewindMisc::sub_585230(CGameSprite*, CGameSprite*) -> BOOLEAN.

Same-side test (end 0x585291): TRUE iff both sprites sit on the same
side of the ally spectrum.
  1. arm good: vcall GetAIType on sprite1 (0x58523a) -> `mov cl,[eax+4]`
     (0x58523d) m_nEnemyAlly; `cmp cl,[0x847c3c]` (EA_CONTROLCUTOFF 15)
     `ja 0x585263` skips the arm if above; then sprite2 (0x58524c call,
     0x585256 cmp vs the same static) -> both <= 15 -> TRUE (0x585261).
  2. arm evil (0x585263..): both GetAIType results compared vs
     [0x847c42] (EA_EVILCUTOFF 200); both >= 200 -> TRUE (0x58528a).
  3. otherwise FALSE (0x58528e).
Both arms re-call GetAIType per sprite (4 vcalls total), so the stubs
must be stateless -- each returns its own fixed block, which holds.

Fixture: two fake CGameSprite blobs, two synthetic vtables -- slot +0x10
hooked per sprite (AIV1 -> ai1, AIV2 -> ai2; two stubs because one code
stub cannot return per-this), every other slot a named noreturn tripwire.
m_nEnemyAlly byte: exe literal +4 (0x58523d) / ours
layout.our_offsets(CAIObjectType)['m_nEnemyAlly'].  Return BOOLEAN al.
"""

import struct

CASE = {
    'name': 'IcewindMisc::sub_585230',
    'short': 'sub_585230',
    'exe': 0x585230,
    'ours': ('map', '?sub_585230@IcewindMisc@@SAEPAVCGameSprite@@0@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x100,         # fake sprite1 blob (arg1 + state anchor)
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'vptr_norm': False,
    'extra': {},
}

# exe literals: m_nEnemyAlly inside the GetAIType result (0x58523d).
_EXE_AI_ENEMY_ALLY = 4
ST_CONTROL = 15   # ours CAIObjectType::EA_CONTROLCUTOFF == exe [0x847c3c]
ST_EVIL = 200     # ours CAIObjectType::EA_EVILCUTOFF == exe [0x847c42]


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
    # arm good: both <= EA_CONTROLCUTOFF (15) -> TRUE.
    's1-both-control':  dict(ea1=15, ea2=15),
    's2-below':         dict(ea1=14, ea2=15),
    's3-both-zero':     dict(ea1=0, ea2=0),
    # arm evil: both >= EA_EVILCUTOFF (200) -> TRUE.
    's4-both-evil':     dict(ea1=200, ea2=200),
    's5-above':         dict(ea1=201, ea2=201),
    # neutral band both sides -> FALSE.
    's6-both-neutral':  dict(ea1=16, ea2=16),
    's7-just-under':    dict(ea1=199, ea2=199),
    # mixed pairs -> neither arm fires -> FALSE.
    's8-control-evil':  dict(ea1=15, ea2=201),
    's9-neutral-bound': dict(ea1=16, ea2=15),
    's10-bound-neutral': dict(ea1=16, ea2=200),
    's11-under-evil':   dict(ea1=199, ea2=200),
    's12-evil-under':   dict(ea1=200, ea2=199),
}.items()}
