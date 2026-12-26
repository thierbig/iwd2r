"""0x7ACD40 CVidImage::GetTintColor

Returns the dword at +0x28, m_paletteAffects.rgbTintColor (0x7acd40).
"""

from vid_small import object_case, small

CASE = small('CVidImage::GetTintColor', 0x7ACD40,
             '?GetTintColor@CVidImage@@QAEIXZ',
             'CVidImage', 0xA0, 'u32')

build = object_case(0xA0, args=())

SETS = {
    'pattern': dict(),
    'colour': dict(mem={0x28: b'\x40\x80\xC0\xFF'}),
}
