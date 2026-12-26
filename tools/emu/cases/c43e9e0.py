"""0x43E9E0 CBaldurProjector::OnLButtonDown

A click ends the movie: +0x112 = 1 (0x43e9e0), whatever the point.
"""

from vid_small import object_case, small

CASE = small('CBaldurProjector::OnLButtonDown', 0x43E9E0,
             '?OnLButtonDown@CBaldurProjector@@UAEXVCPoint@@@Z',
             'CBaldurProjector', 0x6A2, 'void')

build = object_case(0x6A2, args=('x', 'y'))

SETS = {
    'click': dict(x=10, y=20, mem={0x112: b'\x00' * 4}),
    'again': dict(x=0, y=0, mem={0x112: b'\x01\x00\x00\x00'}),
}
