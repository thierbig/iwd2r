"""0x7D5C80 musicSetPath.

Path and extension, with a slash added when the path has none.  An empty path is
left out: the original looks at the byte before the buffer.

Compared: every static of music.cpp, the two "now playing" names, the calls
into the sound layer and the ACM files, and the return value.  The sound layer
and the files are models (tools/emu/music_model.py); every helper of music.cpp
runs for real.
"""

import music_model as mm

CASE = mm.play_case('musicSetPath', 0x7D5C80, 'musicSetPath', 'u32')
build = mm.build_play(CASE)

SETS = {
    'plain': dict(args=('.\\music', 'acm')),
    'backslash': dict(args=('.\\music\\', 'acm')),
    'slash': dict(args=('./music/', 'wavc')),
    'one-letter': dict(args=('m', 'x')),
}
