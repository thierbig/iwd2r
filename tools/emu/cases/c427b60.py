"""0x427B60 CBaldurEngine::FetchString(DWORD dwStrId) (ours
src/CBaldurEngine.cpp:590, static CString (DWORD) -- SA-mangling on
both images; the CString return is the hidden sret pointer: exe frame
arg1=sret@+4, dwStrId@+8 (bare `ret`, caller cleans; ours' cdecl
frame sret@ebp+8, dwStrId@ebp+0xC).  Listing 0x427B60..0x427C1E (exe,
end verified): SEH frame (sub esp,0x6c, strRes@sret-region... strRes
local at E+4); exe's CString default ctor is INLINED as [E+4] =
0x8C1758 (the VC6 empty-string static) with [E]=0; CSound ctor 0x7A8BB0
on strRes.cSound (E+8 = strRes+4) @0x427B95; eax = [0x8CF6DC]
g_pBaldurChitin, CTlkTable::Fetch 0x7941D0 this=eax+0x1CAC (inline
GetTlkTable), args (dwStrId=[E+0x80]@0x427B9A, &strRes.szText=E+4)
@0x427BBA -- returns bool al; if FALSE: operator=(LPCTSTR) 0x7FCD57
(strRes.szText, "" literal 0x8C5CF8) @0x427BCC; copy-construct the
return: CString_Construct 0x7FC98F(this=sret ptr esi=[E+0x7C]@0x427BD2,
&strRes.szText) @0x427BE0; teardown CSound::~CSound 0x7A8E20
@0x427BF9 then CString_Destruct 0x7FCC1A @0x427C07; eax = esi (the
sret ptr) and bare ret.

STR_RES layout is IDENTICAL on both images (this row pins it):
szText (CString) @+0, cSound (CSound) @+4 -- exe: szText@E+4/cSound@E+8,
ours: cSound ctor thunk 0x40755e -> ??0CSound@@QAE@XZ at ebp-0x74 =
strRes(ebp-0x78)+4, Fetch receives ebp-0x78, operator= on ebp-0x78.
Construction order szText-then-cSound and teardown cSound-then-szText
match on both sides, so the compared call lanes line up exactly.

Fixture (c427c20 family shape): snd/sndd COMPARED (nargs 0 pop 0,
masks [0]); fetch COMPARED with masks [None,None,None] (this =
chitin+0x1CAC both sides -- ours routes GetTlkTable through a real
call, stubbed ours-only inline_ok with default ret chitin+0x1CAC so
the lane matches exe's inline deref @0x427BAC) and default ret =
inp['fetch_ok'] with rets_writes [[(1,[0,0,0])]] writing an empty
CString state through stack_args[1] (&szText, symmetric -- stack_args
is nargs-only, ECX holds this); sequ
(operator=(LPCTSTR)) COMPARED masks [None, 0] -- fires ONLY in the
fail set on both sides, proving the !Fetch branch; strcp (the sret
copy ctor) COMPARED masks [None,None] (this = the sret block, arg =
STACK*); strd COMPARED masks [0] (exactly one CString dtor per side,
same relative slot after sndd).  ours-only inline_ok singles:
strc0 ??0CString@@QAE@XZ (exe inlines it as the [E+4]=0x8C1758 store),
tlk GetTlkTable, sec @__security_check_cookie@4 (ours' GS tail call
0x40C590; exe is pre-GS VC6).  The "" literal addresses (exe
0x8C5CF8, ours 0xC494EB) are masked in the sequ lane; dwStrId flows
through the compared fetch arg2 lane.

Sets: ok (Fetch TRUE -- sequ never fires), fail (Fetch FALSE -- both
sides take the operator=("") arm), alt-ref (different dwStrId through
the fetch lane).  Expected verdicts: all three EQUAL.
"""

import struct

CASE = {
    'name': 'CBaldurEngine::FetchString',
    'short': 'FetchString',
    'exe': 0x427B60,
    'ours': ('map', '?FetchString@CBaldurEngine@@SA?AVCString@@I@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'snd': 0x7A8BB0,    # exe CSound::CSound (STR_RES::cSound)
        'snd_ours': ('map', '??0CSound@@QAE@XZ'),
        'sndd': 0x7A8E20,   # exe CSound::~CSound
        'sndd_ours': ('map', '??1CSound@@UAE@XZ'),
        'fetch': 0x7941D0,  # exe CTlkTable::Fetch (this=chitin+0x1CAC)
        'fetch_ours': ('map', '?Fetch@CTlkTable@@QAEEIAAUSTR_RES@@@Z'),
        'sequ': 0x7FCD57,   # exe CString::operator=(LPCTSTR), fail arm
        'sequ_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'strcp': 0x7FC98F,  # exe CString copy ctor -> the sret
        'strcp_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'strd': 0x7FCC1A,   # exe CString_Destruct (szText temp)
        'strd_ours': ('map', '??1CString@@QAE@XZ'),
        'chitin': 0x8CF6DC,  # exe g_pBaldurChitin static
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        # ours-only singles (exe inlines all three)
        'strc0': 0x0,       # ours' CString default ctor (exe: [E+4]=0x8C1758)
        'strc0_ours': ('map', '??0CString@@QAE@XZ'),
        'tlk': 0x0,         # ours' GetTlkTable (exe: inline eax+0x1CAC)
        'tlk_ours': ('map', '?GetTlkTable@CBaldurChitin@@QAEAAVCTlkTable@@XZ'),
        'sec': 0x0,         # ours' GS tail call (exe is pre-GS VC6)
        'sec_ours': ('map', '@__security_check_cookie@4'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    p = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    BLK_PTR[0] = BLK_LO

    sret_cell = blk_alloc(4)
    sret_obj = blk_alloc(0x20)
    ref_cell = blk_alloc(4)
    chitin = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'cdecl', 0, 0,
                [('sret', sret_cell, 4, 'val'),
                 ('ref', ref_cell, 4, 'val')])
    w = m.uc.mem_write
    w(sret_cell, p('<I', sret_obj))
    w(ref_cell, p('<I', inp['strref']))
    # exe derefs this inline (@0x427BA1); ours loads it for the stubbed
    # GetTlkTable call.  the stub's compared this-lane lands on
    # chitin+0x1CAC on both sides.
    w(a('chitin'), p('<I', chitin))

    # STR_RES::cSound ctor/dtor -- COMPARED pair (c427c20 family shape)
    m.add_stub({'name': 'CSound::CSound', 'kind': 'code', 'addr': a('snd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CSound::~CSound', 'kind': 'code', 'addr': a('sndd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    # CTlkTable::Fetch(dwStrId, &strRes.szText) -> bool al.  writes an
    # empty CString state through the &szText pointer (stack_args[1]),
    # symmetric on both sides.
    m.add_stub({'name': 'CTlkTable::Fetch', 'kind': 'code',
                'addr': a('fetch'), 'conv': 'thiscall', 'nargs': 2,
                'pop': 8, 'arg_masks': [None, None, None],
                'default': {'ret': inp['fetch_ok']},
                'rets_writes': [[(1, [0, 0, 0])]]})
    # fail arm: szText = "" -- fires only in the fail set, both sides
    m.add_stub({'name': 'CString::operator=(LPCSTR)', 'kind': 'code',
                'addr': a('sequ'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None, 0]})
    # the sret copy-construct (eax stays = the sret ptr on both sides)
    m.add_stub({'name': 'CString::CString(const CString&)', 'kind': 'code',
                'addr': a('strcp'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None, None]})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': a('strd'), 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'arg_masks': [0]})
    # ours-only singles (exe inlines them), representation mechanics
    m.add_stub({'name': 'CString::CString', 'kind': 'code', 'addr': a('strc0'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'inline_ok': True})
    m.add_stub({'name': 'CBaldurChitin::GetTlkTable', 'kind': 'code',
                'addr': a('tlk'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None], 'inline_ok': True,
                'default': {'ret': chitin + 0x1CAC}})
    m.add_stub({'name': '__security_check_cookie', 'kind': 'code',
                'addr': a('sec'), 'conv': 'cdecl', 'nargs': 0, 'pop': 0,
                'arg_masks': [], 'inline_ok': True})
    return m


W = dict(fetch_ok=1, strref=0x2BC)

SETS = {
    # Fetch TRUE: sequ never fires, copy flows straight to the sret
    'ok': dict(W),
    # Fetch FALSE: both sides take the szText = "" arm (compared sequ)
    'fail': dict(W, fetch_ok=0),
    # different dwStrId through the compared fetch arg lane
    'alt-ref': dict(W, strref=0x1234),
}
