"""0x7808E0 CResText::Demand() -> void*.

TXT resource demand: gate + parse + return.  Fixture stubs the
CString plumbing symmetric (both sides) and runs CRes::Demand real
with a stubbed CDimm::Demand leaf.

exe decode (0x7808E0-0x780969, this=esi @0x7808F8, SEH handler
0x843408): call CRes::Demand 0x77E390 @0x7808FA -> edi = pData;
gate @0x780901-0C: m_bParsed [esi+0x50] == 0 -> parse, else
GetDemands [esi+0x40] cmp 1 / jg skip; parse path @0x78090E-38:
ParseText 0x780970 (sret CString local at esp+8, arg pData) @0x780916
-> CString operator= shim 0x7FCD07 on m_string this+0x58 @0x780927
-> CString_Destruct 0x7FCC1A on the local @0x780938; re-test
m_bParsed @0x78093D: still 0 -> xor eax,eax (NULL) @0x780945; else
mov eax,edi (pData) @0x78095B.  Plain ret (thiscall, no stack args).

CRes::Demand 0x77E390 runs REAL both sides (ours src/CRes.cpp:63):
light path with field_18 [+0x18] planted 0 -- g_pChitin load, cDimm
lea +0x542, CDimm::Demand 0x783D00 (STUBBED per-side inline_ok, ret
= the planted data blk address, receiver ecx never derefs), then the
m_nResSizeActual fixup [+0x1C]==0 -> copy [+0x14] (real both sides,
one set drives it), then return pData.  The lock/heavy path is dead
under field_18=0 on both images.

CString plumbing stubbed symmetric no-action (leaf divergence, rows
7-11 precedent): exe ParseText 0x780970 (nargs 2 pop 8), operator=
shim 0x7FCD07 (nargs 1 pop 4), CString_Destruct 0x7FCC1A (nargs 0
pop 0); ours ParseText / compat ??4CString / compat ??1CString via
map.  Both sides leave m_string at the planted 0, so the compared
surface is the gate, the +0x1C fixup, and the return value.

Offsets planted at exe literals both sides (+0x14 nSize, +0x18
field_18, +0x1C m_nResSizeActual, +0x40 m_nDemands, +0x50 m_bParsed,
+0x58 m_string): the CRes/CResText layout is pinned EQUAL by rows 7-11
(c77f370/c780850 dtors zero these exact offsets on both images), so a
drift would DIFF here -- self-verifying, no blind ours-side pin.
"""
import struct

CASE = {
    'name': 'CResText::Demand',
    'short': 'TXT demand: parse gate, NULL-if-unparsed, pData return',
    'exe': 0x7808E0,
    'ours': ('map', '?Demand@CResText@@QAEPAXXZ'),
    'convention': 'thiscall',
    'this_class': 'CResText',
    'this_size': 0x60,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'u32',
    'extra': {
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'cdimmdem': 0x783D00,
        'cdimmdem_ours': ('map', '?Demand@CDimm@@QAEPAXPAVCRes@@@Z'),
        'parsetext': 0x780970,
        'parsetext_ours': ('map', '?ParseText@CResText@@QAE?AVCString@@PAX@Z'),
        'opasg': 0x7FCD07,
        'opasg_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'cstrdtor': 0x7FCC1A,
        'cstrdtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    p = lambda fmt, *v: struct.pack(fmt, *v)
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    data = blk_alloc(0x20)
    chitin = blk_alloc(0x600)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # Junk fill, then the plants.  m_pvMutex (+0x24) and m_string
    # (+0x58) zeroed so the stubbed teardown leaves never deref.
    m.uc.mem_write(this, bytes([0x66]) * size)
    m.uc.mem_write(data, b'ZTXT' + bytes([0x5A]) * 0x1C)
    m.uc.mem_write(a('gchitin'), p('<I', chitin))
    m.set_this(0x08, p('<I', data))          # m_pData
    m.set_this(0x14, p('<I', inp['nsize']))  # nSize (fixup source)
    m.set_this(0x18, p('<I', 0))             # field_18 -> light path
    m.set_this(0x1C, p('<I', inp['sizeact']))  # m_nResSizeActual
    m.set_this(0x24, p('<I', 0))             # m_pvMutex
    m.set_this(0x40, p('<I', inp['demands']))  # m_nDemands (GetDemands)
    m.set_this(0x50, p('<I', inp['parsed']))   # m_bParsed
    m.set_this(0x58, p('<I', 0))             # m_string

    # -- stubs -------------------------------------------------------------
    # CDimm::Demand: inline_ok leaf, ret = data blk (same address both
    # images); receiver chitin+0x542 never derefs. Caller pushes one stack
    # arg (exe push edi @0x77E39B) and the real callee cleans it (ret 4),
    # so the stub must pop 4 or CRes::Demand's epilogue `ret` fetches the
    # SEH push -1 = 0xffffffff (pop-0 desync).
    m.add_stub({'name': 'CDimm::Demand', 'kind': 'code',
                'addr': a('cdimmdem'), 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True,
                'default': {'ret': data}})
    # CString plumbing, symmetric no-action (see docstring).
    m.add_stub({'name': 'ParseText', 'kind': 'code',
                'addr': a('parsetext'), 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'inline_ok': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString operator=', 'kind': 'code',
                'addr': a('opasg'), 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString_Destruct', 'kind': 'code',
                'addr': a('cstrdtor'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'default': {'ret': 0}})
    return m


def _s(**kw):
    base = dict(nsize=0x1234, sizeact=0x77, demands=1, parsed=0)
    base.update(kw)
    return base


SETS = {
    'set1-unparsed': _s(parsed=0, demands=1),
    'set2-parsed-dem1': _s(parsed=1, demands=1),
    'set3-parsed-dem5-fixup': _s(parsed=1, demands=5, sizeact=0),
    'set4-unparsed-dem5': _s(parsed=0, demands=5),
    'set5-parsed-dem2': _s(parsed=1, demands=2),
}
