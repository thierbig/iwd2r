"""0x4B9270 CAbilityId::operator=(const CAbilityId&) -- plain member copy.

exe 0x4B9270 (36 instrs, ret 4 thiscall): word copies [edi]->[esi] at
+0/+2/+4 (m_itemType/m_itemNum/m_abilityNum); CResRef at +6 through
exe CResRef::operator= 0x78AC30 (sret-thiscall ret 8: the callee writes
the 8 bytes into ecx=dst AND into the caller's sret scratch -- the
sret write lands on each side's own frame stack and is dropped from
the kept-write compare); word +0xE (m_targetType); dwords +0x10/+0x14/
+0x18; bytes +0x1C/+0x1D; word +0x1E; `mov eax,esi` returns this.

ours: identical member copies; m_res goes through ours' compat
CResRef::operator= (same sret shape, its scratch is also a frame
local).  No stubs at all: every callee is real code on both sides,
so any unexpected callee shows up as a call-record DIFF (free
regression tripwire, Callees: None).

Sets plant distinguishable nonzero values in `other` (the emu `this`
starts zeroed, so a skipped store shows as 0 vs planted); empty and
full 8-char resrefs pin the CResRef copy bounds.
"""

import struct

CASE = {
    'name': '0x4B9270 CAbilityId::operator=',
    'short': 'AbilityId::operator=',
    'exe': 0x4B9270,
    'ours': ('map', '??4CAbilityId@@QAEAAV0@ABV0@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAbilityId',
    'this_size': 0x20,
    'members': (),
    'field_mapped': False,
    'returns': 'ptr',
    'vptr_norm': False,
    'image': [],
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    other = blk_alloc(size)

    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size, [])
    m.arg_blocks = [('other', other, size, 'ref')]

    body = pack('<hhh', inp['itemType'], inp['itemNum'], inp['abilityNum'])
    body += pack('<8s', inp['res'].encode().ljust(8, b'\0')[:8])
    body += pack('<h3iBBh', inp['targetType'], inp['f10'], inp['f14'],
                 inp['f18'], inp['nClass'], inp['f1d'], inp['f1e'])
    assert len(body) == 0x20, len(body)
    m.set_arg('other', 0, body)
    return m


W = dict(itemType=-2, itemNum=-3, abilityNum=-4, res='RESREF01',
         targetType=7, f10=0x11111111, f14=0x22222222, f18=0x33333333,
         nClass=5, f1d=0x7F, f1e=-300)
SETS = {
    'typical': W,
    'empty-res': dict(W, res=''),
    'full-res': dict(W, res='ABCDEFGH', itemType=0x7FFF, f1e=0x7FFF),
}
