"""0x7C82E0 AudioDecoder_Close(decoder).

The run creates a decoder on a synthetic stream (tools/emu/music_model.py),
reads and closes it.  Compared: the samples, the three header values, every
byte of the decoder and its buffers, the sizes allocated and freed, and what is
asked of the read callback.  The set fails if the original does not enter this
function.  malloc, free and the callback are models; nothing of adecode.cpp is.
"""

import music_model as mm

CASE = mm.decoder_case('AudioDecoder_Close', 0x7C82E0)
build = mm.build_decoder(CASE)

ONE = mm.acm(3, 16, 1, seed=15)

SETS = {
    'after-reading': dict(stream=mm.acm(3, 16, 2, seed=15), reads=[64]),
    'levels0-no-history': dict(stream=mm.acm(0, 16, 2, seed=15), reads=[8]),
    'unread': dict(stream=mm.acm(3, 16, 2, seed=15)),
    # the last one frees the shared scale table, the next one makes a new one
    'then-a-new-one': dict(stream=ONE + ONE, chunk=len(ONE), reads=[64], again=True),
}
