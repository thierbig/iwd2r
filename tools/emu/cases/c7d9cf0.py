"""0x7D9CF0 audioSeek.

Seeks by decoding: forward from here, back from the start.

Each set starts with audioInit and makes a chain of calls, so every function
works on what its own side left behind; the ACM decoder runs for real.
Compared: the data read, every return value, the stream table and the decoder by
content, the memory asked for and freed, and what is opened, read and sought in
the file.  Files, memory and the lock are models (tools/emu/music_model.py).

Negative positions are left out: ours starts over, the original reads far past
its buffer.
"""

import music_model as mm

CASE = mm.audio_case('audioSeek', 0x7D9CF0)
build = mm.build_audio(CASE)

RAW = mm.pcm(3000, 1)
ACM = mm.packed(mm.acm(3, 16, 12, seed=31))
PRE = mm.packed(mm.acm(3, 16, 12, seed=32), head=50)
FILES = dict(files={'a.raw': RAW, 'b.acm': ACM, 'c.acm': PRE}, packed=('b.acm', 'c.acm'))
OUT = mm.OUT



def seek(name, *moves):
    calls = [('audioOpen', [name, 0x8000]), ('audioRead', [1, OUT, 100])]
    for offset, origin in moves:
        calls += [('audioSeek', [1, offset, origin]), ('audioTell', [1]), ('audioRead', [1, OUT, 64])]
    return dict(FILES, calls=calls)


SETS = {
    'raw': seek('a.raw', (500, 0), (10, 1), (-20, 2)),
    'forward': seek('b.acm', (300, 0)),
    'forward-far': seek('b.acm', (2500, 0)),
    'back': seek('b.acm', (40, 0)),
    'to-start': seek('b.acm', (0, 0)),
    'where-it-is': seek('b.acm', (100, 0)),
    'from-here-and-end': seek('b.acm', (10, 1), (-200, 2)),
    'with-start-forward': seek('c.acm', (300, 0)),
    'with-start-back': seek('c.acm', (20, 0), (0, 0)),
    'other-origin': seek('b.acm', (300, 7)),
}
