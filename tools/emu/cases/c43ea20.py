"""0x43EA20 CBaldurProjector::OnKeyDown

A key ends the movie: +0x112 = 1 (0x43ea20), whatever the key.
"""

from vid_small import object_case, small

CASE = small('CBaldurProjector::OnKeyDown', 0x43EA20,
             '?OnKeyDown@CBaldurProjector@@UAEXF@Z',
             'CBaldurProjector', 0x6A2, 'void')

build = object_case(0x6A2, args=('n',))

SETS = {
    'first': dict(n=0, mem={0x112: b'\x00' * 4}),
    'second': dict(n=1),
}
