"""0x5AD8A0 CInfGame::SelectCharacter(this, LONG id, BOOLEAN sound), __thiscall
ret 8 -- who may be selected.

An id outside the party is refused only when it is in neither the allies list
(+0x38A8, 0x5AD8DD) nor the familiars list (+0x38C4, 0x5AD8EE).  The sets stop
at the first GetShare, which is made to fail: whether it is asked at all, and
for whom, is the answer.  The rest of the function (selecting the sprite) is
not measured here.
"""
import struct

import effect_fixture as fx

T = 'thiscall'
CASE = fx.case(0x5AD8A0, 'CInfGame', name='SelectCharacter', sig='QAEHHE@Z',
               this_size=0x4C00, extra={
                   'GetShare_orig': 0x599A50,
                   'GetShare_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
                   'Find_orig': 0x7FB41A,
                   'IsAlly_ours': ('map', '?IsAlly@CInfGame@@QAEHH@Z'),
                   'IsFamiliar_ours': ('map', '?IsFamiliar@CInfGame@@QAEHH@Z'),
                   'Portrait_ours': ('map', '?GetCharacterPortraitNum@CInfGame@@QAEFH@Z'),
               })
ALLIES, FAMILIARS, PARTY = 0x38A8, 0x38C4, 0x382E


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this, a, b = blk_alloc(0x4C00), blk_alloc(4), blk_alloc(4)
    m = Machine(side, pe, addrs[side], T, this, 0x4C00,
                [('id', a, 4, 'val'), ('sound', b, 4, 'val')])
    m.set_arg('id', 0, struct.pack('<i', inp['id']))
    party = [0x10, 0x11, 0x12, -1, -1, -1]
    if side == 'orig':
        m.set_this(PARTY, struct.pack('<6i', *party))

        def find(mc, raw):
            name = {ALLIES: 'ally', FAMILIARS: 'familiar'}[raw[0] - this]
            return int(raw[1] in inp[name]), None
        m.add_stub(dict(name='Find', kind='code', addr=addrs['Find_orig'], conv=T,
                        nargs=2, pop=8, action=find))
    else:
        def lookup(name):
            return lambda mc, raw: (int(raw[1] in inp[name]), None)

        def portrait(mc, raw):
            v = struct.unpack('<i', struct.pack('<I', raw[1]))[0]
            return (party.index(v) if v != -1 and v in party else 0xFFFF), None
        for key, fn in (('IsAlly', lookup('ally')), ('IsFamiliar', lookup('familiar')),
                        ('Portrait', portrait)):
            m.add_stub(dict(name=key, kind='code', addr=addrs[key + '_ours'], conv=T,
                            nargs=1, pop=4, action=fn))
    m.add_stub(dict(name='GetShare', kind='code', addr=addrs['GetShare_' + side], conv=T,
                    nargs=4, pop=16, arg_masks=[0, None, 0xFF, 0, None],
                    default={'ret': 1}))
    return m


SETS = {
    'set1-party': dict(id=0x11, ally=(), familiar=()),
    'set2-ally': dict(id=0x20, ally=(0x20,), familiar=()),
    'set3-familiar': dict(id=0x21, ally=(), familiar=(0x21,)),
    'set4-both': dict(id=0x22, ally=(0x22,), familiar=(0x22,)),
    'set5-stranger': dict(id=0x23, ally=(0x20,), familiar=(0x21,)),
    'set6-nobody': dict(id=-1, ally=(), familiar=()),
}
