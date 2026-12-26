"""0x7D9570 audio_fclose.

Closes a file and lets go of the buffer.

One file at a time is read through a 32 KB buffer, the others go straight to the
C runtime.  Compared: the caller's buffer, the 32 KB buffer and its four
statics, the calls to the C runtime (models) and the return value.  Ours also
looks the name up without case, which the model skips.
"""

import music_model as mm

CASE = mm.file_case('audio_fclose', 0x7D9570)
build = mm.build_file(CASE)

SETS = {
    'buffered': dict(args=(5,), held=5, have=100, at=7, flags=1),
    'other': dict(args=(6,), held=5, rc=3),
}
