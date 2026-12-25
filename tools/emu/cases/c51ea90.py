"""0x51EA90 CProjectile::AddEffect

The effect's projectile type dword (exe +0x9C) becomes the projectile's WORD
type (+0x6E), zero-extended, and the effect goes to the tail of the effect
list (+0x7E).  The list, the effect and the effect's field are all compared.
"""
import struct

CASE = {
    'name': 'CProjectile::AddEffect',
    'short': 'CProjectile::AddEffect',
    'exe': 0x51EA90,
    'ours': ('map', '?AddEffect@CProjectile@@QAEXPAVCGameEffect@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectile',
    'this_size': 0x192,
    'members': ('m_projectileType', 'm_effectList'),
    'field_mapped': True,
    'extra': {
        'addtail_orig': 0x7FBE4E,
        'addtail_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import make, poke, stub
    import layout
    m, addr = make(CASE, side, pe, addrs, ctx,
                   {'m_projectileType': struct.pack('<H', inp['type'])},
                   blocks=[('effect', 0x200)], args=[('pEffect', 0)])
    poke(m, addr['pEffect'], addr['effect'])
    at = (0x9C if side == 'orig' else
          layout.our_offsets(ctx['pdb'], 'CGameEffect')['m_projectileType'][0])
    m.uc.mem_write(addr['effect'], b'\xA5' * 0x200)
    m.sents['m_effectList'] = m.this_addr + ctx['off'][side]['m_effectList']
    stub(m, 'CPtrList::AddTail', addrs['addtail_' + side], 'thiscall', 1)
    m.at_end.append(lambda: ['effect.m_projectileType',
                             bytes(m.uc.mem_read(addr['effect'] + at, 8)).hex()])
    return m


SETS = {
    'arrow': dict(type=0x11),
    'word':  dict(type=0xFFFE),                  # zero-extended into the dword
}
