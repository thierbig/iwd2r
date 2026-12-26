"""0x7D95A0 audio_fopen.

The first file gets the buffer.

One file at a time is read through a 32 KB buffer, the others go straight to the
C runtime.  Compared: the caller's buffer, the 32 KB buffer and its four
statics, the calls to the C runtime (models) and the return value.  Ours also
looks the name up without case, which the model skips.
"""

import music_model as mm

CASE = mm.file_case('audio_fopen', 0x7D95A0)
build = mm.build_file(CASE)

SETS = {
    'first': dict(args=('a.acm', 'rb'), fopen=5, have=100, at=7, flags=3),
    'second': dict(args=('a.acm', 'rb'), held=5, fopen=6, have=100, at=7, flags=1),
    'missing': dict(args=('a.acm', 'rb')),
}
