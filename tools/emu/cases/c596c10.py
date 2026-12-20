"""emu case 0x596C10 CInfCursor::CInfCursor() -- cursor member init.

exe (listing-verified 0x596C10-0x596CC9): SEH frame (five states, handler
push 0x821513); CResCell::CResCell 0x77F3F0 on this+4 @0x596c31 and
this+0x86 @0x596c42; CVidCell::CVidCell 0x7ACD70 on this+0x108/+0x1E2/
+0x2BC @0x596c52/c62/c72; CInfToolTip::CInfToolTip 0x597E20 on
this+0x396 @0x596c82; then the scalar tail -- dword [esi] = 0 @0x596c8b
(ebx zeroed @0x596c36: this class's +0 slot gets a LITERAL ZERO on both
sides, no per-image vptr constant), dwords +0x9F2/+0x9EE/+0xA02/+0x9FA/
+0x9FE = 0 @0x596c8d-a5, byte +0xA06 = 0 @0x596cab, dword +0x9F6 =
0xffffffff (m_nCurrentCursor = -1) @0x596cb1; returns eax=esi @0x596cbb.

ours (objdump 0x628800, map ??0CInfCursor@@QAE@XZ): the identical order
via ILTs -- CResCell (call 0x419583 @0x62882c and @0x62883e), CVidCell
(call 0x4041f1 @0x62884d/c5c/c6b), CInfToolTip (call 0x416c61
@0x62887a) -- and the SAME store set in the SAME order: dword (%esi) = 0
@0x62887f, dwords +0x9f2/+0x9ee/+0xa02/+0x9fa/+0x9fe = 0
@0x628887-af, byte +0xa06 = 0 @0x6288b9, dword +0x9f6 = 0xffffffff
@0x6288c0.  ours sets eax=esi EARLY (@0x628885, before the stores) where
exe sets it last -- the returned value is identical either way and eax
is not a memory write.  EBP frame + /GS cookie read ds:0xeb3640
# lint: ok (own .data address) @0x628813; five unwind funclets match the
exe's five SEH states.

Stubbing (c597e20 / c596cd0 twin pattern): the three member ctors are
stubbed COMPARED no-action at each side's real call target -- their real
bodies reach engine state (CVidCell builds a CVidImage + CResRef and
pushes a shared static; CInfToolTip builds CVidFont/CStrings/CSound; a
planted 0x99 this block is not a live object) -- so calls_eq still gates
the six-call construction order (2x CResCell at +4/+0x86, 3x CVidCell at
+0x108/+0x1E2/+0x2BC, CInfToolTip at +0x396).  No construct_array stub
is needed here: the tooltip ctor is stubbed whole, before its CString
array internals would run.

vptr_norm is kept True for twin-case uniformity, but its zap never fires:
both sides store literal 0 into this+0, not a per-image vtable constant.

Expected verdict: the scalar store sets match in value, shape, and order,
so a plain EQUAL (not merely EQUAL(state)) is expected; the SEH state
stores and /GS cookie canary land on the stack and are dropped.

dirty-fields plants sentinels over the whole touched band (+0x0,
+0x9EE..+0xA02 dwords, byte +0xA06): all eight stores must fire
unconditionally, including the -1 at m_nCurrentCursor +0x9F6.
"""

import struct

CASE = {
    'name': 'CInfCursor::CInfCursor',
    'short': 'InfCursor ctor: compared member-ctor order + scalar stores over planted this',
    'exe': 0x596C10,
    'ours': ('map', '??0CInfCursor@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CInfCursor',
    'this_size': 0xA10,
    'members': (),
    'field_mapped': False,
    'returns': 'ptr',
    'vptr_norm': True,
    'extra': {
        'rescell': 0x77F3F0,
        'rescell_ours': ('map', '??0CResCell@@QAE@XZ'),
        'vcctor': 0x7ACD70,
        'vcctor_ours': ('map', '??0CVidCell@@QAE@XZ'),
        'tipctor': 0x597E20,
        'tipctor_ours': ('map', '??0CInfToolTip@@QAE@XZ'),
    },
}

# every store site of both sides, planted nonzero in the dirty set
# (exe highest touch is byte +0xA06; +0x9F6 must end 0xffffffff)
DIRTY = [
    (0x000, struct.pack('<I', 0x7BADD00)),
    (0x9EE, struct.pack('<I', 0x1BADD00)),
    (0x9F2, struct.pack('<I', 0x2BADD00)),
    (0x9F6, struct.pack('<I', 0x3BADD00)),
    (0x9FA, struct.pack('<I', 0x4BADD00)),
    (0x9FE, struct.pack('<I', 0x5BADD00)),
    (0xA02, struct.pack('<I', 0x6BADD00)),
    (0xA06, struct.pack('<B', 0x77)),
]


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc, BLK_PTR, BLK_LO

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    BLK_PTR[0] = BLK_LO          # both sides must plant at the same blk base
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.uc.mem_write(this, bytes([inp['fill']]) * size)
    if inp.get('dirty'):
        for off, val in DIRTY:
            m.set_this(off, val)
    for nm, key in (('CResCell::CResCell', 'rescell'),
                    ('CVidCell::CVidCell', 'vcctor'),
                    ('CInfToolTip::CInfToolTip', 'tipctor')):
        m.add_stub({'name': nm, 'kind': 'code', 'addr': a(key),
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'default': {'ret': 0}})
    return m


SETS = {
    'init': dict(fill=0x99),
    'zeroed': dict(fill=0x00),
    'dirty-fields': dict(fill=0x99, dirty=1),
}
