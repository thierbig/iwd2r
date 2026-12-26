"""0x7D9870 audioOpen.

Opens a sound, compressed or not.

Each set starts with audioInit and makes a chain of calls, so every function
works on what its own side left behind; the ACM decoder runs for real.
Compared: the data read, every return value, the stream table and the decoder by
content, the memory asked for and freed, and what is opened, read and sought in
the file.  Files, memory and the lock are models (tools/emu/music_model.py).
"""

import music_model as mm

CASE = mm.audio_case('audioOpen', 0x7D9870)
build = mm.build_audio(CASE)

RAW = mm.pcm(3000, 1)
ACM = mm.packed(mm.acm(3, 16, 12, seed=31))
PRE = mm.packed(mm.acm(3, 16, 12, seed=32), head=50)
FILES = dict(files={'a.raw': RAW, 'b.acm': ACM, 'c.acm': PRE}, packed=('b.acm', 'c.acm'))
OUT = mm.OUT


SETS = {
    'raw': dict(FILES, calls=[('audioOpen', ['a.raw', 0x8000])]),
    'acm': dict(FILES, calls=[('audioOpen', ['b.acm', 0x8000])]),
    'acm-with-start': dict(FILES, calls=[('audioOpen', ['c.acm', 0x8000])]),
    'missing': dict(FILES, calls=[('audioOpen', ['z.acm', 0x8000])]),
    'modes': dict(FILES, calls=[('audioOpen', ['a.raw', v]) for v in (0, 1, 2, 0x4000, 0x4001, 0x8002)]),
    'takes-a-free-place': dict(FILES, calls=[
        ('audioOpen', ['a.raw', 0x8000]), ('audioOpen', ['b.acm', 0x8000]), ('audioCloseFile', [1]),
        ('audioOpen', ['c.acm', 0x8000]), ('audioOpen', ['a.raw', 0x8000])]),
}
