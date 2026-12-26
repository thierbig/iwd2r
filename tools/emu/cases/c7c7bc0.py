"""0x7C7BC0 AudioDecoder_Read(decoder, buf, size).

The run creates a decoder on a synthetic stream (tools/emu/music_model.py),
reads and closes it.  Compared: the samples, the three header values, every
byte of the decoder and its buffers, the sizes allocated and freed, and what is
asked of the read callback.  The set fails if the original does not enter this
function.  malloc, free and the callback are models; nothing of adecode.cpp is.
"""

import music_model as mm

CASE = mm.decoder_case('AudioDecoder_Read', 0x7C7BC0)
build = mm.build_decoder(CASE)

SETS = {
    **mm.CHAIN,
    'odd-size': dict(stream=mm.acm(3, 16, 2, seed=12), reads=[37, 1]),
    'size-zero': dict(stream=mm.acm(3, 16, 2, seed=12), reads=[0]),
    'past-the-end': dict(stream=mm.acm(2, 8, 2, seed=13), reads=[100, 100]),
    'sample-count-mid-block': dict(stream=mm.acm(2, 8, 2, seed=13, samples=41), reads=[200]),
    'wide-samples-clamped': dict(stream=mm.acm(4, 16, 2, seed=14, formats=[16]), reads=[1024]),
}
