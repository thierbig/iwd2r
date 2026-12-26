"""0x7AE2B0 CVidCell::SetPalette(RGBQUAD* pPalette, int nEntries, USHORT nType)
-- m_cPalette reload + unconditional dirty-flag store.

exe (0x7AE2B0): reads pPalette BEFORE pushing esi (`mov eax,[esp+4]`
0x7AE2B0), then `test eax,eax` / `mov esi,ecx` (0x7AE2B5-0x7AE2B7).
nonnull arm: nEntries [esp+0xc] and nType [esp+0x10] are passed RAW
(0x7AE2BF/0x7AE2C3-0x7AE2C5 -- no clamping, negative/large values go
through untouched) to CVidPalette::SetPalette 0x7BF390 on
&this->m_cPalette (`lea ecx,[esi+8]` 0x7AE2C6), then
`mov dword [esi+0xcc],1` (0x7AE2CE) -- m_bPaletteChanged = TRUE.
null arm: nType := word [0x85E848] (CVidPalette::TYPE_RESOURCE, the
exe .data word reads 0; ours' static const CVidPalette::TYPE_RESOURCE
in src/CVidPalette.cpp:15 is also 0 -- verified both, no mutation set),
calls the same SetPalette(NULL, 0, TYPE_RESOURCE) and stores
`mov dword [esi+0xcc],0` (0x7AE2EF) -- FALSE.  Both arms `ret 0xc`.

CVidPalette::SetPalette is stubbed name-matched on BOTH sides (exe
0x7BF390, ours the map symbol), compared: it is a trivial 3-store
forwarder, so stubbing it makes the row's contract "the exact
(pPalette, nEntries, nType) triple reaches the callee and the flag
store follows" -- the stub's compared call args pin the triple, and
the flag writes are the only state effect.  arg 0 (&m_cPalette) is NOT
masked: both sides must place m_cPalette at this+8 (exe `lea [esi+8]`,
ours PDB layout.our_offsets CVidCell m_cPalette == 8), so the call-seq
arg compare proves the member offset.

Offsets: the exe flag offset 0xcc is pinned from the disassembly above;
ours' m_bPaletteChanged is resolved live (layout.our_offsets, class
CVidCell -- ours' CVidImage is a DIFFERENT class; resolving from it
silently seeds the wrong member).

Sets cover: the plain nonnull reload (flag 0 -> 1); raw pass-through of
odd arguments (nEntries -7, nType 0x1234 -- no clamping either side);
the null arm (all-null args, flag 0 -> 0, callee sees NULL/0/0); and
the flag OVERWRITE set -- flag pre-seeded 1 on both sides at each
side's own offset, null args, proving the FALSE store is unconditional
(a side that skipped the store would leave 1 and DIFF in final state;
without the pre-seed a skipped store on a zeroed block would be
invisible).
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CVidCell::SetPalette',
    'short': 'VidCell::SetPal',
    'exe': 0x7AE2B0,
    'ours': ('map', '?SetPalette@CVidCell@@QAEXPAURGBQUAD@@HG@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidCell',
    'this_size': 0x120,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'setp_orig': 0x7BF390,
        'setp_ours': ('map', '?SetPalette@CVidPalette@@QAEXPAURGBQUAD@@HG@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    pal = blk_alloc(0x10)
    a1 = blk_alloc(4)
    a2 = blk_alloc(4)
    a3 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pPalette', a1, 4, 'val'), ('nEntries', a2, 4, 'val'),
                 ('nType', a3, 4, 'val')])
    m.uc.mem_write(a1, p('<I', pal if inp['pal'] else 0))
    m.uc.mem_write(a2, p('<i', inp['entries']))
    m.uc.mem_write(a3, p('<I', inp['ntype']))

    # dirty flag: exe 0xcc pinned from 0x7AE2CE/0x7AE2EF; ours live.
    if side == 'orig':
        flag = 0xCC
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        flag = layout.our_offsets(pdb, 'CVidCell')['m_bPaletteChanged'][0]
    if inp['preset']:
        m.uc.mem_write(this + flag, p('<I', 1))

    m.add_stub({'name': 'CVidPalette::SetPalette', 'kind': 'code',
                'addr': addrs['setp_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 0xC,
                # callee ret 0xc at 0x7bf390's tail; arg 0 (&m_cPalette,
                # this+8) deliberately unmasked -- the call-seq arg
                # compare pins ours' m_cPalette offset
                'default': {'ret': 0}})
    return m


def _s(pal, entries, ntype, preset=False):
    return dict(pal=pal, entries=entries, ntype=ntype, preset=preset)


SETS = {
    'nonnull': _s(True, 256, 1),
    'nonnull_passthrough': _s(True, -7, 0x1234),
    'null': _s(False, 0, 0),
    'flag_overwrite': _s(False, 0, 0, preset=True),
}
