"""0x52B900 CProjectileBAM::AIUpdate

The same code as CProjectileSingleTarget::AIUpdate 0x578AB0 (every compare,
divisor, constant and call checked against 0x52B900-0x52BD1D; only the assert
line differs), so the fixture and the input sets of c578ab0 are used here.
See that module for the decode, the planted objects and what stays undriven
(a sprite without an animation, a failed operator new).

Compared more strictly than there: the receiver of CSound::SetCoordinates must
be m_sound (+0xEE) and the position handed to AddToArea must be m_pos (+6).
"""
from cases import c578ab0

CASE = {
    **c578ab0.CASE,
    'name': 'CProjectileBAM::AIUpdate',
    'short': 'CProjectileBAM::AIUpdate',
    'exe': 0x52B900,
    'ours': ('map', '?AIUpdate@CProjectileBAM@@UAEXXZ'),
    'this_class': 'CProjectileBAM',
}


def build(side, inp, pe, addrs, ctx):
    m = c578ab0.build(side, inp, pe, addrs, ctx)
    for member in ('m_pos', 'm_sound'):
        m.sents[member] = m.this_addr + ctx['off'][side][member]
    for spec in m.stubs.values():
        if spec['name'] == 'CSound::SetCoordinates':
            spec['arg_masks'] = None
        elif spec['name'] == 'CGameObject84D624::AddToArea':
            spec['arg_masks'] = [None, None, None, None, 0xFF]
    return m


SETS = c578ab0.SETS
