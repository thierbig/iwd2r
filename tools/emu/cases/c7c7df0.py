"""0x7C7DF0 init_pack_tables, a file static that ours inlines, so it is measured where it is
used.

The run creates a decoder on a synthetic stream (tools/emu/music_model.py),
reads and closes it.  Compared: the samples, the three header values, every
byte of the decoder and its buffers, the sizes allocated and freed, and what is
asked of the read callback.  The set fails if the original does not enter this
function.  malloc, free and the callback are models; nothing of adecode.cpp is.
"""

import music_model as mm

CASE = mm.decoder_case('init_pack_tables', 0x7C7DF0)
build = mm.build_decoder(CASE)

CASE['image'] = [
    {'name': 'pack11_2', 'orig': 0xA0DFC8, 'ours': ('sym', 'pack11_2', 'adecode'), 'size': 128},
    {'name': 'pack3_3', 'orig': 0xA0E050, 'ours': ('sym', 'pack3_3', 'adecode'), 'size': 32},
    {'name': 'pack5_3', 'orig': 0xA0E070, 'ours': ('sym', 'pack5_3', 'adecode'), 'size': 256},
]

SETS = {
    'first-block': dict(stream=mm.acm(1, 8, 1, seed=24, formats=[0]), reads=[16]),
    # the second block finds the tables made
    'second-block': dict(stream=mm.acm(1, 8, 2, seed=24, formats=[29, 19, 22]), reads=[64]),
}
