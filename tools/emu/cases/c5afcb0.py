"""0x5AFCB0 CInfGame::OnPortraitLDblClick: the view jumps to the character.

From the listing 0x5afcb0..0x5afd85.  A place past the party's size does
nothing.  The sprite is taken again while others hold it (answers 4 and 5,
0x5afce4); one that is in an area has that area's view centred on it: position
minus half the view port's width and height, each half rounded toward zero.

Not run: the retry.  This thread number (0) never gets the answers 4 and 5
(GetShare 0x599a50 answers it before it looks at the counts), so ours leaves the
loop out.
"""
import accessor
import engine_rows
from engine_rows import ids

CASE = engine_rows.case(
    'CInfGame::OnPortraitLDblClick', 0x5AFCB0, '?OnPortraitLDblClick@CInfGame@@QAEXI@Z',
    objects={'this': 'CInfGame', 'sprite': 'CGameSprite', 'area': 'CGameArea'},
    fields={**engine_rows.portraits(), 'array': ('this', 0x372C, ('m_cObjectArray',), 0),
            'party': ('this', 0x3846, ('m_nCharacters',), 2),
            'its-area': ('sprite', 0x12, ('m_pArea',), 4),
            'x': ('sprite', 0x6, ('m_pos',), 4), 'y': ('sprite', 0xA, ('m_pos', 4), 4),
            'infinity': ('area', 0x4CC, ('m_cInfinity',), 0),
            **{'view%d' % i: ('area', 0x514 + 4 * i, ('m_cInfinity', 'rViewPort', 4 * i), 4) for i in range(4)}},
    vtables={'sprite': 'vt'}, args=[('id', 'val')],
    callees=['GetShare', 'ReleaseShare',
             ('CopyRect', 'copyrect', 'win32', ['addr', 'rect']),
             ('SetViewPosition', 'setview', 'thiscall', ['u32', 'u32', 'u8'])],
    extra={'vt': 0x85BDD4, 'vt_ours': ('map', '??_7CGameSprite@@6B@'),
           'setview': 0x5D11F0, 'setview_ours': ('map', '?SetViewPosition@CInfinity@@QAEHHHE@Z')})
CASE['callees'] = [c for c in CASE['callees'] if c[0] != 'CopyRect']


def build(side, inp, pe, addrs, ctx):
    m = accessor.builder(CASE)(side, inp, pe, addrs, ctx)
    if side == 'orig':      # user32's CopyRect, a plain copy in ours
        def copy(mach, a):
            mach.uc.mem_write(a[0], bytes(mach.uc.mem_read(a[1], 16)))
            return 1, None
        m.add_stub({'name': 'CopyRect', 'kind': 'iat', 'addr': 0x8474D8, 'conv': 'stdcall', 'nargs': 2,
                    'pop': 8, 'action': copy})
    return m


def ask(place=1, share=0, view=(0, 0, 800, 433), at=(1500, 900), area='&area'):
    return {**ids('portrait', 100, 101, 102), 'party': 3, 'id': place, 'its-area': area,
            'x': at[0], 'y': at[1], **{'view%d' % i: v for i, v in enumerate(view)},
            'ret': {'GetShare': share}, 'out': {'GetShare': '&sprite'}}


SETS = {
    'plain': ask(),
    'odd-sizes': ask(view=(3, 5, 804, 438)),
    'wrong-way-round': ask(view=(804, 438, 3, 5)),
    'near-the-corner': ask(at=(10, 20)),
    'past-the-party': ask(3),
    'no-area': ask(area=0),
    'gone': ask(share=1),
}
