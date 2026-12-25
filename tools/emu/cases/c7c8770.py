"""0x7C8770 bytes_init, a file static that ours inlines, so it is measured where it is
used.

The run creates a decoder on a synthetic stream (tools/emu/music_model.py),
reads and closes it.  Compared: the samples, the three header values, every
byte of the decoder and its buffers, the sizes allocated and freed, and what is
asked of the read callback.  The set fails if the original does not enter this
function.  malloc, free and the callback are models; nothing of adecode.cpp is.
"""

import music_model as mm

CASE = mm.decoder_case('bytes_init', 0x7C8770)
build = mm.build_decoder(CASE)

SETS = {
    'opens': dict(stream=mm.acm(2, 8, 1), close=False),
    'no-memory': dict(stream=mm.acm(2, 8, 1), close=False, fail_malloc=1),
}
