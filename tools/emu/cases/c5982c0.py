"""0x5982C0 CInfToolTip::Render.

The drawing of a tooltip, from the listing 0x5982c0..0x598762: its strip, text and
two ends go to the effect surface, which is then copied to the place the pointer
asks for, kept inside the clip.  Every rectangle, reference point and flag handed
on is compared; the assertions after a failed FXRender are not reached.
"""
import accessor

CASE = {
    'name': 'CInfToolTip::Render',
    'short': 'Render',
    'exe': 0x5982C0,
    'ours': ('map', '?Render@CInfToolTip@@UAEHHHHABVCRect@@PAVCVidPoly@@HIH@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'ret': 'u32',
    'objects': {'this': 'CInfToolTip', 'baldur': 'CBaldurChitin', 'engine': 'CBaldurEngine',
                'mode': 'CVidInf', 'clip': None},
    'size': {'this': 0x700, 'clip': 0x10},
    'globals': {'gchitin': 'baldur', 'gbaldur': 'baldur'},
    'fields': {
        'active': ('baldur', 0x3C4, ('pActiveEngine',), 4),
        'video': ('engine', 0x4, ('pVidMode',), 4),
        'pres': ('this', 0xA8, ('pRes',), 4),
        'tip-5da': ('this', 0x5DA, ('field_5DA',), 2),
        'tip-5dc': ('this', 0x5DC, ('field_5DC',), 2),
        'width': ('this', 0x5DE, ('field_5DE',), 2),
        'shown-width': ('this', 0x5E0, ('field_5E0',), 2),
        'widest': ('this', 0x5E4, ('field_5E4',), 2),
    },
    'args': [('surface', 'val'), ('x', 'val'), ('y', 'val'), ('rclip', 'val'), ('poly', 'val'),
             ('polys', 'val'), ('flags', 'val'), ('trans', 'val')],
    'callees': [
        ('CResCell::Demand', 'demand', 'thiscall', []),
        ('CResCell::Release', 'release', 'thiscall', []),
        ('CVidCell::GetFrameSize', 'framesize', 'thiscall', ['u16', 'u16', 'out', 'u8']),
        ('CVidCell::SequenceSet', 'sequence', 'thiscall', ['u16']),
        ('CVidCell::FrameSet', 'frame', 'thiscall', ['u16']),
        ('CVidCell::RealizePalette', 'palette', 'thiscall', ['u32']),
        ('CVidCell::GetCurrentFrameSize', 'cursize', 'thiscall', ['out', 'u8']),
        ('CVidCell::GetCurrentCenterPoint', 'centre', 'thiscall', ['out', 'u8']),
        ('CVidInf::FXPrep', 'fxprep', 'thiscall', ['rect', 'u32', 'point', 'point', 'rect']),
        ('CVidInf::FXLock', 'fxlock', 'thiscall', ['rect', 'u32']),
        ('CVidInf::FXRender', 'fxrender', 'thiscall',
         ['addr', 'u32', 'u32', 'rect', 'u8', 'u32']),
        ('CInfToolTip::RenderText', 'text', 'thiscall',
         ['addr', 'u32', 'u32', 'rect', 'u32', 'u16']),
        ('CVidInf::FXUnlock', 'fxunlock', 'thiscall', ['u32', 'u32', 'point']),
        ('CVidInf::FXBltToBack', 'fxblt', 'thiscall',
         ['rect', 'u32', 'u32', 'u32', 'u32', 'rect', 'u32']),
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
        'sequence': 0x7AE290,
        'sequence_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
        'frame': 0x7ADFF0,
        'frame_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
        'palette': 0x7AE210,
        'palette_ours': ('map', '?RealizePalette@CVidCell@@QAEXI@Z'),
        'cursize': 0x7AD800,
        'cursize_ours': ('map', '?GetCurrentFrameSize@CVidCell@@QAEHAAVCSize@@E@Z'),
        'centre': 0x7AD520,
        'centre_ours': ('map', '?GetCurrentCenterPoint@CVidCell@@QAEHAAVCPoint@@E@Z'),
        'fxprep': 0x79C770,
        'fxprep_ours': ('map', '?FXPrep@CVidInf@@QAEHAAVCRect@@IABVCPoint@@1ABV2@@Z'),
        'fxlock': 0x79D050,
        'fxlock_ours': ('map', '?FXLock@CVidInf@@QAEHAAVCRect@@I@Z'),
        'fxrender': 0x79D180,
        'fxrender_ours': ('map', '?FXRender@CVidInf@@QAEHPAVCVidCell@@HHABVCRect@@EI@Z'),
        'text': 0x598770,
        'text_ours': ('map', '?RenderText@CInfToolTip@@QAEXPAVCVidInf@@HHABVCRect@@IF@Z'),
        'fxunlock': 0x79DB10,
        'fxunlock_ours': ('map', '?FXUnlock@CVidInf@@QAEHIPBVCRect@@ABVCPoint@@@Z'),
        'fxblt': 0x79CC90,
        'fxblt_ours': ('map', '?FXBltToBack@CVidInf@@QAEHAAVCRect@@HHHHABV2@I@Z'),
    },
}
build = accessor.builder(CASE)

import struct


def ask(x, y, clip=(0, 0, 800, 600), ends=(3, 3), shown=120, body=(256, 32), flags=0, demand=1,
        lock=1, height=32):
    return {'active': '&engine', 'video': '&mode', 'pres': 0x01234567, 'shown-width': shown,
            'widest': 256, 'surface': 3, 'x': x, 'y': y, 'rclip': '&clip', 'poly': 0, 'polys': 0,
            'flags': flags, 'trans': 0, 'tip-5da': 2, 'tip-5dc': 1,
            'clip': struct.pack('<4i', *clip),
            'out': {'CVidCell::GetFrameSize': [(ends[1], height), (ends[0], height)],
                    'CVidCell::GetCurrentFrameSize': body,
                    'CVidCell::GetCurrentCenterPoint': [(64, 16), (65, 17), (7, 18), (1, 19)]},
            'ret': {'CResCell::Demand': demand, 'CVidInf::FXLock': lock, 'CVidInf::FXRender': 1}}


SETS = {
    'middle': ask(400, 300),
    'odd-width': ask(400, 300, shown=121),
    'wide-ends': ask(400, 300, ends=(41, 30)),
    'flags': ask(400, 300, flags=0x82000),
    # wider than the strip's frame, by an odd number
    'wider-than-the-strip': ask(400, 300, shown=300, body=(255, 32)),
    'left': ask(20, 300),
    'right': ask(790, 300),
    'top': ask(400, 5),
    'bottom': ask(400, 599),
    'bottom-inside-by-one': ask(400, 584),
    'bottom-past-by-one': ask(400, 586),
    'half-way-to-the-bottom': ask(400, 575),
    'inner-clip': ask(100, 100, (150, 130, 500, 400)),
    'narrow-clip': ask(100, 100, (90, 90, 150, 110)),
    'no-demand': ask(400, 300, demand=0),
    'no-lock': ask(400, 300, lock=0),
}
