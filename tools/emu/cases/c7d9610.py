"""0x7D9610 audio_fread.

Reads through the buffer.

One file at a time is read through a 32 KB buffer, the others go straight to the
C runtime.  Compared: the caller's buffer, the 32 KB buffer and its four
statics, the calls to the C runtime (models) and the return value.  Ours also
looks the name up without case, which the model skips.
"""

import music_model as mm

CASE = mm.file_case('audio_fread', 0x7D9610)
build = mm.build_file(CASE)

def read(size, count, **more):
    return dict(args=(bytearray(b'\xEE' * 0x3000), size, count, 5), held=5, **more)


SETS = {
    'other-file': dict(args=(bytearray(64), 2, 20, 6), held=5, data=mm.pcm(100, 1)),
    'from-the-buffer': read(1, 100, have=500, at=20),
    'all-that-is-left': read(1, 100, have=120, at=20),
    'refill': read(1, 100, have=60, at=20, data=mm.pcm(0x9000, 1)),
    'first-read': read(4, 100, data=mm.pcm(0x9000, 1)),
    'short-file': read(1, 0x3000, data=mm.pcm(0x1234, 1)),
    'at-the-end': read(1, 100, have=20, at=20, flags=1),
    'end-in-the-middle': read(1, 100, have=60, at=20, flags=1),
    'nothing': read(1, 0),
}
