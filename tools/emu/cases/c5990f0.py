"""0x5990F0 CInfToolTip::StoreBackground.

The overload that copies between two surfaces, from the listing
0x5990f0..0x59935a: the place Render draws the tooltip at (its left side is
x - width / 2, without the half of the left end the other overload also takes off)
is kept inside the clip and blitted, again while the surface is lost or busy and
the program runs.
"""
import accessor

CASE = {
    'name': 'CInfToolTip::StoreBackground',
    'short': 'StoreBackground',
    'exe': 0x5990F0,
    'ours': ('map', '?StoreBackground@CInfToolTip@@UAEXHHHHABVCRect@@AAV2@E@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'ret': 'void',
    'objects': {'this': 'CInfToolTip', 'baldur': 'CBaldurChitin', 'engine': 'CBaldurEngine',
                'mode': 'CVidInf', 'frame': None, 'surfaces': None, 'clip': None, 'storage': None},
    'size': {'this': 0x700, 'frame': 0x10, 'surfaces': 0x20, 'clip': 0x10, 'storage': 0x10},
    'globals': {'gchitin': 'baldur', 'gbaldur': 'baldur'},
    'fields': {
        'active': ('baldur', 0x3C4, ('pActiveEngine',), 4),
        'ending': ('baldur', 0x1932, ('field_1932',), 4),
        'blitter': ('baldur', 0x7F2, ('cVideo', 'cVidBlitter'), 0),
        'video': ('engine', 0x4, ('pVidMode',), 4),
        'psurfaces': ('mode', 0xA0, ('pSurfaces',), 4),
        'pres': ('this', 0xA8, ('pRes',), 4),
        'number': ('this', 0xC4, ('m_nCurrentFrame',), 2),
        'sequence': ('this', 0xC6, ('m_nCurrentSequence',), 2),
        'pframe': ('this', 0xD0, ('m_pFrame',), 4),
        'tip-5da': ('this', 0x5DA, ('field_5DA',), 2),
        'tip-5dc': ('this', 0x5DC, ('field_5DC',), 2),
        'width': ('this', 0x5DE, ('field_5DE',), 2),
        'shown-width': ('this', 0x5E0, ('field_5E0',), 2),
    },
    'args': [('from', 'val'), ('to', 'val'), ('x', 'val'), ('y', 'val'), ('rclip', 'val'),
             ('rstorage', 'val'), ('numbered', 'val')],
    'callees': [
        ('CResCell::Demand', 'demand', 'thiscall', []),
        ('CResCell::Release', 'release', 'thiscall', []),
        ('CInfToolTip::GetFrame', 'getframe', 'thiscall', []),
        ('CVidCell::GetFrameSize', 'framesize', 'thiscall', ['u16', 'u16', 'out', 'u8']),
        ('CVidBlitter::BltFast', 'blt', 'thiscall', ['u32', 'u32', 'u32', 'u32', 'rect', 'u32']),
        ('CVidMode::CheckResults', 'check', 'thiscall', ['u32']),
    ],
    'extra': {
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'demand': 0x77F4E0,
        'demand_ours': ('map', '?Demand@CResCell@@QAEPAXXZ'),
        'release': 0x77F820,
        'release_ours': ('map', '?Release@CResCell@@QAEHXZ'),
        'framesize': 0x7ADD80,
        'framesize_ours': ('map', '?GetFrameSize@CVidCell@@QAEHFFAAVCSize@@E@Z'),
        'getframe': 0x5981D0,
        'getframe_ours': ('map', '?GetFrame@CInfToolTip@@QAEHXZ'),
        'blt': 0x7B68B0,
        'blt_ours': ('map', '?BltFast@CVidBlitter@@QAEHPAVIDirectDrawSurface@@II0PAURECT@@I@Z'),
        'check': 0x799F40,
        'check_ours': ('map', '?CheckResults@CVidMode@@QAEHH@Z'),
    },
}
build = accessor.builder(CASE)

import struct

CLIP = (0, 0, 800, 600)


def ask(x, y, clip=CLIP, ends=(9, 6), width=120, ending=0, demand=1, frame=1, blt=0):
    return {'active': '&engine', 'video': '&mode', 'psurfaces': '&surfaces', 'pres': 0x01234567,
            'pframe': '&frame', 'ending': ending, 'width': width, 'from': 2, 'to': 5,
            'x': x, 'y': y, 'rclip': '&clip', 'rstorage': '&storage', 'numbered': 1,
            'surfaces': struct.pack('<8I', *(0xD000 + i for i in range(8))),
            'clip': struct.pack('<4i', *clip), 'storage': struct.pack('<4i', 1, 2, 3, 4),
            'frame': struct.pack('<HHhhI', 256, 32, 64, 16, 0) + b'\0' * 4,  # padded to the 0x10 plant region
            'out': {'CVidCell::GetFrameSize': [(ends[1], 32), (ends[0], 32)]},
            'ret': {'CResCell::Demand': demand, 'CInfToolTip::GetFrame': frame,
                    'CVidBlitter::BltFast': blt}}


SETS = {
    'middle': ask(400, 300),
    'odd-width': ask(400, 300, width=121),
    'the-game-s-ends': ask(400, 300, ends=(3, 3)),
    'wide-ends': ask(400, 300, ends=(41, 30)),
    'left': ask(20, 300),
    'right': ask(790, 300),
    'top': ask(400, 5),
    'bottom': ask(400, 599),
    'bottom-edge': ask(400, 584),
    'inner-clip': ask(100, 100, (150, 130, 500, 400)),
    'narrow-clip': ask(100, 100, (90, 90, 150, 110)),
    'lost-while-ending': ask(400, 300, ending=1, blt=0x887601C2),
    'busy-while-ending': ask(400, 300, ending=1, blt=0x8876021C),
    'lost-then-busy': ask(400, 300, blt=[0x887601C2, 0x8876021C, 0]),
    'other-error': ask(400, 300, blt=0x80004005),
    'no-demand': ask(400, 300, demand=0),
    'no-frame': ask(400, 300, frame=0),
}
