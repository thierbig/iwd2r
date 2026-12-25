"""0x7C7C40 AudioDecoder_fill, a file static that ours inlines, so it is measured where it is
used.

The run creates a decoder on a synthetic stream (tools/emu/music_model.py),
reads and closes it.  Compared: the samples, the three header values, every
byte of the decoder and its buffers, the sizes allocated and freed, and what is
asked of the read callback.  The set fails if the original does not enter this
function.  malloc, free and the callback are models; nothing of adecode.cpp is.
"""

import music_model as mm

CASE = mm.decoder_case('AudioDecoder_fill', 0x7C7C40)
build = mm.build_decoder(CASE)

SETS = {
    **mm.CHAIN,
    # a band format that does not exist ends the sound
    'bad-format': dict(stream=mm.acm(2, 8, 2, seed=22) + b'\xff' * 40, reads=[256]),
    'count-ends-in-block': dict(stream=mm.acm(2, 8, 3, seed=23, samples=70), reads=[256]),
}
