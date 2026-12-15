"""0x579860 CProjectileSingleTarget::SetSequenceDirection(this, pVidCell)

Evidence docs/evidence/579860.md: NULL cell falls back to m_animation
(+0x192); nothing when field_1D8 == 1 or when the cached direction
+0x1DA already shows m_nDirection +0x1DC; sixteen directions pick
their own face (0->0, 15/1->1, 14/2->2, 13/3->3, 12/4->4, jump table
0x579A10), while 5/6/7/8 mirror the opposite face unless the
animation has its own (byte +0x2A0 nonzero: `mov al,[edi+0x2a0]`
+ `test` at 0x5798B4/0x5798D0/0x5798EC/0x579912) -- 5->(2A0?3:5),
6->(2A0?2:6), 7->(2A0?1:7), 8->(2A0?0:8); out of range asserts line
907 / 0x38B.  Eight fold (d/2)*2 via signed sar/shl (0x579965.. --
so d = -1 folds to 0 and takes the sequence-0 arm, no assert) to
0/2/4 (jmp table 0x579A50, default 0x3AE).  Two pick straight
{0,4,8,12} -> 0 and the twelve others -> 1 (byte table 0x579A78,
jmp table 0x579A70, default 0x3CE).  Any other count sets nothing.
Then, for the own animation cell only, +0x1DA = m_nDirection (raw
word copy at 0x5799FD/0x579A04).  The listing compare is
`cmp word ptr [edi+0x1da], ax` (0x57988A) -- raw 16-bit equality.

Callees stubbed on both sides: CUtil::UtilAssert 0x780C00 (cdecl 4
args -- ours is the ported CUtil::UtilAssert) with all four args
masked to 0 (exe line ids 0x38B/0x3AE/0x3CE and string pointers
cannot compare across images); the comparison keeps the presence and
order of the assert.  The stub is `noreturn` on BOTH sides: ours is
__declspec(noreturn), so MSVC emits no stack cleanup after the call
and the next bytes belong to another arm -- a returning stub would
resume inside wrong code, so the run ends at the call and the
comparison is the recorded termination.  (The exe side does continue
-- caller cleans with `add esp, 0x10` at 0x5799F2 into the tail at
0x5799F5 -- so the tail behaviour after an assert is covered by the
non-assert sets.)  CVidCell::SequenceSet 0x7AE290 (thiscall 1 arg
pop 4, writes word [ecx+0xC6] and returns TRUE -- stubbed, so the
recorded call is the observable).

Sets cover both early outs (including the negative-cached set that
guards the 0x57988A 16-bit-compare fix), each direct 16-direction
face, the four mirrors off and on (plus a non-1 mirror byte), the
16/8/2 defaults with out-of-range and negative inputs, the 8-fold -1
corner, a count matching no arm (3, tail only), and both tail arms
(external cell: sequence set on the external block, cache not
written; explicit own cell: cache written).
"""

import struct

from cases import SENT

CASE = {
    'name': 'CProjectileSingleTarget::SetSequenceDirection',
    'short': 'ProjectileST::SetSeqDir',
    'exe': 0x579860,
    'ours': 'CProjectileSingleTarget::SetSequenceDirection',
    'convention': 'thiscall',
    'this_class': 'CProjectileSingleTarget',
    'this_size': 0x2C0,
    'members': ('m_animation', 'field_1D8', 'field_1DA', 'm_nDirection',
                'field_2A0'),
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
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    arg = blk_alloc(4)
    cell = blk_alloc(4)                    # the 'ext' external vidcell block
    ptr = {'null': 0, 'anim': SENT['vidcell'], 'ext': cell}[inp['cell']]
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pVidCell', arg, 4, 'val')])
    m.set_this(off['m_animation'], struct.pack('<I', SENT['vidcell']))
    m.set_this(off['field_1D8'], struct.pack('<H', inp['count']))
    m.set_this(off['field_1DA'], struct.pack('<H', inp['cache']))
    m.set_this(off['m_nDirection'], struct.pack('<H', inp['dir'] & 0xFFFF))
    m.set_this(off['field_2A0'], bytes([inp.get('mirror', 0)]))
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
    'set01-count1-early':     dict(count=1, dir=7, cache=0, cell='null'),
    'set02-cached-early':     dict(count=16, dir=5, cache=5, cell='null'),
    'set03-negcached-early':  dict(count=16, dir=0xFFF7, cache=0xFFF7,
                                   cell='null'),
    'set04-16-d0-direct':     dict(count=16, dir=0, mirror=0, cache=1,
                                   cell='null'),
    'set05-16-d15-direct':    dict(count=16, dir=15, mirror=0, cache=1,
                                   cell='null'),
    'set06-16-d2-direct':     dict(count=16, dir=2, mirror=0, cache=1,
                                   cell='null'),
    'set07-16-d13-direct':    dict(count=16, dir=13, mirror=0, cache=1,
                                   cell='null'),
    'set08-16-d12-direct':    dict(count=16, dir=12, mirror=0, cache=1,
                                   cell='null'),
    'set09-16-d5-mirroroff':  dict(count=16, dir=5, mirror=0, cache=1,
                                   cell='null'),
    'set10-16-d6-mirroroff':  dict(count=16, dir=6, mirror=0, cache=1,
                                   cell='null'),
    'set11-16-d7-mirroroff':  dict(count=16, dir=7, mirror=0, cache=1,
                                   cell='null'),
    'set12-16-d8-mirroroff':  dict(count=16, dir=8, mirror=0, cache=1,
                                   cell='null'),
    'set13-16-d5-mirroron':   dict(count=16, dir=5, mirror=1, cache=1,
                                   cell='null'),
    'set14-16-d7-mirroron':   dict(count=16, dir=7, mirror=1, cache=1,
                                   cell='null'),
    'set15-16-d8-mirroron':   dict(count=16, dir=8, mirror=1, cache=1,
                                   cell='null'),
    'set16-16-d6-mirrorbyte': dict(count=16, dir=6, mirror=0xFF, cache=1,
                                   cell='null'),
    'set17-16-dneg1-default': dict(count=16, dir=-1, mirror=0, cache=1,
                                   cell='null'),
    'set18-8-d8':             dict(count=8, dir=8, cache=1, cell='null'),
    'set19-8-d10':            dict(count=8, dir=10, cache=1, cell='null'),
    'set20-8-d4':             dict(count=8, dir=4, cache=1, cell='null'),
    'set21-8-dneg1-corner':   dict(count=8, dir=-1, cache=1, cell='null'),
    'set22-8-d16-default':    dict(count=8, dir=16, cache=1, cell='null'),
    'set23-2-d4-straight':    dict(count=2, dir=4, cache=1, cell='null'),
    'set24-2-d15-other':      dict(count=2, dir=15, cache=1, cell='null'),
    'set25-2-dneg3-default':  dict(count=2, dir=-3, cache=1, cell='null'),
    'set26-count3-tailonly':  dict(count=3, dir=5, cache=1, cell='null'),
    'set27-extcell-nowrite':  dict(count=16, dir=5, mirror=0, cache=1,
                                   cell='ext'),
    'set28-owncell-explicit': dict(count=16, dir=6, mirror=0, cache=0,
                                   cell='anim'),
}
