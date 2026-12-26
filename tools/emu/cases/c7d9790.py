"""0x7D9790 audio_fgets.

A line through the buffer; at the end of the file an empty line, not NULL.

One file at a time is read through a 32 KB buffer, the others go straight to the
C runtime.  Compared: the caller's buffer, the 32 KB buffer and its four
statics, the calls to the C runtime (models) and the return value.  Ours also
looks the name up without case, which the model skips.
"""

import music_model as mm

CASE = mm.file_case('audio_fgets', 0x7D9790, returns='ptr')
build = mm.build_file(CASE)

def line(text, size=64, **more):
    return dict(args=(bytearray(b'\xEE' * 64), size, 5), held=5, data=text, **more)


SETS = {
    'other-file': dict(args=(bytearray(64), 60, 6), held=5),
    'line': line(b'SONGA\r\n3\r\n'),
    'last-line': line(b'SONGA'),
    'too-long': line(b'0123456789' * 3, size=10),
    'at-the-end': line(b'', flags=1),
    'empty-file': line(b''),
    'end-of-the-buffer': line(b'\n', have=0x8000, at=0x7FFE),
    'one-byte': line(b'abc', size=1),
}
