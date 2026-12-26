"""0x585330 IcewindMisc::IsAlignmentSame(CGameSprite*, CGameSprite*) -> BOOLEAN.

Exact-equality gate (end 0x58534E): GetAIType on sprite1 (0x58533a),
`mov bl,[eax+0x15]` (0x58533d) m_nAlignment; GetAIType on sprite2
(0x585344); `cmp bl,[eax+0x15]` (0x585347); `sete al` -> TRUE iff both
m_nAlignment bytes are equal.  Saves/restores ebx.  Matches ours
`pSprite1->GetAIType().m_nAlignment == pSprite2->GetAIType().m_nAlignment`.

Fixture: same shape as c585230 -- two fake CGameSprite blobs, synthetic
vtables, slot +0x10 hooked per sprite (AIV1 -> ai1, AIV2 -> ai2), other
slots named noreturn tripwires.  m_nAlignment byte: exe literal +0x15
(0x58533d/0x585347) / ours layout.our_offsets(CAIObjectType)['m_nAlignment'].
Return BOOLEAN al.
"""

import struct

CASE = {
    'name': 'IcewindMisc::IsAlignmentSame',
    'short': 'IsAlignmentSame',
    'exe': 0x585330,
    'ours': ('map', '?IsAlignmentSame@IcewindMisc@@SAEPAVCGameSprite@@0@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x100,         # fake sprite1 blob (arg1 + state anchor)
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'vptr_norm': False,
    'extra': {},
}

# exe literal: m_nAlignment inside the GetAIType result (0x58533d).
_EXE_AI_ALIGNMENT = 0x15


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    spr1 = blk_alloc(0x100)     # fake sprite1 (arg1 + this anchor)
    spr2 = blk_alloc(0x100)     # fake sprite2 (arg2)
    vt1 = blk_alloc(0x40)
    vt2 = blk_alloc(0x40)
    ai1 = blk_alloc(0x40)       # GetAIType result for sprite1
    ai2 = blk_alloc(0x40)       # GetAIType result for sprite2
    cells = blk_alloc(8)        # the 2 scalar arg cells
    AIV1, AIV2, TRIPV = STUB_PAGE + 0x400, STUB_PAGE + 0x440, STUB_PAGE + 0x480

    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        ai_aa = layout.our_offsets(pdb, 'CAIObjectType')['m_nAlignment'][0]
    else:
        ai_aa = _EXE_AI_ALIGNMENT

    m = Machine(side, pe, addrs[side], 'cdecl', spr1, 0x100,
                [('pSprite1', cells, 4, 'val'),
                 ('pSprite2', cells + 4, 4, 'val')])
    m.uc.mem_write(cells, pack('<II', spr1, spr2))

    # seed each aitype block's m_nAlignment byte; rest stays zero.
    m.uc.mem_write(ai1 + ai_aa, bytes([inp['al1']]))
    m.uc.mem_write(ai2 + ai_aa, bytes([inp['al2']]))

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


_BASE = dict(al1=0, al2=0)

SETS = {k: dict(_BASE, **v) for k, v in {
    's1-both-0':      dict(al1=0, al2=0),       # TRUE: equal, low edge
    's2-both-17':     dict(al1=17, al2=17),     # TRUE: equal mid
    's3-both-255':    dict(al1=255, al2=255),   # TRUE: equal, high edge
    's4-off-by-1':    dict(al1=16, al2=17),     # FALSE: neighbours
    's5-ln-vs-ln':    dict(al1=18, al2=19),     # FALSE: neutral band
    's6-le-vs-le':    dict(al1=17, al2=18),     # FALSE: band pair
    's7-low-vs-high': dict(al1=0, al2=255),     # FALSE: extremes
    's8-vs-255':      dict(al1=255, al2=17),    # FALSE: high vs mid
}.items()}
