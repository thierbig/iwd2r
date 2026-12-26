"""0x7C7EA0 untransform_all, a file static that ours inlines, so it is measured where it is
used.

The run creates a decoder on a synthetic stream (tools/emu/music_model.py),
reads and closes it.  Compared: the samples, the three header values, every
byte of the decoder and its buffers, the sizes allocated and freed, and what is
asked of the read callback.  The set fails if the original does not enter this
function.  malloc, free and the callback are models; nothing of adecode.cpp is.
"""

import music_model as mm

CASE = mm.decoder_case('untransform_all', 0x7C7EA0)
build = mm.build_decoder(CASE)

SETS = {
    **mm.CHAIN,
    # more rows than one pass takes (2048 / columns - 2)
    'several-passes': dict(stream=mm.acm(8, 14, 1, seed=25), reads=[7168]),
    'columns-1024': dict(stream=mm.acm(10, 3, 1, seed=26), reads=[6144]),
}
