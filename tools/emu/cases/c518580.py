"""0x518580 CMultiplayerSettings::sub_518580(playerID, characterSlotBeingViewed)

Stores which character a player is looking at.  The portrait slot (this one
does go by portrait order, 0x5185AE) becomes -1 when GetShare fails or the
character has no hit points left; the exe does not release the share, ours
neither.  Not covered: an id the network does not know, where the exe stores
through index -1 (0x518637) and ours stores nothing.
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::sub_518580',
    'short': 'mpset sub_518580',
    'exe': 0x518580,
    'ours': ('map', '?sub_518580@CMultiplayerSettings@@QAEXIH@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': mp.THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': mp.EXTRA,
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path

    m = mp.build(side, inp, pe, addrs, [('playerID', inp['id']), ('slot', inp['slot'])])
    hit_points = 0x5C0                          # 0x5185EE
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        hit_points = layout.our_offsets(pdb, 'CGameSprite')['m_baseStats'][0] \
            + layout.our_offsets(pdb, 'CCreatureFileHeader')['m_hitPoints'][0]
    m.uc.mem_write(m.world.sprite + hit_points, struct.pack('<h', inp['hp']))
    m.world.start['sprite'] = m.world.read(*m.world.watched['sprite'])
    return m


W = dict(id=0x202, slot=2, hp=10)

SETS = {
    'alive': W,
    'dead': dict(W, hp=0),
    'below-zero': dict(W, hp=-3),
    'one-hit-point': dict(W, hp=1),
    'none': dict(W, slot=-1),
    'invisible-player': dict(W, id=0x404),
    'retries': dict(W, deny=(4, 5, 4, 0)),
    'no-object': dict(W, deny=(3,)),
    'past-the-party': dict(W, slot=5, deny=(3,)),
    'bad-slot': dict(W, slot=6, assert_text=False),
}
