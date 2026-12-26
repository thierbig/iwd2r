"""0x4F5B90 CMessagePartyGold::CMessagePartyGold(BBDHH) [thiscall ctor].

Vanilla (evidence docs/evidence/4F5B90.md): base CMessage(H,H) prologue
inlined -- bFeedback (stack arg 1, BOOLEAN) -> BYTE this+0x11, bAdj
(stack arg 2, BOOLEAN) -> BYTE this+0x10, gold (stack arg 3) -> DWORD
this+0xC, caller (stack arg 4) -> this+8, target (stack arg 5) ->
this+4, derived vtable 0x848C20 -> this+0.  Ours (src/CMessage.cpp:15612)
`CMessagePartyGold(bFeedback, bAdj, gold, caller, target)` stores
m_bFeedback (native 0011), m_bAdjustment (native 0010), m_gold (native
000C; ours CMessage.h:1053) through the out-of-line base ctor --
declared arg order (feedback before adj) matches vanilla's store
targets.  vptr_norm makes the vptr store-order difference final-state
neutral; the payload stores compare directly.  set3-garbage pushes dead
high-word garbage on the sub-dword params: both sides must mask at the
declared BYTE width.  Returns 'ptr'.  sizeof 0x14 both sides (highest
store BYTE +0x11).
"""

CASE = {
    'name': 'CMessagePartyGold::CMessagePartyGold',
    'short': 'MsgPartyGold::ctor',
    'exe': 0x4F5B90,
    'ours': 'CMessagePartyGold::CMessagePartyGold',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x14,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
    'vptr_norm': True,
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    lits = {k: blk_alloc(4) for k in ('bFeedback', 'bAdj', 'gold',
                                      'caller', 'target')}
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('bFeedback', lits['bFeedback'], 4, 'val'),
                 ('bAdj', lits['bAdj'], 4, 'val'),
                 ('gold', lits['gold'], 4, 'val'),
                 ('caller', lits['caller'], 4, 'val'),
                 ('target', lits['target'], 4, 'val')])
    for k, v in inp.items():
        if k in lits:
            m.set_arg(k, 0, struct.pack('<I', v & 0xFFFFFFFF))
    return m


SETS = {
    # earned gold with feedback and adjustment
    'set1-basic': dict(bFeedback=1, bAdj=1, gold=500, caller=7, target=42),
    'set2-zeros': dict(),
    # BOOLEAN params with dead high-word garbage: only the low BYTEs may
    # land at +0x10/+0x11
    'set3-garbage': dict(bFeedback=0xABCD1101, bAdj=0xBEEF2202,
                         gold=0x7FFFFFFF, caller=0xCAFE1111,
                         target=0xD00D2222),
    'set4-sentinel': dict(bFeedback=0xFF, bAdj=0xFF, gold=0xFFFFFFFF,
                          caller=0x11223344, target=0x55667788),
}
