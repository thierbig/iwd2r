"""0x4FC4F0 CMessageDisplayText::Run().

    pWorld = g_pBaldurChitin->m_pEngineWorld;      exe [0x8cf6dc]+0x1c88
                                                    @0x4fc50a-0x4fc510;
                                                    ours [g_pBaldurChitin]
                                                    +m_pEngineWorld (live)
                                                    @0x691ff5-0x691ffc
    pWorld->DisplayText(m_name, m_text,            exe pushes &m_name (lea
        m_nameColor, m_textColor,                  [ecx+0xc] @0x4fc505),
        m_marker, m_moveToTop);                    &m_text (lea [ecx+0x10]
                                                   @0x4fc501), +0x14/+0x18/
                                                   +0x1c/byte +0x20
                                                   @0x4fc4f0-0x4fc508, call
                                                   0x692290 @0x4fc516;
                                                   ours thunk 0x40a592 ->
                                                   ?DisplayText@CScreenWorld
                                                   @@QAEPAU__POSITION@@
                                                   ABVCString@@0IIHE@Z
                                                   (0x7b9ad0) @0x692002

Straight line: no branches, the stub ret (__POSITION*, NULL-able) is
DISCARDED by both sides (exe `ret` @0x4fc51b ignores eax).  So there is no
control-flow-driving stub to flip; set2 flips the stub ret 0x0 -> 0x51A0
instead, visible in the per-set call records under --verbose -- the flip
proves the stub is per-set driven and the ret is part of the compared
record on both sides, not that a branch moves (none exists).

All six args compare FULL: &m_name / &m_text are leas into the `this`
block (bump-allocated at the same lane addresses both sides), the receiver
world pointer likewise; nothing here goes through a per-image ref slot.
CString members are only passed by address -- nothing dereferences
m_pchData on either side -- but both are planted pointing at per-set
string bytes anyway (identical bytes, identical lane addresses).

Returns 'void' -- `virtual void Run()` (src/CMessage.h); exe ignores eax.
"""

import struct
from pathlib import Path

CHITIN_WORLD = 0x1C88       # m_pEngineWorld (exe constant; ours live)
DISPLAY_ORIG = 0x692290     # CScreenWorld::DisplayText (exe)
DISPLAY_SYM = ('?DisplayText@CScreenWorld@@QAEPAU__POSITION@@'
               'ABVCString@@0IIHE@Z')

CASE = {
    'name': 'CMessageDisplayText::Run',
    'short': 'CMessageDisplayText::Run',
    'exe': 0x4FC4F0,
    'ours': 'CMessageDisplayText::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageDisplayText',
    'this_size': 0x24,          # m_moveToTop byte ends at +0x20 both sides
    'members': ('m_name', 'm_text', 'm_nameColor', 'm_textColor',
                'm_marker', 'm_moveToTop'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'display_orig': DISPLAY_ORIG,
              'display_ours': ('map', DISPLAY_SYM)},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_world = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pEngineWorld'][0]
    else:
        chitin_world = CHITIN_WORLD
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x24)
    chitin = blk_alloc(0x1C90)
    world = blk_alloc(0x20)
    nbuf = 0x20
    pname = blk_alloc(nbuf)
    ptext = blk_alloc(nbuf)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x24, [])
    off = ctx['off'][side]
    name = inp['name'].encode() + b'\0'
    text = inp['text'].encode() + b'\0'
    m.uc.mem_write(pname, name)
    m.uc.mem_write(ptext, text)
    m.set_this(off['m_name'], struct.pack('<I', pname))
    m.set_this(off['m_text'], struct.pack('<I', ptext))
    m.set_this(off['m_nameColor'], struct.pack('<I', inp['nameColor']))
    m.set_this(off['m_textColor'], struct.pack('<I', inp['textColor']))
    m.set_this(off['m_marker'], struct.pack('<i', inp['marker']))
    m.set_this(off['m_moveToTop'], struct.pack('<B', inp['moveToTop']))
    m.uc.mem_write(chitin + chitin_world, struct.pack('<I', world))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CScreenWorld::DisplayText', 'kind': 'code',
                'addr': addrs['display_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                'default': {'ret': inp['retPos']},
                # receiver + two CString const& leas are all lane-identical
                # (no per-image ref slots) -- compare everything
                'arg_masks': [None, None, None, None, None, None, None]})
    return m


SETS = {
    # base: small colors, positive marker, moveToTop set, stub rets NULL
    'set1-base': dict(name='Ered', text='Hello', nameColor=0x1,
                      textColor=0x2, marker=5, moveToTop=1, retPos=0),
    # FLIP: stub ret 0x0 -> 0x51A0 (recorded in the call record both
    # sides; Run has no branch on it -- it is discarded, exe @0x4fc51b)
    'set2-flip-ret': dict(name='Voice', text='Cutscene',
                          nameColor=0xFFEE0000, textColor=0xFF00FF00,
                          marker=-3, moveToTop=0, retPos=0x51A0),
    # all-zero fields and empty strings: lanes identical
    'set3-zeros': dict(name='', text='', nameColor=0, textColor=0,
                       marker=0, moveToTop=0, retPos=0),
    # extremes: full-scale colors, max marker, moveToTop byte 0xFF
    'set4-max': dict(name='zz', text='~~', nameColor=0xFFFFFFFF,
                     textColor=0xFFFFFFFF, marker=0x7FFFFFFF,
                     moveToTop=0xFF, retPos=0),
}
