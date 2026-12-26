"""0x7C70E0 ReadBand_Fmt3_16(decoder, column, format).

A decoder made on a synthetic stream reads its first block, which builds the
scale and pack tables, then this function is called through each side's own
ReadBand_tbl (exe 0x8BDD00) on the random bits that follow.  Compared: the
return value, every byte of the sample block and of the bit reader, the refills.
The set fails if the original does not enter this function.
"""

import music_model as mm

CASE = mm.decoder_case('ReadBand_Fmt3_16', 0x7C70E0)
build = mm.build_decoder(CASE)

SETS = mm.band_sets(range(3, 17))
