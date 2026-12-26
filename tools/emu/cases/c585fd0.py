"""0x585FD0 CSpell::CSpell(CResRef res).

exe ctor: SEH frame (fs:[0] chain mapped in the emu, unwind never
exercised); CResRef::CResRef() 0x78A960 zeroes cResRef (this+8) FIRST,
pRes=0, temp="", bLoading=0 -- so the `arg != cResRef` guard is really
`arg != ""` and CRes::CancelRequest 0x77E370 (needs pRes != 0) is
UNREACHABLE here; its stub is still installed so a spurious record
DIFFs instead of hiding.  arg != "" -> CDimm::GetResObject(&arg,
0x3ee=1006, 1) 0x786DF0: fail -> pRes=0 + cResRef=""; success ->
pRes=result, bLoading=1, CRes::Request 0x77E610, cResRef=arg.
CResRef operator=/operator!=/operator== run REAL on both sides (ours
is CSpell::CSpell -> CResHelper<CResSpell,1006>::SetResRef
(src/CRes.h), same arm structure; final cResRef written by real
operator= either way).  The 8-byte by-value CResRef arg is pushed as
two 'val' dwords off one block (list order [lo, hi] -> reversed push
puts lo at the lower address).

GetResObject's recorded this is masked to 0: it is g_pChitin (+ the
CChitin-internal cDimm sub-object offset) on both sides, and pinning
ours' internal offset as a number is banned (LIVE OURS OFFSETS); the
stubbed callee's this carries no semantic value.

this_class None: CSpell.h has no /* 0xNN */ offset comments and a
CResHelper<CResSpell> template base, so the exe PDB has no CSpell
layout; planted by hand, ours-side offsets asserted live from the
build PDB (LIVE OURS OFFSETS).  Exe-side offsets pinned from the exe:
bLoading 0x0 / pRes 0x4 / cResRef 0x8.
"""

import struct

CASE = {
    'name': 'CSpell::CSpell',
    'short': 'CSpell::CSpell',
    'exe': 0x585FD0,
    'ours': '??0CSpell@@QAE@VCResRef@@@Z',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {'gro_orig': 0x786DF0,
              'gro_ours': ('map', '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
              'cancel_orig': 0x77E370,
              'cancel_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
              'request_orig': 0x77E610,
              'request_ours': ('map', '?Request@CRes@@QAEHXZ')},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    if side == 'ours':
        import layout
        co = layout.our_offsets(ctx['pdb'], 'CSpell')
        assert co['bLoading'] == (0x0, 4) and co['pRes'] == (0x4, 4) \
            and co['cResRef'] == (0x8, 8)

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    res = blk_alloc(0x60)
    argblk = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])

    # Garbage pre-state: the ctor must reset bLoading/pRes/cResRef before
    # its guard reads them (proves ours' CResHelper base ctor zeroes too).
    m.set_this(0, struct.pack('<II8s', inp['pre_bl'], inp['pre_pr'],
                              inp['pre_ref']))
    m.set_this(argblk - this, inp['resref'])
    # 8-byte by-value arg: two 'val' dwords, [lo, hi] -> reversed push
    # leaves lo at [esp+4].
    m.arg_blocks = [('argLo', argblk, 4, 'val'),
                    ('argHi', argblk + 4, 4, 'val')]

    m.add_stub({'name': 'CDimm::GetResObject', 'kind': 'code',
                'addr': addrs['gro_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, 0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF],
                'default': {'ret': res if inp['gro_ret'] == 'res' else 0}})
    # Unreachable after the ctor zeroes pRes -- a record here is a finding.
    m.add_stub({'name': 'CRes::CancelRequest', 'kind': 'code',
                'addr': addrs['cancel_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CRes::Request', 'kind': 'code',
                'addr': addrs['request_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    return m


SETS = {
    # empty arg: no stub calls at all; ctor still resets the garbage
    'empty': dict(resref=bytes(8), pre_bl=0x77, pre_pr=0x66,
                  pre_ref=b'PREVRES1', gro_ret=0),
    # GetResObject fails: pRes stays 0, cResRef = "", no Request
    'fail': dict(resref=b'SPWI101\0', pre_bl=0, pre_pr=0,
                 pre_ref=bytes(8), gro_ret=0),
    # GetResObject succeeds: bLoading=1, pRes=res, Request, cResRef=arg
    'success': dict(resref=b'SPWI101\0', pre_bl=0, pre_pr=0,
                    pre_ref=bytes(8), gro_ret='res'),
    # garbage pre-state with a non-empty arg: proves the reset survives
    # the whole arm walk (and that CancelRequest never fires)
    'reset-garbage': dict(resref=b'SPWI102\0', pre_bl=7, pre_pr=8,
                          pre_ref=b'PREVRES1', gro_ret='res'),
}
