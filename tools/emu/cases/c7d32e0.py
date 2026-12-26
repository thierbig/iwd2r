"""0x7D32E0 soundVolumeHMItoDirectSound.

Engine volume (0..0x7FFF) to hundredths of a decibel.

Compared: the Sound and every buffer by content, the statics of sound.cpp, the
calls into DirectSound, the stream, the section list and the callbacks, and the
return value.  Those are models (tools/emu/music_model.py); every helper of
sound.cpp runs for real.
"""

import music_model as mm

CASE = mm.sound_case('soundVolumeHMItoDirectSound', 0x7D32E0, returns='u32')
build = mm.build_sound(CASE)

SETS = {f'volume{v}': dict(no_sound_arg=True, args=(v,)) for v in
        (0, 1, 2, 3, 100, 327, 1000, 3276, 8192, 16383, 16384, 20000, 0x5000, 32000, 32766, 32767, 32768, 40000, -5)}
