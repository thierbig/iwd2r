"""0x7D9C10 audioRead.

Reads decoded sound; the uncompressed start of a file replaces its first bytes.

Each set starts with audioInit and makes a chain of calls, so every function
works on what its own side left behind; the ACM decoder runs for real.
Compared: the data read, every return value, the stream table and the decoder by
content, the memory asked for and freed, and what is opened, read and sought in
the file.  Files, memory and the lock are models (tools/emu/music_model.py).

Stream 0, which the original reads out of bounds, is left out.
"""

import music_model as mm

CASE = mm.audio_case('audioRead', 0x7D9C10)
build = mm.build_audio(CASE)

RAW = mm.pcm(3000, 1)
ACM = mm.packed(mm.acm(3, 16, 12, seed=31))
PRE = mm.packed(mm.acm(3, 16, 12, seed=32), head=50)
FILES = dict(files={'a.raw': RAW, 'b.acm': ACM, 'c.acm': PRE}, packed=('b.acm', 'c.acm'))
OUT = mm.OUT


SETS = {
    'raw': dict(FILES, calls=[('audioOpen', ['a.raw', 0x8000]), ('audioRead', [1, OUT, 1000]),
                              ('audioRead', [1, OUT, 2500]), ('audioTell', [1])]),
    'acm': dict(FILES, calls=[('audioOpen', ['b.acm', 0x8000]), ('audioRead', [1, OUT, 1000]),
                              ('audioRead', [1, OUT, 2500]), ('audioTell', [1])]),
    'acm-with-start': dict(FILES, calls=[('audioOpen', ['c.acm', 0x8000]), ('audioRead', [1, OUT, 30]),
                                         ('audioRead', [1, OUT, 30]), ('audioRead', [1, OUT, 200])]),
}
