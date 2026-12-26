"""0x7AAC70 CVoice::GetChannel

The channel of the attached sound (its +0x40) when there is one, else the
voice's own (+0xC).
"""
import struct

CASE = {
    'name': 'CVoice::GetChannel',
    'short': 'CVoice::GetChannel',
    'exe': 0x7AAC70,
    'ours': ('map', '?GetChannel@CVoice@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CVoice',
    'this_size': 0x14,
    'members': ('m_pSound', 'm_nChannel'),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import make, poke
    import layout
    m, addr = make(CASE, side, pe, addrs, ctx,
                   {'m_nChannel': struct.pack('<i', 7)}, blocks=[('sound', 0x100)])
    at = (0x40 if side == 'orig' else
          layout.our_offsets(ctx['pdb'], 'CSound')['m_nChannel'][0])
    poke(m, addr['sound'] + at, 21)
    poke(m, m.this_addr + ctx['off'][side]['m_pSound'],
         addr['sound'] if inp['sound'] else 0)
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))
    return m


SETS = {
    'own':   dict(sound=False),
    'sound': dict(sound=True),
}
