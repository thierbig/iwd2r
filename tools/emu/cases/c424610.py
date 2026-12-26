"""Case 0x424610 -- CBaldurChitin::TranslateType(int nType, CString& sRes) override.

Both bodies are pure resref-extension switches (exe listing 0x424610..0x4247b4,
annotated /tmp/t112/424610.txt; ours src/CBaldurChitin.cpp TranslateType, map
?TranslateType@CBaldurChitin@@UAEXHAAVCString@@@Z @0x490980):

- Exe: nType > 0x802 -> default (0x42478f); == 0x802 -> INI arm (0x42477e);
  (nType-0x3E9) unsigned <= 0x15 -> jump table 0x4247A0 (22 entries, dumped
  with pefile); every arm is `mov ecx,[esp+8]; push <rdata literal>; call
  0x7FCD57 (CString::operator=(LPCSTR)); ret 8`.  Default arm: mov edx,[esp+8];
  push edx; push eax; call 0x790E10 (CChitin::TranslateType base) with ECX
  still holding `this`.  Neither body ever derefs ECX -- a tiny `this` is
  faithful.
- Base 0x790E10 (annotated /tmp/t112/790e10.txt): ==0x3E8 BAM, ==0x3EB TIS,
  ==0x3EC MOS, -0x3EC-0x60==0 (1100) BAH, (nType-1)<=5 table 0x790ED4
  (1 BMP, 2 RES-default, 3 RES-default, 4 WAV, 5 WFX, 6 PLT), default RES --
  same operator= callee, same `ret 8`.  Ours' base runs REAL on both sides
  (map ?TranslateType@CChitin@@UAEXHAAVCString@@@Z @0x4a0f80), so the
  delegation chain and every base arm are compared too, not assumed.
- Ours: same switch (src/CBaldurChitin.cpp): 1001 WED, 1002 CHU, 1005 ITM,
  1006 SPL, 1007 BCS, 1008 IDS, 1009 CRE, 1010 ARE, 1011 DLG, 1012 2DA,
  1013 GAM, 1014 STO, 1015 WMP, 1016 EFF, 1017 BS, 1018 CHR, 1019 VVC,
  1020 VEF, 1022 RES, 2050 INI, default -> CChitin::TranslateType.

Stub contract (same NAME per side so streams compare):
- CString_op_assign RECORDED both sides: exe 0x7FCD57 / ours
  ??4CString@@QAEAAV0@PBD@Z, thiscall 1 stack arg, callee pops 4 (VC6 ret 4).
  arg_cstr [None, True] derefs the pushed literal on each side, so the
  recorded token is 'cstr:WED' / 'cstr:CHU' / ... -- WHICH extension each
  arm picks is compared by content, immune to the per-image rdata addresses.
  Receiver (ECX = the sRes argument) normalizes to the shared arg block on
  both sides.  No-write: sRes is an out CString the caller owns; running the
  real operator= would drag the whole CString/heap machinery in for zero
  extra observability (the literal IS the output).
- Nothing else is stubbed: dispatch arithmetic, the 0x4247A0 / 0x790ED4
  jump tables and the base delegation all run REAL on both sides.

Plants: `this` is a zeroed 0x10 blk (never touched -- both listings prove
ECX is only reloaded, never dereferenced); sRes is a zeroed 0x40 'ref' block
(the operator= stub never writes it).  Poison is meaningless here: the only
memory either body touches is the sRes pointer it passes through, and the
stub records the literal instead.

SETS cover every distinct arm target on both levels plus edges: all 20
override literals (1001..1020, 1022), INI 2050, table-default 1021,
range-underflow 1000 (base BAM), 1003/1004 (base TIS/MOS), 1100 (base BAH),
base table 1/2/4/5/6 (2 exercises base default RES via table), above-range
2051, far above-range 999999, sub-range -1 (signedness edge on the 0x802
compare), 0 (dec-underflow on the base's (eax-1)<=5 check).

Expected verdict: EQUAL per set; returns 'void' (both sides `ret 8`, EAX
garbage); call streams exactly one CString_op_assign per set (two for none --
every set here hits exactly one literal; the RES sets show the base default).
"""
import struct

# exe listing literals (see docstring citations)
EXE_ASSIGN = 0x7FCD57     # CString::operator=(LPCSTR)
EXE_BASE = 0x790E10       # CChitin::TranslateType(int, CString&)

CASE = {
    'name': 'CBaldurChitin::TranslateType',
    'short': 'resref-extension switch + CChitin base delegation, real both sides',
    'exe': 0x424610,
    'ours': ('map', '?TranslateType@CBaldurChitin@@UAEXHAAVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {
        'assn': EXE_ASSIGN,
        'assn_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'base': EXE_BASE,
        'base_ours': ('map', '?TranslateType@CChitin@@UAEXHAAVCString@@@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO  # same block addresses both sides
    this = blk_alloc(CASE['this_size'])
    ntblk = blk_alloc(4)
    srblk = blk_alloc(0x40)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nType', ntblk, 4, 'val'), ('sres', srblk, 0x40, 'ref')])
    m.set_arg('nType', 0, struct.pack('<i', inp['nType']))

    # RECORDED both sides: the literal stream, compared by CONTENT.
    # VC6 __thiscall callee pops its own stack arg (exe `ret 4`).
    m.add_stub({'name': 'CString_op_assign', 'kind': 'code',
                'addr': addrs['assn'] if side == 'orig' else addrs['assn_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_cstr': [None, True], 'default': {'ret': 0}})
    return m


SETS = {}
for _n, _ext in ((1001, 'wed'), (1002, 'chu'), (1005, 'itm'), (1006, 'spl'),
                 (1007, 'bcs'), (1008, 'ids'), (1009, 'cre'), (1010, 'are'),
                 (1011, 'dlg'), (1012, 'tda'), (1013, 'gam'), (1014, 'sto'),
                 (1015, 'wmp'), (1016, 'eff'), (1017, 'bs'), (1018, 'chr'),
                 (1019, 'vvc'), (1020, 'vef'), (1022, 'res')):
    SETS[f'ovr-{_n}-{_ext}'] = dict(nType=_n)
SETS.update({
    'ovr-2050-ini': dict(nType=2050),          # == 0x802 special-cased before the table
    'ovr-1021-default': dict(nType=1021),      # in-table hole -> base default RES
    'base-1000-bam': dict(nType=1000),         # nType-0x3E9 wraps unsigned -> default;
                                               #  base ==0x3E8 BAM arm
    'base-1003-tis': dict(nType=1003),
    'base-1004-mos': dict(nType=1004),
    'base-1100-bah': dict(nType=1100),
    'base-1-bmp': dict(nType=1),
    'base-2-res': dict(nType=2),               # base-table hole -> base default RES
    'base-4-wav': dict(nType=4),
    'base-5-wfx': dict(nType=5),
    'base-6-plt': dict(nType=6),
    'edge-2051-default': dict(nType=2051),     # just above the 0x802 gate
    'edge-999999-default': dict(nType=999999),
    'edge-neg1': dict(nType=-1),               # signedness edge on the 0x802 compare
    'edge-0': dict(nType=0),                   # dec-underflow on base (eax-1)<=5
})
