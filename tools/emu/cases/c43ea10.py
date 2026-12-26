"""0x43EA10 CBaldurProjector::GetVirtualKeysFlags

The key flags at +0x126 (0x43ea10).
"""

from vid_small import object_case, small

CASE = small('CBaldurProjector::GetVirtualKeysFlags', 0x43EA10,
             '?GetVirtualKeysFlags@CBaldurProjector@@UAEPAEXZ',
             'CBaldurProjector', 0x6A2, 'ptr')

build = object_case(0x6A2, args=())

SETS = {
    'flags': dict(),
}
