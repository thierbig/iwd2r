"""0x585210 IcewindMisc::sub_585210(CGameSprite*) -> BOOLEAN.

Race gate (end 0x58522A): TRUE iff the sprite's aitype race byte is in
[1..6].  Trace: `mov ecx,[esp+4]` this; `mov eax,[ecx]` vtable;
`call [eax+0x10]` GetAIType (returns its result block pointer in eax);
`mov al,[eax+6]` (0x58521d) m_nRace; `test al,al; jbe 0x585227` (race 0
-> FALSE); `cmp al,6; ja 0x585227` (race >6 -> FALSE); `mov al,1; ret`.
So: 1..6 -> TRUE, 0 and >6 -> FALSE.  Matches ours
`nRace > 0 && nRace <= CAIOBJECTTYPE_R_GNOME` (CAIOBJECTTYPE_R_GNOME==6,
src/CAIObjectType.h).

Fixture: one fake CGameSprite blob + synthetic vtable -- slot +0x10
hooked to an AIV stub returning its own fixed ai block, every other slot
a named noreturn tripwire.  m_nRace byte: exe literal +6 (0x58521d) /
ours layout.our_offsets(CAIObjectType)['m_nRace'].  Return BOOLEAN al.
"""

import struct

CASE = {
    'name': 'IcewindMisc::sub_585210',
    'short': 'sub_585210',
    'exe': 0x585210,
    'ours': ('map', '?sub_585210@IcewindMisc@@SAEPAVCGameSprite@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x100,         # fake sprite blob (arg + state anchor)
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'vptr_norm': False,
    'extra': {},
}

# exe literal: m_nRace inside the GetAIType result block (0x58521d).
_EXE_AI_RACE = 6


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    spr = blk_alloc(0x100)      # fake sprite (arg + this anchor)
    vt = blk_alloc(0x40)
    ai = blk_alloc(0x40)        # GetAIType result block
    cells = blk_alloc(4)        # the 1 scalar arg cell
    AIV, TRIPV = STUB_PAGE + 0x400, STUB_PAGE + 0x480

    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        ai_ra = layout.our_offsets(pdb, 'CAIObjectType')['m_nRace'][0]
    else:
        ai_ra = _EXE_AI_RACE

    m = Machine(side, pe, addrs[side], 'cdecl', spr, 0x100,
                [('pSprite', cells, 4, 'val')])
    m.uc.mem_write(cells, pack('<I', spr))

    # seed the aitype block's m_nRace byte; rest stays zero.
    m.uc.mem_write(ai + ai_ra, bytes([inp['race']]))

    # synthetic vtable: slot +0x10 hooked, rest tripwires.
    m.uc.mem_write(spr, pack('<I', vt))
    for k in range(16):
        m.uc.mem_write(vt + 4 * k, pack('<I', TRIPV))
    m.uc.mem_write(vt + 0x10, pack('<I', AIV))

    m.add_stub({'name': 'CGameObject::GetAIType', 'kind': 'code',
                'addr': AIV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': ai}})
    m.add_stub({'name': 'CGameObject::vtable-unhooked-slot', 'kind': 'code',
                'addr': TRIPV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'noreturn': True})
    return m


_BASE = dict(race=0)

SETS = {k: dict(_BASE, **v) for k, v in {
    's1-race0':        dict(race=0),    # FALSE: nRace == 0
    's2-race1':        dict(race=1),    # TRUE: low boundary
    's3-race3':        dict(race=3),    # TRUE: mid (CAIOBJECTTYPE_R_HUMAN)
    's4-race6':        dict(race=6),    # TRUE: high boundary (R_GNOME)
    's5-race7':        dict(race=7),    # FALSE: just above
    's6-race255':      dict(race=255),  # FALSE: far above
    's7-race254':      dict(race=254),  # FALSE: wraps-free far value
}.items()}
