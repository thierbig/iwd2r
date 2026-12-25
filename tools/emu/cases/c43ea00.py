"""0x43EA00 CBaldurProjector::GetVirtualKeys

The key table at +0x116 (0x43ea00).
"""

from vid_small import object_case, small

CASE = small('CBaldurProjector::GetVirtualKeys', 0x43EA00,
             '?GetVirtualKeys@CBaldurProjector@@UAEPAVCKeyInfo@@XZ',
             'CBaldurProjector', 0x6A2, 'ptr')

build = object_case(0x6A2, args=())

SETS = {
    'table': dict(),
}
