"""0x585350 IcewindMisc::IsGoodEvilSame(CGameSprite*, CGameSprite*) -> BOOLEAN.

Good/evil-axis equality (end 0x585375): GetAIType sprite1, `mov bl,
[eax+0x15]` (0x58535d) m_nAlignment; GetAIType sprite2 (0x585364),
`mov al,[eax+0x15]` (0x585367); `xor al,bl; and al,0xf; neg al;
sbb al,al; inc al` (0x585369..0x585370) -> 1 iff (a1^a2)&0xF == 0.
Compares only the good/evil axis (low nibble); law/chaos (high nibble)
is ignored.  Matches ours
`((m_nAlignment1 ^ m_nAlignment2) & 0xF) == 0`.

Fixture: same shape as c585230/c585330.  m_nAlignment byte: exe literal
+0x15 (0x58535d/0x585367) / ours layout.our_offsets(CAIObjectType)
['m_nAlignment'].  Return BOOLEAN al.
"""

import struct

CASE = {
    'name': 'IcewindMisc::IsGoodEvilSame',
    'short': 'IsGoodEvilSame',
    'exe': 0x585350,
    'ours': ('map', '?IsGoodEvilSame@IcewindMisc@@SAEPAVCGameSprite@@0@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x100,         # fake sprite1 blob (arg1 + state anchor)
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'vptr_norm': False,
    'extra': {},
}

# exe literal: m_nAlignment inside the GetAIType result (0x58535d).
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
    # same good/evil axis, different law/chaos high nibble -> TRUE.
    's1-1-vs-11':     dict(al1=0x01, al2=0x11),   # TRUE
    's2-0-vs-10':     dict(al1=0x00, al2=0x10),   # TRUE
    's3-2f-vs-ff':    dict(al1=0x2F, al2=0xFF),   # TRUE: both axis F
    's4-identical':   dict(al1=0x22, al2=0x22),   # TRUE
    # different good/evil axis -> FALSE.
    's5-1-vs-2':      dict(al1=0x01, al2=0x02),   # FALSE
    's6-f-vs-0':      dict(al1=0x0F, al2=0x00),   # FALSE: axis edges
    's7-0-vs-1':      dict(al1=0x00, al2=0x01),   # FALSE
    's8-80-vs-81':    dict(al1=0x80, al2=0x81),   # FALSE: high-only same
}.items()}
