import world
CASE = world.case(0x70CF90, 6078, 'CGameSprite', 'CGameSprite::Unmarshal')
SETS = {'a': {'seed': 1}}
def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
