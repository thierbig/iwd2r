"""0x43E9F0 CBaldurProjector::GetNumVirtualKeys

Two keys: space and escape (0x43e9f0).
"""

from vid_small import object_case, small

CASE = small('CBaldurProjector::GetNumVirtualKeys', 0x43E9F0,
             '?GetNumVirtualKeys@CBaldurProjector@@UAEFXZ',
             'CBaldurProjector', 0x6A2, 'u16')

build = object_case(0x6A2, args=())

SETS = {
    'count': dict(),
}
