"""CASE 0x43F060 CBaldurProjector::ResolveMovieFileName(
       const CResRef& cResRef, CString& sMovieFileName) -> BOOL
(projector 'find the .mve on disk' helper; ours' port carries a #guess).

Fixture: `this` is an unused reserved block (the body never derefs it on
either side: exe reads no [ecx]); arg1 is an 8-byte CResRef block planted
per set ("MOVIE1" or all-zero); arg2 is a zeroed CString object block --
the ONLY kept-lane write in the whole row is the exe's empty-string
operator= on it at 0x43f0be (0x7fcd57, "" literal 0x8c5cf8), whose stored
own-image pointer vptr_norm normalizes.  A chitin blob is planted as
g_pChitin in each side's global (exe literal 0x8CF6D8; ours
('map','?g_pChitin@@3PAVCChitin@@A')) because the exe reads
[[g_pChitin]+0x1916] for the CAliasList this-ptr (0x43f0f5..0x43f0fb);
ours' CChitin::lAliases offset is pinned to the same 0x1916 by the header
static_assert (src/CChitin.h:300) and re-asserted here via layout.

Seams (each verified against the listings, exe 0x43f060..0x43f219 vs ours'
map-resolved callees):
 1. CResRef::GetResRefStr (exe 0x78aa30 called at 0x43f08e with sret
    &sBaseName; ours ?GetResRefStr@CResRef@@QBE?AVCString@@XZ): stubbed
    both sides -- the real bodies allocate a CString.  rets_writes plants
    the same canonical m_pchData (a "GAMERES" block) into the sret object
    so the following operator+=(const CString&) deref reads identical
    bytes; 'ret':'arg0' returns the sret pointer like a real sret call.
 2. CResRef::operator!=(LPCTSTR) (exe 0x78ab40 at 0x43f0ca vs "" literal
    0x8c5cf8; ours ??9CResRef@@QBEHPBD@Z): stubbed both sides with the
    per-set branch answer (the sets drive the branch, not the compare
    guts; the exe's arm compares an 8-byte resref against "" inline).
 3. CString construction/assignment: ctor(LPCTSTR) (exe 0x7fcc88 at
    0x43f0a3, sFileName=""), operator=(LPCTSTR) (exe 0x7fcd57 at
    0x43f0be sMovieFileName="" and at 0x43f0e0/0x43f14e/0x43f1a0 the
    "hd0:\\override\\"/"hd0:\\data\\"/"cd2:\\data\\" literals 0x8a7148/
    0x8a7134/0x8a7128), operator+=(const CString&) (exe 0x7fcfe6 at
    0x43f0ee/0x43f15c/0x43f1ae += sBaseName) and operator+=(LPCTSTR)
    (exe 0x7fcfaa at 0x43f0fc/0x43f16a/0x43f1bc += ".mve" 0x8a7140),
    dtor (exe 0x7fcc1a at 0x43f1f7/0x43f20b): all stubbed under the SAME
    names on both sides with action 'assign_ecx' -- exe refcount dance
    and ours' alloc-copy both reduce to the one observable store
    dst.m_pchData = src (deref=False for LPCTSTR sources, deref=True to
    read sBaseName's planted m_pchData for the const CString& overload).
    All inline_ok=True.
 4. CAliasList::ResolveFileName(CString&, CString&) (exe 0x781ac0 called
    at 0x43f112; ours ?ResolveFileName@CAliasList@@QAEHABVCString@@AAV2@@Z):
    COMPARED stub, inline_ok False; per-set scripted 'rets' sequence
    models the alias hit/miss per path (arg0 = chitin+0x1916, same
    deterministic address both sides; &sFileName masked -- dropped stack
    lane; &sMovieFileName kept, same address both sides).
 5. FindFirstFileA (exe indirect `call dword ptr [0x8472e8]` at
    0x43f12a/0x43f183/0x43f1d8 -- 'iat' stub writes the magic into that
    slot; ours ILT 0x417715 -> ?FindFirstFileA@@YAPAXPBDPAUWIN32_FIND_DATAA@@@Z):
    COMPARED.  The conventions DIFFER per side: the exe imports kernel32's
    __stdcall FindFirstFileA (callee pops 8 -- its epilogue
    `add esp,0x154; ret 8` at 0x43f223/0x43f229 relies on it), so the
    orig stub pops 8; ours' compat wrapper is __cdecl and OUR CALLER
    cleans (`add esp,8` at 0x494189/0x4941f3/0x494259), so the ours stub
    pops 0.  default ret = per-set handle or 0xFFFFFFFF
    (INVALID_HANDLE_VALUE).  The WIN32_FIND_DATAA buffer is never read by
    the caller on either side, so no fixture writes are needed for it.
 6. FindClose (exe `call dword ptr [0x8472ec]` at 0x43f1e5; ours
    ?FindClose@@YAHPAX@Z): COMPARED, same convention split (orig __stdcall
    pop 4, ours __cdecl pop 0 with a caller-side `add esp,4`), default
    ret 0; only fires on a FindFirstFileA hit (exe 0x43f1df..0x43f1e5
    sets ebp=1).

Sets (exe path order hd0:\\override\\, hd0:\\data\\, cd2:\\data\\; ours
do{}while(0) with breaks -- same sequence, same stores):
  empty        "" resref -> op!= FALSE -> ret 0, no path run at all
  hit1         resolve [1], ffa 0x1234 -> FindClose, ret 1 after path 1
  hit2         resolve [0,1] -> ret 1 after path 2
  hit3         resolve [0,0,1] -> ret 1 after path 3
  resolve-miss resolve [0,0,0] -> all alias misses -> ret 0 (ffa unreached)
  ffa-miss     resolve [1,1,1], ffa INVALID x3 -> ret 0 through all paths
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurProjector::ResolveMovieFileName',
    'short': 'ResolveMovieFileName',
    'exe': 0x43F060,
    'ours': ('map', '?ResolveMovieFileName@CBaldurProjector@@QAEHABVCResRef@@AAVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurProjector',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'vptr_norm': True,
    'image': [],
    'extra': {
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'grs': 0x78AA30,
        'grs_ours': ('map', '?GetResRefStr@CResRef@@QBE?AVCString@@XZ'),
        'neq': 0x78AB40,
        'neq_ours': ('map', '??9CResRef@@QBEHPBD@Z'),
        'cto': 0x7FCC88,
        'cto_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'ctol': 0x7FCD57,
        'ctol_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'ctc': 0x7FCFE6,
        'ctc_ours': ('map', '??YCString@@QAEAAV0@ABV0@@Z'),
        'ctapl': 0x7FCFAA,
        'ctapl_ours': ('map', '??YCString@@QAEAAV0@PBD@Z'),
        'ctd': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        'rsl': 0x781AC0,
        'rsl_ours': ('map', '?ResolveFileName@CAliasList@@QAEHABVCString@@AAV2@@Z'),
        'ffa': 0x8472E8,
        'ffa_ours': ('map', '?FindFirstFileA@@YAPAXPBDPAUWIN32_FIND_DATAA@@@Z'),
        'fcl': 0x8472EC,
        'fcl_ours': ('map', '?FindClose@@YAHPAX@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x2000)

    # arg1: the const CResRef& -- 8 bytes planted per set
    res = blk_alloc(8)
    # arg2: CString& sMovieFileName -- zeroed CString object
    sout = blk_alloc(0x10)
    # canonical GetResRefStr return: a CString whose m_pchData points here
    nameblk = blk_alloc(16)

    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size, [])
    m.arg_blocks = [('cResRef', res, 8, 'ref'),
                    ('sMovieFileName', sout, 0x10, 'ref')]
    m.set_arg('cResRef', 0, pack('<8s', inp['res'].encode().ljust(8, b'\0')[:8]))

    m.uc.mem_write(a('chitin') if side == 'ours' else 0x8CF6D8,
                   pack('<I', chitin))
    if side == 'ours':
        import layout
        off_ali = layout.our_offsets(pdb, 'CChitin')['lAliases'][0]
        assert off_ali == 0x1916, 'CChitin::lAliases drift vs exe 0x1916'
    m.uc.mem_write(nameblk, b'GAMERES\0')

    # 1. sret GetResRefStr: plant the canonical m_pchData, return the sret
    m.add_stub({'name': 'CResRef::GetResRefStr', 'kind': 'code',
                'addr': a('grs'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0], 'ret': 'arg0',
                'rets_writes': [[(0, [nameblk])]], 'inline_ok': True})
    # 2. the "" branch answer
    m.add_stub({'name': 'CResRef::operator!=(LPCTSTR)', 'kind': 'code',
                'addr': a('neq'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0],
                'default': {'ret': inp['neq']}, 'inline_ok': True})
    # 3. CString seams (same names both sides, assign_ecx observable store)
    m.add_stub({'name': 'CString::CString(LPCTSTR)', 'kind': 'code',
                'addr': a('cto'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0], 'action': 'assign_ecx', 'deref': False,
                'inline_ok': True})
    m.add_stub({'name': 'CString::operator=(LPCTSTR)', 'kind': 'code',
                'addr': a('ctol'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0], 'action': 'assign_ecx', 'deref': False,
                'inline_ok': True})
    m.add_stub({'name': 'CString::operator+=(const CString&)', 'kind': 'code',
                'addr': a('ctc'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'action': 'assign_ecx', 'deref': True,
                'inline_ok': True})
    m.add_stub({'name': 'CString::operator+=(LPCTSTR)', 'kind': 'code',
                'addr': a('ctapl'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0], 'action': 'assign_ecx', 'deref': False,
                'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': a('ctd'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}, 'inline_ok': True})
    # 4. alias resolve: COMPARED, per-set scripted returns
    m.add_stub({'name': 'CAliasList::ResolveFileName', 'kind': 'code',
                'addr': a('rsl'), 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [None, 0, None], 'rets': inp['resolve']})
    # 5/6. the FS pair: exe via its IAT slots, ours via compat wrappers.
    # Per-side pops: kernel32 FindFirstFileA/FindClose are __stdcall
    # (callee pops 8/4), so the ORIG stub pops the args; ours' compat
    # wrappers are __cdecl and OUR CALLER cleans (add esp,8 at
    # 0x494189/0x4941f3/0x494259), so the OURS stub pops 0.
    m.add_stub({'name': 'FindFirstFileA',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': 0x8472E8 if side == 'orig' else a('ffa'),
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 2, 'pop': 8 if side == 'orig' else 0,
                'arg_masks': [0, 0],
                'default': {'ret': inp['ffa']}})
    m.add_stub({'name': 'FindClose',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': 0x8472EC if side == 'orig' else a('fcl'),
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'arg_masks': [None],
                'default': {'ret': 0}})
    return m


W = dict(res='MOVIE1', neq=1, resolve=[1], ffa=0x1234)
SETS = {
    'empty': dict(W, res='', neq=0, resolve=[], ffa=0),
    'hit1': W,
    'hit2': dict(W, resolve=[0, 1]),
    'hit3': dict(W, resolve=[0, 0, 1]),
    'resolve-miss': dict(W, resolve=[0, 0, 0], ffa=0xFFFFFFFF),
    'ffa-miss': dict(W, resolve=[1, 1, 1], ffa=0xFFFFFFFF),
}
