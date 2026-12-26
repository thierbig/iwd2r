"""0x7D6230 musicSetDebugFunc(func).

The function musicDebug hands its text to.
"""

import music_model as mm

CASE = mm.play_case('musicSetDebugFunc', 0x7D6230, 'musicSetDebugFunc', 'void')
build = mm.build_play(CASE)

SETS = {'set': dict(args=(mm.READ_FN,)), 'none': dict(args=(0,), state=dict(outputFunc=mm.READ_FN))}
