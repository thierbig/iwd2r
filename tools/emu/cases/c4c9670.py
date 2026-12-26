"""0x4C9670 CGameSound::IsActive

Bit 0 of the sound object's flags dword (+0xFE = +0x6E + 0x90).
"""
import struct

CASE = {
    'name': 'CGameSound::IsActive',
    'short': 'CGameSound::IsActive',
    'exe': 0x4C9670,
    'ours': ('map', '?IsActive@CGameSound@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameSound',
    'this_size': 0x142,
    'members': ('m_soundObject',),
    'field_mapped': True,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import make
    import layout
    flags = (0xFE if side == 'orig' else
             layout.our_offsets(ctx['pdb'], 'CGameSound')['m_soundObject'][0]
             + layout.our_offsets(ctx['pdb'], 'CAreaFileSoundObject')['m_dwFlags'][0])
    m, _ = make(CASE, side, pe, addrs, ctx,
                {flags: struct.pack('<I', inp['flags'])})
    return m


SETS = {
    'off':    dict(flags=0xFFFFFFFE),
    'on':     dict(flags=1),
    'on-all': dict(flags=0xFFFFFFFF),
}
