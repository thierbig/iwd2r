"""0x780650 CResTile::CResTile() -> this, void-return ctor.

Constructor of the TIS tile resource object: base CRes::CRes runs
real, then the CResRef member ctor, three own-field zero stores, vptr.

exe decode (0x780650-0x7806A2, this=esi @0x780667, SEH frame 0x843398,
returns eax = this, plain `ret`): call CRes::CRes 0x77E250 @0x78066E
(base ctor, ecx = this); lea ecx,[esi+0x58] @0x780675 + call
CResRef::CResRef 0x78A960 @0x78067C (the embedded CResRef member
field_58); then the three own-field zero stores [esi+0x60]
(m_bParsed) / [esi+0x54] (m_pTileData) / [esi+0x50] (m_pPalette)
@0x780685-8B; vptr 0x85DB6C -> [esi] @0x78068E; mov eax,esi; SEH
restore; ret.

CRes::CRes 0x77E250 runs REAL both sides.  exe: SEH frame; call
CCriticalSection::CCriticalSection 0x7E6C5E @0x77E27B (trivial: vptr
0x85FC44 -> [this+0x20], zero [+4] = m_pvMutex CRes+0x24, ret 4);
CALLER-side vptr overwrite 0x848218 -> [this+0x20] @0x77E280;
InitializeCriticalSection(this+0x28) through IAT 0x8472D4 @0x77E28A;
zeros +0x04-+0x1C and +0x40-+0x4C; CRes vptr 0x85DA70 -> [esi]
@0x77E2B5.  ours' CRes ctor 0x6e9c20 INLINES the compat
CCriticalSection shim: vptr 0xc4b6b4 -> [this+0x20], operator
new(0x30) @0x6e9c5f for the shim CS block, null-guarded zero-fill of
the block, m_pvMutex [this+0x24] = block-or-0 @0x6e9ca4, then the
same field zeros.  Known compat-shim divergence (Task 138c): the exe
keeps the CRITICAL_SECTION inline at +0x28, ours points +0x24 at a
0x30 heap block -- the fixture collapses both representations:
orig-only InitializeCriticalSection IAT stub (stdcall 1/4,
inline_ok; nothing writes the inline CS) and ours-only operator new
??2@YAPAXI@Z stub (cdecl 1/0, ret 0 -> null path stores m_pvMutex =
0).  +0x24 planted 0 pre run: exe's real store lands 0, ours' null
path keeps 0; +0x28-+0x3C stay at the junk fill on BOTH sides; the
two CCriticalSection vptrs are per-image, compared under vptr_norm.
Everything else -- field zeros, CResRef ctor at +0x58, the three
own-field stores, final vptr -- runs real and is compared: any field
either ctor misses keeps fill bytes and DIFFs.
"""
import struct

CASE = {
    'name': 'CResTile::CResTile',
    'short': 'TIS ctor: base ctors run real, three own fields zeroed',
    'exe': 0x780650,
    'ours': ('map', '??0CResTile@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CResTile',
    'this_size': 0x64,
    'members': (),
    'field_mapped': False,
    # base/derived vptr values differ per image (exe 0x85DB6C); norm
    # compares "a vptr was stored at +0" / "+0x20".
    'vptr_norm': True,
    'returns': 'u32',
    'extra': {
        'ics_orig': 0x8472D4,   # exe IAT InitializeCriticalSection slot
        'opnew_ours': ('map', '??2@YAPAXI@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    p = lambda fmt, *v: struct.pack(fmt, *v)
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # Junk fill, then +0x24 planted 0 (see docstring: exe's real
    # store lands 0, ours' null path keeps the plant).
    m.uc.mem_write(this, bytes([inp['fill']]) * size)
    m.set_this(0x24, p('<I', 0))             # m_pvMutex

    if side == 'orig':
        # CRes::CRes calls it caller-side at 0x77E28A; the OS init of
        # the inline CRITICAL_SECTION is the compat divergence -- no-op.
        m.add_stub({'name': 'InitializeCriticalSection', 'kind': 'iat',
                    'addr': addrs['ics_orig'], 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 0}})
    else:
        # Ours' inlined shim allocates its 0x30 CS block; ret 0 takes
        # the null path -> m_pvMutex stays 0 like the exe's.
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['opnew_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
    return m


def _s(**kw):
    base = dict(fill=0x99)
    base.update(kw)
    return base


SETS = {
    'set1-zeroed': _s(fill=0x00),
    'set2-junk': _s(fill=0x99),
    'set3-dirty': _s(fill=0xEE),
}
