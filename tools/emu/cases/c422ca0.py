"""Differential emu case for exe 0x422CA0 CBaldurChitin::GetCloseConfirmationStr.

Body (exe listing 0x422ca0..0x422cfb, SEH wrapper): read
m_dwCloseConfirmationStrId (this+0x49A6, 0x422cb6), build the by-value
CString return of CBaldurEngine::FetchString in a stack temp (cdecl sret
pair: push strref, push &temp, call 0x427B60, add esp,8 at 0x422cc9;
eax = &temp), assign sString = temp via CString::operator=(const
CString&) 0x7FCD07 (this = sString& at 0x422cca, rhs = eax pushed at
0x422cce), destroy the temp (0x7FCC1A at 0x422ce8), ret 4.  Ours is the
same shape (0x48cd80: strref at [ecx+0x49cc] 0x48cda3 -- live ours-side
offset via layout; FetchString through ILT 0x41e006 -> 0x4910f0,
operator= through ILT 0x40ac63 -> 0x900780 = ??4CString@@QAEAAV0@ABV0@@Z,
dtor through ILT 0x420266 -> 0x900770 = ??1CString@@QAE@XZ; ours adds a
/GS cookie push the exe lacks -- stack-only, no lane impact).

Stub design: FetchString is stubbed both sides as a cdecl 2-arg call
(arg0 = &temp masked, arg1 = strref recorded) with rets = [&temp] and a
rets_writes that materializes the returned CString object {m_pchData ->
strblk} into the temp slot -- the write lane lands on 'STACK*' both
sides and the value is the same BLK token both sides.  operator= and the
temp dtor are stubbed with their receiver/rhs lanes masked (receiver is
the sString& block, rhs is the 'STACK*' temp -- identical tokens, but
the real copy would heap-allocate); the observable pins the call stream
FetchString -> operator= -> dtor and the strref lane.

Expected verdicts: both sets EQUAL -- same stub stream and strref lane;
no non-stack writes on either side.
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: strref member offset read live.
EXE_STRREF_REL = 0x49A6   # CBaldurChitin::m_dwCloseConfirmationStrId

CASE = {
    'name': 'CBaldurChitin::GetCloseConfirmationStr',
    'short': 'CBaldurChitin-GetCloseConfirmationStr',
    'exe': 0x422CA0,
    'ours': ('map', '?GetCloseConfirmationStr@CBaldurChitin@@UAEXAAVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurChitin',
    'this_size': 0x4B00,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'fetch': 0x427B60,
        'fetch_ours': ('map', '?FetchString@CBaldurEngine@@SA?AVCString@@I@Z'),
        'opequ': 0x7FCD07,
        'opequ_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'sdtor': 0x7FCC1A,
        'sdtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    strref_rel = EXE_STRREF_REL
    if side == 'ours':
        import layout
        strref_rel = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_dwCloseConfirmationStrId'][0]

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    sstr = blk_alloc(8)      # sString& -- the by-ref out CString
    strdata = blk_alloc(0x40)  # fake CString buffer both sides point at
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('sString', sstr, 4, 'ref')])

    # -- plants ------------------------------------------------------------
    m.uc.mem_write(this + strref_rel, struct.pack('<I', inp['strref']))

    # -- stubs -------------------------------------------------------------
    # static CString CBaldurEngine::FetchString(UINT): cdecl, caller pops 8
    # (add esp,8 both sides); hidden sret arg0 = &temp, arg1 = strref;
    # returns eax = &temp and materializes the CString object into the
    # temp slot via rets_writes (value = strdata, same BLK token both sides)
    m.add_stub({'name': 'CBaldurEngine::FetchString', 'kind': 'code',
                'addr': a('fetch'), 'conv': 'cdecl', 'nargs': 2,
                'pop': 0, 'arg_masks': [0, None], 'ret': 'arg0',
                'rets_writes': [[(0, [strdata])]]})
    # CString& CString::operator=(const CString&): this = sString&, rhs = eax
    m.add_stub({'name': 'CString::operator=(const CString&)', 'kind': 'code',
                'addr': a('opequ'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [0, 0], 'default': {'ret': 0}})
    # CString::~CString on the temp
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': a('sdtor'), 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'arg_masks': [0], 'default': {'ret': 0}})
    return m


W = dict(strref=0x2F)

SETS = {
    # real TLK-ish strref through FetchString's recorded arg lane
    'full': dict(W),
    # different strref: same stream, lane flows through
    'alt-strref': dict(W, strref=0x7FFFFFFF),
}
