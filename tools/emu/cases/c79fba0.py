"""CVidInf::RenderPointerImage(CVidCell*, INT, INT, INT, INT, CRect) — exe 0x79FBA0.

Cursor number-badge renderer: draws pPointerVidCell, then (nNumber > 0) builds a
local CVidCell on the "NUMBER" resref, tints it like the pointer, and draws the
decimal digits of nNumber right-to-left stepping x by 5, clipped by rClip, until
the x budget or the digit count runs out.

exe (VC6, iwd2.exe 0x79FBA0, 268 instrs):
  - ctor CVidCell::CVidCell 0x7ACD70 on local [E-0xE8]
  - guard Render via vtable slot +8 on pPointerVidCell
    (args nSurface, x, y, &rClip, 0, 0, this->m_dwCursorRenderFlags [this+0xC], -1)
  - UTIL_ASSERT(bResult) — 0x25D6 / ChVideo.cpp; ret-1 stubs keep the lane dormant
    (exe's assert lane returns and continues; ours' is fatal, so it is not compared)
  - nNumber > 0 gate, then the exe INLINES CVidCell::SetResRef's two-stage resref
    cache (holders at E-0x40/E-0x30, helpers 0x78AB40/0x78ABB0/0x78AD40/0x78AC30,
    Demand 0x786DF0 on g_pChitin+0x542, timeouts 1000/1100).  Our rebuild calls
    SetResRef out of line — our source marks this "// NOTE: Uninline." (deliberate
    deviation).  The fixture leaves the exe CResRef local and its holder lanes
    zero (stubbed ctor + unicorn zero-fill), so both cache compares hit and the
    exe cache block executes zero calls; ours' SetResRef call is inline_ok'd and
    likewise dropped from the compared sequence.  That middle block is the part
    that is not compared.
  - SequenceSet-equiv 0x7AE290 (exe receiver = local+4 base subobject, ours =
    local — receivers masked, arg 0 compared)
  - GetTintColor 0x7ACD40 on pPointerVidCell+4 (receiver compared), SetTintColor
    0x7ACD60 on the local (receiver masked, tint arg compared)
  - GetCurrentFrameSize 0x7AD800 / GetCurrentCenterPoint 0x7AD520 on pPointerVidCell
    (out-params never written -> zero stack -> size=point=(0,0) both sides, so the
    clamps reduce to max(...-7, 9) = 9 deterministically)
  - loop: FrameSet 0x7ADFF0(nDigit) then Render 0x7AEAD0(nSurface, pt.x, pt.y,
    &rClip, 0, 0, m_dwCursorRenderFlags, -1) on the local, pt.x -= 5 per iteration;
    the exe checks the x bound at the loop head and carries nCurr in esi (body iff
    rem>0 || quot>0), ours checks nCurr>0 && pt.x in the while — same draw sequence
  - dtor CVidCell::~CVidCell 0x7AD0F0 on the local before ret 0x24

No stub ret drives control flow here (the only ret-consuming branch is the guard
Render bResult, whose zero side leads to the assert lane that differs in fatality);
flow sensitivity is proven by the nNumber series 0/5/25/105/1000 flipping the
compared Render call count (0/1/2/2/3 with the default x budget).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CVidInf::RenderPointerImage',
    'short': 'CVidInf_RenderPointerImage',
    'exe': 0x79FBA0,
    'ours': ('map', '?RenderPointerImage@CVidInf@@QAEXPAVCVidCell@@HHHHVCRect@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x200,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'render': 0x7AEAD0,
        'render_ours': ('map', '?Render@CVidCell@@UAEHHHHABVCRect@@PAVCVidPoly@@HIH@Z'),
        'ctorcell': 0x7ACD70,
        'ctorcell_ours': ('map', '??0CVidCell@@QAE@XZ'),
        'dtorcell': 0x7AD0F0,
        'dtorcell_ours': ('map', '??1CVidCell@@QAE@XZ'),
        'ctorref': 0x78A990,
        'ctorref_ours': ('map', '??0CResRef@@QAE@PBD@Z'),
        'setresref_ours': ('map', '?SetResRef@CVidCell@@QAEXABVCResRef@@HHH@Z'),
        'seqset': 0x7AE290,
        'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
        'gettint': 0x7ACD40,
        'gettint_ours': ('map', '?GetTintColor@CVidImage@@QAEIXZ'),
        'settint': 0x7ACD60,
        'settint_ours': ('map', '?SetTintColor@CVidImage@@QAEXI@Z'),
        'getframesize': 0x7AD800,
        'getframesize_ours': ('map', '?GetCurrentFrameSize@CVidCell@@QAEHAAVCSize@@E@Z'),
        'getcenter': 0x7AD520,
        'getcenter_ours': ('map', '?GetCurrentCenterPoint@CVidCell@@QAEHAAVCPoint@@E@Z'),
        'frameset': 0x7ADFF0,
        'frameset_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
}

SET_LIST = [
    ('nNumber-0', {'nn': 0}),
    ('base', {}),
    ('nn-25', {'nn': 25}),
    ('nn-105', {'nn': 105}),
    ('nn-1000', {'nn': 1000}),
    ('surface-2', {'surf': 2}),
    ('flags-77', {'flags': 0x77}),
    ('xy-neg', {'x': -40, 'y': -7}),
    ('clip-alt', {'rect': (10, 20, 300, 200)}),
    ('tint-flip', {'gt': 0x5A5A5A5A}),
]
SETS = dict(SET_LIST)


def build(side, inp, pe, addrs, ctx):
    from layout import nested_offset, our_offsets
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    BLK_PTR[0] = BLK_LO
    chi = blk_alloc(0x1A00)
    this_size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(this_size)
    vtbl = blk_alloc(0x100)
    critvtbl = blk_alloc(0x10)
    cell = blk_alloc(0x20)
    cvtbl = blk_alloc(0x20)
    pcell_cell = blk_alloc(4)
    ncell = blk_alloc(4)
    nncell = blk_alloc(4)
    xcell = blk_alloc(4)
    ycell = blk_alloc(4)
    rcell = blk_alloc(0x10)

    # ours-side live offset, asserted against the exe literal the code
    # actually uses (a mismatch here is a layout finding, not noise).
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        om = our_offsets(pdb, 'CVidInf')
        assert om['m_dwCursorRenderFlags'][0] == 0xC, om['m_dwCursorRenderFlags']
    else:
        # exe literal: m_dwCursorRenderFlags read as [this+0xC] at
        # 0x79FBCE (guard Render) and 0x79FF28 (loop Render).
        pass

    def seed(uc):
        uc.mem_write(this, b'\x77' * this_size)
        uc.mem_write(this, struct.pack('<I', vtbl))
        uc.mem_write(this + 0xC, struct.pack('<I', inp.get('flags', 0x33)))
        uc.mem_write(vtbl, b'\x66' * 0x100)
        uc.mem_write(critvtbl, b'\x55' * 0x10)
        # fake CVidCell object for pPointerVidCell: [0] = fake vtable
        uc.mem_write(cell, struct.pack('<I', cvtbl))
        # fake vtable slot +8 = Render: both sides read the guard vcall as
        # call [eax+8] (exe 0x79FC0A, ours 0x839926), and the loop Render is
        # a direct call to the same stub address.
        uc.mem_write(cvtbl + 8, struct.pack('<I', a('render')))
        uc.mem_write(pcell_cell, struct.pack('<I', cell))
        uc.mem_write(ncell, struct.pack('<i', inp.get('surf', 4)))
        uc.mem_write(nncell, struct.pack('<i', inp.get('nn', 5)))
        uc.mem_write(xcell, struct.pack('<i', inp.get('x', 137)))
        uc.mem_write(ycell, struct.pack('<i', inp.get('y', 64)))
        uc.mem_write(rcell, struct.pack('<4i', *inp.get('rect', (0, 0, 640, 480))))
        # g_pChitin stays zero: the exe's inlined SetResRef cache block only
        # touches it on the miss lane, which the zero CResRef local keeps
        # untaken; ours calls SetResRef out of line (inline_ok'd).

    args = [
        ('pCell', pcell_cell, 4, 'val'),
        ('nSurface', ncell, 4, 'val'),
        ('nNumber', nncell, 4, 'val'),
        ('x', xcell, 4, 'val'),
        ('y', ycell, 4, 'val'),
        ('rclip_l', rcell, 4, 'val'),
        ('rclip_t', rcell + 4, 4, 'val'),
        ('rclip_r', rcell + 8, 4, 'val'),
        ('rclip_b', rcell + 12, 4, 'val'),
    ]

    m = Machine(side, pe, addrs[side], 'thiscall', this, this_size, args)
    seed(m.uc)
    # re-stamp after seeding (c79f6a0/c79f950 pattern): final_state
    # REPLAYS the write log onto this_init, and this_init was snapshotted
    # (zero-fill) in _build BEFORE seed() ran.
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))
    # re-stamp the this-lane snapshot AFTER seeding so final_state replay sees the
    # seeded bytes (Machine zero-stamps this_init before seed() runs)
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    m.add_stub({'name': 'CVidCell::CVidCell', 'addr': a('ctorcell'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::~CVidCell', 'addr': a('dtorcell'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CResRef::CResRef(char const*)', 'addr': a('ctorref'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'default': {'ret': 0}})
    if side == 'ours':
        # NOTE: Uninline. — exe inlines SetResRef's resref-cache block (skipped
        # call-free by the zero CResRef local); ours calls it out of line, so it
        # is inline_ok'd out of the compared sequence.
        m.add_stub({'name': 'CVidCell::SetResRef', 'addr': a('setresref'),
                    'conv': 'thiscall', 'nargs': 4, 'pop': 0x10,
                    'inline_ok': True, 'arg_masks': [0, 0, None, None, None],
                    'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::SequenceSet', 'addr': a('seqset'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidImage::GetTintColor', 'addr': a('gettint'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None],
                'default': {'ret': inp.get('gt', 0x11223344)}})
    m.add_stub({'name': 'CVidImage::SetTintColor', 'addr': a('settint'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::GetCurrentFrameSize', 'addr': a('getframesize'),
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [None, 0, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::GetCurrentCenterPoint', 'addr': a('getcenter'),
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [None, 0, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::FrameSet', 'addr': a('frameset'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0xFFFF], 'default': {'ret': 0}})
    # serves both the guard vcall (planted at cvtbl+8) and the loop's direct call
    m.add_stub({'name': 'CVidCell::Render', 'addr': a('render'),
                'conv': 'thiscall', 'nargs': 8, 'pop': 0x20,
                'arg_masks': [0, None, None, None, None, None, None, None, None],
                'default': {'ret': 1}})
    if side == 'ours':
        m.add_stub({'name': '@__security_check_cookie@4', 'addr': a('secchk'),
                    'conv': 'cdecl', 'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'keep_eax': True, 'default': {'ret': 0}})

    return m
