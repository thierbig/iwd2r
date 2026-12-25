"""0x7C8350 Create_AudioDecoder(read, data, *channels, *rate, *samples).

The run creates a decoder on a synthetic stream (tools/emu/music_model.py),
reads and closes it.  Compared: the samples, the three header values, every
byte of the decoder and its buffers, the sizes allocated and freed, and what is
asked of the read callback.  The set fails if the original does not enter this
function.  malloc, free and the callback are models; nothing of adecode.cpp is.
"""

import music_model as mm

CASE = mm.decoder_case('Create_AudioDecoder', 0x7C8350)
build = mm.build_decoder(CASE)

GOOD = mm.acm(3, 16, 2, seed=11, samples=0x12345, channels=1, rate=44100)

SETS = {
    'header': dict(stream=GOOD, close=False),
    'levels0-no-history': dict(stream=mm.acm(0, 10, 1), close=False),
    'levels12-one-row-steps': dict(stream=mm.acm(12, 1, 0), close=False),
    'wrong-magic': dict(stream=mm.acm(3, 16, 1, magic=0x46464952 & 0xFFFFFF), close=False),
    'wrong-version': dict(stream=mm.acm(3, 16, 1, version=2), close=False),
    'empty-file': dict(stream=b'', close=False),
    'no-memory-decoder': dict(stream=GOOD, close=False, fail_malloc=0),
    'no-memory-buffer': dict(stream=GOOD, close=False, fail_malloc=1),
    'no-memory-history': dict(stream=GOOD, close=False, fail_malloc=2),
    'no-memory-samples': dict(stream=GOOD, close=False, fail_malloc=3),
    'second-after-close': dict(stream=GOOD + mm.acm(2, 9, 1), reads=[64], again=True, chunk=len(GOOD)),
}
