"""0x7C71A0 ByteReaderFill, a file static that ours inlines, so it is measured where it is
used.

The run creates a decoder on a synthetic stream (tools/emu/music_model.py),
reads and closes it.  Compared: the samples, the three header values, every
byte of the decoder and its buffers, the sizes allocated and freed, and what is
asked of the read callback.  The set fails if the original does not enter this
function.  malloc, free and the callback are models; nothing of adecode.cpp is.
"""

import music_model as mm

CASE = mm.decoder_case('ByteReaderFill', 0x7C71A0)
build = mm.build_decoder(CASE)

STREAM = mm.acm(4, 16, 5, seed=21)

SETS = {
    'refills': dict(stream=STREAM, reads=[2048]),
    # short answers from the file: a refill every 5 bytes, inside one value too
    'short-reads': dict(stream=STREAM, reads=[1024], chunk=5),
    'one-byte-reads': dict(stream=STREAM, reads=[256], chunk=1),
    # an empty read becomes 512 zero bytes
    'file-cut-short': dict(stream=STREAM[:200], reads=[2048]),
}
