"""emu case 0x597E20 CInfToolTip::CInfToolTip() -- tooltip member init.

exe (listing-verified 0x597E20-0x597ED6): SEH frame; base
CVidCell::CVidCell 0x7ACD70 with ecx=this (CVidCell at offset 0); member
CVidFont::CVidFont 0x792CA0 at this+0xDA (m_font); CRT construct_array
0x7E79D2 (this+0x5EC, elem size 4, count 2, CString ctor 0x403310, dtor
0x7fcc1a); member CSound::CSound 0x7A8BB0 at this+0x5F4; then the nine
body stores word [this+0x5DA/0x5DC/0x5DE/0x5E0/0x5E4/0x5E6/0x5E8/0x5EA]
plus byte [this+0x5E2] = 0 (@0x597e87-0x597ebe); vtable 0x851734 store
LAST @0x597ec5; returns eax=this @0x597ecb.

ours (objdump 0x628910, map ??0CInfToolTip@@QAE@XZ): same construction
order via ILTs -- base CVidCell (call 0x4041f1 @0x628939), CVidFont at
+0xDA (call 0x414259 @0x628951), construct_array (call 0x40bd39 ->
??_L@YGXPAXIIP6EX0@Z1@Z, same five args @0x62896f), CSound at +0x5F4
(call 0x40755e @0x62897e) -- but stores the vtable 0xc5ccb8  # lint: ok (vptr value)
right AFTER the base ctor @0x62894b and the nine zero-stores as FOUR
dwords +0x5DA/0x5DE/0x5E2/0x5E6 plus word +0x5EA (@0x628985-0x62899d),
EBP frame + /GS cookie read ds:0xeb3640  # lint: ok (own .data address)
@0x628923.

Stubbing (c596cd0 teardown-twin pattern): the three member ctors are
stubbed COMPARED no-action at each side's real call target -- their
real bodies reach engine state (CVidCell builds a CVidImage 0x7ACA60 +
CResRef 0x78A960 and pushes shared static 0x8c5cf8; CSound ctor 0x7A8BB0
mirrors the mixer/chitin reach its dtor was stubbed for in c596cd0), and
a planted 0x99 this block is not a live object.  COMPARED keeps the
construction order (base -> m_font -> CStrings -> m_snd) in calls_eq.
construct_array is stubbed inline_ok no-action on both sides (c596cd0
stubbed its teardown twin ??_M the same way): the CString array
internals are per-image CRT and a real run would store each image's own
empty-string static into +0x5EC/+0x5F0, constants the other side can
never hold.

vptr_norm: both sides store their own vtable constant into this+0 (exe
0x851734 last @0x597ec5, ours 0xc5ccb8  # lint: ok (vptr value) second
@0x62894b) -- zapped per side to the same vptr-was-here value.

Write-shape note: exe clears the nine fields as eight words + one byte,
ours as four dwords + one word -- the same 18 bytes 0x5DA..0x5EB end
zeroed on both sides, so EQUAL(state) (seq shape differs) is the
expected pass verdict.  ours' source body (src/CInfCursor.cpp
CInfToolTip::CInfToolTip) is the nine assignments; the compiled stores
are the compiler's coalescing of them.
"""

import struct

CASE = {
    'name': 'CInfToolTip::CInfToolTip',
    'short': 'InfToolTip ctor: compared base+member ctor order over planted this',
    'exe': 0x597E20,
    'ours': ('map', '??0CInfToolTip@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CInfToolTip',
    'this_size': 0x658,
    'members': (),
    'field_mapped': False,
    'returns': 'ptr',
    'vptr_norm': True,
    'extra': {
        'vcctor': 0x7ACD70,
        'vcctor_ours': ('map', '??0CVidCell@@QAE@XZ'),
        'vfctor': 0x792CA0,
        'vfctor_ours': ('map', '??0CVidFont@@QAE@XZ'),
        'csctor': 0x7A8BB0,
        'csctor_ours': ('map', '??0CSound@@QAE@XZ'),
        'carray': 0x7E79D2,
        'carray_ours': ('map', '??_L@YGXPAXIIP6EX0@Z1@Z'),
    },
}

# the nine field_5DA..field_5EA bytes, planted nonzero in the dirty set
# (dword plants + final word so both sides' store shapes clear them all)
DIRTY = [
    (0x5DA, struct.pack('<I', 0x1BADD00)),
    (0x5DE, struct.pack('<I', 0x2BADD00)),
    (0x5E2, struct.pack('<I', 0x3BADD00)),
    (0x5E6, struct.pack('<I', 0x4BADD00)),
    (0x5EA, struct.pack('<H', 0xBEEF)),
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
    for nm, key in (('CVidCell::CVidCell', 'vcctor'),
                    ('CVidFont::CVidFont', 'vfctor'),
                    ('CSound::CSound', 'csctor')):
        m.add_stub({'name': nm, 'kind': 'code', 'addr': a(key),
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'default': {'ret': 0}})
    m.add_stub({'name': 'construct_array', 'kind': 'code', 'addr': a('carray'),
                'conv': 'stdcall', 'nargs': 5, 'pop': 20,
                'inline_ok': True, 'default': {'ret': 0}})
    return m


SETS = {
    'init': dict(fill=0x99),
    'zeroed': dict(fill=0x00),
    'dirty-fields': dict(fill=0x99, dirty=1),
}
