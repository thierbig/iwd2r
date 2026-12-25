"""0x43EA30 CBaldurProjector::EngineGameInit

Clears the byte at +0x144 (0x43ea30).
"""

from vid_small import object_case, small

CASE = small('CBaldurProjector::EngineGameInit', 0x43EA30,
             '?EngineGameInit@CBaldurProjector@@UAEXXZ',
             'CBaldurProjector', 0x6A2, 'void')

build = object_case(0x6A2, args=())

SETS = {
    'clear': dict(mem={0x144: b'\x00'}),
    'set': dict(mem={0x144: b'\x01'}),
    'pattern': dict(),
}
