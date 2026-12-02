"""0x52C8C0 CProjectileBAM::SetSequenceDirection(this, pVidCell)

Evidence docs/evidence/52C8C0.md: NULL cell falls back to m_animation
(+0x192); nothing when field_1D8 == 1 or when the cached direction
+0x1DA already shows m_nDirection +0x1DC; sixteen directions fold
0/8->0, 1/7/9/15->1, 2/6/10/14->2, 3/5/11/13->3, 4/12->4 (jump table
0x52C9B0, default asserts line 4930 / 0x1342); eight fold (d/2)*2 to
0/2/4 (0x52C9F0/0x52CA00, default 0x1365); any other count sets
nothing; then, for the own animation cell only, +0x1DA = m_nDirection
(raw word copy at 0x52C99B/0x52C9A2).  The listing compare is
`cmp word ptr [edi+0x1da], ax` (0x52C8EA) -- raw 16-bit equality.

Callees stubbed on both sides: CUtil::UtilAssert 0x780C00 (cdecl 4
args -- ours is the ported CUtil::UtilAssert) with all four args
masked to 0, because the exe passes its own line id (0x1342 / 0x1365)
and string pointers ours cannot share; the comparison keeps the
presence and order of the assert, not its text.  The stub is
`noreturn` on BOTH sides: ours is __declspec(noreturn), so MSVC emits
no stack cleanup after the call and the next bytes are the following
assert arm's prologue (ours 0x6DE3BD -> 0x6DE3C2; the 8-dir arm even
falls through into it) -- a returning stub would resume inside that
arm, so the run ends at the call and the comparison is the recorded
termination.  (The exe side does continue -- caller cleans with
`add esp, 0x10` at 0x52C990 into the tail at 0x52C993 -- so the tail
write after an assert is covered on the exe semantics by the non-assert
sets; here the assert sets compare one masked call and stop.)
CVidCell::SequenceSet 0x7AE290 (thiscall 1 arg pop 4, writes word
[ecx+0xC6] and returns TRUE -- stubbed, so the recorded call is the
observable).

Sets cover both early outs, every 16-direction residue class, the
8-direction even folds plus the -1 truncation corner ((-1/2)*2 == 0
--> sequence 0, no assert) and -2/16 defaults, a count that matches no
arm (4), and the tail's false arm (external cell: sequence set on the
external block, cache NOT written).
"""

import struct

from cases import SENT

CASE = {
    'name': 'CProjectileBAM::SetSequenceDirection',
    'short': 'ProjectileBAM::SetSeqDir',
    'exe': 0x52C8C0,
    'ours': 'CProjectileBAM::SetSequenceDirection',
    'convention': 'thiscall',
    'this_class': 'CProjectileBAM',
    'this_size': 0x2A2,
    'members': ('m_animation', 'field_1D8', 'field_1DA', 'm_nDirection'),
    'field_mapped': True,
    'extra': {'ua_orig': 0x780C00,
              'ua_ours': ('map', 'CUtil::UtilAssert'),
              'ss_orig': 0x7AE290,
              'ss_ours': ('map', 'CVidCell::SequenceSet')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same addresses on both sides
    off = ctx['off'][side]
    this = blk_alloc(0x2A2)
    arg = blk_alloc(4)
    cell = blk_alloc(4)                    # the 'ext' external vidcell block
    ptr = {'null': 0, 'anim': SENT['vidcell'], 'ext': cell}[inp['cell']]
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x2A2,
                [('pVidCell', arg, 4, 'val')])
    m.set_this(off['m_animation'], struct.pack('<I', SENT['vidcell']))
    m.set_this(off['field_1D8'], struct.pack('<H', inp['count']))
    m.set_this(off['field_1DA'], struct.pack('<H', inp['cache']))
    m.set_this(off['m_nDirection'], struct.pack('<H', inp['dir'] & 0xFFFF))
    m.set_arg('pVidCell', 0, struct.pack('<I', ptr))
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['ua_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'default': {'ret': 0},
                'noreturn': True,
                'arg_masks': [0, 0, 0, 0]})
    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['ss_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 1}})
    return m


SETS = {
    'set01-count1-early':    dict(count=1, dir=7, cache=0, cell='null'),
    'set02-cached-early':    dict(count=16, dir=5, cache=5, cell='null'),
    'set03-negcached-early': dict(count=16, dir=0xFFF7, cache=0xFFF7, cell='null'),
    'set04-16-d0':           dict(count=16, dir=0, cache=1, cell='null'),
    'set05-16-d7':           dict(count=16, dir=7, cache=1, cell='null'),
    'set06-16-d10':          dict(count=16, dir=10, cache=1, cell='null'),
    'set07-16-d3':           dict(count=16, dir=3, cache=1, cell='null'),
    'set08-16-d12':          dict(count=16, dir=12, cache=1, cell='null'),
    'set09-16-d15':          dict(count=16, dir=15, cache=1, cell='null'),
    'set10-16-dneg1':        dict(count=16, dir=-1, cache=1, cell='null'),
    'set11-16-d16':          dict(count=16, dir=16, cache=1, cell='null'),
    'set12-8-d0':            dict(count=8, dir=0, cache=1, cell='null'),
    'set13-8-d14':           dict(count=8, dir=14, cache=1, cell='null'),
    'set14-8-d12':           dict(count=8, dir=12, cache=1, cell='null'),
    'set15-8-dneg2':         dict(count=8, dir=-2, cache=1, cell='null'),
    'set16-8-dneg1':         dict(count=8, dir=-1, cache=1, cell='null'),
    'set17-count4-tailonly': dict(count=4, dir=5, cache=1, cell='null'),
    'set18-extcell-nowrite': dict(count=16, dir=6, cache=1, cell='ext'),
    'set19-owncell-explicit': dict(count=16, dir=5, cache=0, cell='anim'),
}
