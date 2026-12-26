"""0x7ACD50 CVidImage::SetAddColor

Stores the colour at +0x2C, m_paletteAffects.rgbAddColor (0x7acd54).
"""

from vid_small import object_case, small

CASE = small('CVidImage::SetAddColor', 0x7ACD50,
             '?SetAddColor@CVidImage@@QAEXI@Z',
             'CVidImage', 0xA0, 'void')

build = object_case(0xA0, args=('n',))

SETS = {
    'zero': dict(n=0),
    'seven': dict(n=7),
    'negative': dict(n=0xFFFF),
    'high-word': dict(n=0x5A5A0102),
}
