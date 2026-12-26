"""0x579B40 CProjectile850DDC::CProjectile850DDC(szAnimation, szPuff) --
the cone projectile ctor (evidence docs/evidence/579B40.md is
read-only; this case upgrades).

Exe 0x579B40 (thiscall, ret 8 @0x579DAF): base CProjectileSingleTarget
ctor 0x577E40, then the constant stores (m_nWidth 0x2CE=200,
m_nLength 0x2D2=350, m_nPuffs 0x2D6=0, m_nHalfWidth 0x2DA=25,
field_2EE=1, m_nPuffSpacing 0x302=20, m_nPuffSpeed 0x306=35,
m_nPuffSpeedRandom 0x30A=45, m_nFrames 0x30E=15, m_nWaveInterval
0x312=5, m_bRandomPuffFrame 0x316=0, field_317=1, m_nHeight 0x328=0,
m_nType 0x32C=0, m_nFrame 0x32E=0, m_bDelivered 0x332=0, field_2A0=0,
field_2A1=1, m_bHasHeight 0x16A=1 @0x579D9A).  m_sPuff assign
(0x579B91-0x579BBD): TString receiver ebx = this+0x2DE (the copy loop
reads back [ebx+4] = +0x2E2), FreeIf 0x448D50(szPuff) then
Grow(strlen, 1) 0x44BC20 -- `mov ecx, ebx` at 0x579B92/0x579BB2 -- and
the exe's real byte copy loop fills the Grow buffer.  Branch on
strlen(szAnimation) (input-driven flip): empty -> CResRef("MMissiT")
0x78A990, field_1DE 0x1DE = 0; named -> CString(szAnimation)
0x7FCC88 @0x579CA4, CResRef(CString&) 0x78A970 @0x579CB7, CString dtor
0x7FCC1A @0x579D1A, field_1DE = 1; both arms then operator new
0x7FC95B + CVidCell ctor 0x7ACE50 -> m_animation 0x192 and
m_bHasHeight = 1.  Everything past 0x579DAF (0x579DE0 tidy helper,
0x5783E0 vtable-0x850CAC dtor, the operator-delete 0x7FC984 calls) is
the skipped delete-old-m_animation branches (fresh NULL) and SEH
unwind funclets -- never taken with a fresh this.

Ours (src/CProjectileSingleTarget.cpp:846) is the same body.  Fixture
seams: base ctor stubbed on both sides (the exe body has SEH setup and
base-region zero stores our CASE does not list; only listed member
ranges are compared, so the stubbed base is invisible); operator new +
CVidCell ctor stubbed symmetric (exe CVidCell alloc is 0xDA; ours'
sizeof differs, so new's size arg is masked); the m_sPuff helpers are
stubbed per side -- exe FreeIf/Grow are inline-ok one-sided, ours'
TString::Assign (?Assign@TString@@AAEAAV1@PBDH@Z, the out-of-line
helper the inline operator= calls) is ours-only -- all three store the
same symmetric puff buffer.  m_sPuff itself is NOT a CASE member: the
representation layouts genuinely differ (exe VC6 TString: 16-byte
object at +0x2DE with m_pData +0x2E2 / length +0x2E6 / capacity
+0x2EA; ours VS2022 24-byte std::string: SSO buffer at the object
base, size +0x10, capacity +0x14) AND the exe stores two dead bytes
ours has no member for: the low byte of the szPuff ARGUMENT POINTER
lands at both +0x2DE (0x579B98 `mov [ebx],al`) and +0x2F2 (0x579BE9
`mov al,[esp+0x38]` -> 0x579BF7 `mov [ebp+0x2F2],al`; +0x2F2 is the
exe-only field ours does not declare, src/CProjectileSingleTarget.h).
The strings lane drops each side's representation writes (entry 1: exe
16-byte object span vs ours 24-byte object span) plus a 1-byte exe
span at +0x2F2 (entry 2 -- too narrow to contain ours' capacity dword
at the same ours-space offset, already dropped by entry 1), and the
buffer CONTENT compares instead (WSO delta documented the dead
artifact byte at +0x2DE).
The resref temps live in each side's own frame, so the CResRef stub
receivers/args are masked and each stub plants the name bytes as
stores; the CVidCell ctor's compared args are the resref dwords both
stubs wrote, symmetric by construction.  The arm flip is input-driven:
sets A/C/D pass an empty szAnimation (CResRef("MMissiT") stub fires,
field_1DE = 0), set B passes "ACONET" (CString/CResRef&/CString-dtor
stubs fire, field_1DE = 1) -- proven with --verbose stub-hit counts;
puff names stay <= 11 chars so the exe's inline copy loop stays in its
fast path (no Grow-path OOM).
"""

import struct
from pathlib import Path

EXE_STUBS = {
    'base': 0x577E40, 'free': 0x448D50, 'grow': 0x44BC20,
    'new': 0x7FC95B, 'vc': 0x7ACE50, 'cs': 0x7FCC88, 'cd': 0x7FCC1A,
    'rc': 0x78A970, 'rm': 0x78A990,
}

CASE = {
    'name': 'CProjectile850DDC::CProjectile850DDC',
    'short': 'Projectile850DDC::ctor',
    'exe': 0x579B40,
    'ours': ('map', '??0CProjectile850DDC@@QAE@PBD0@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectile850DDC',
    'this_size': 0x334,
    'members': ('m_nWidth', 'm_nLength', 'm_nPuffs', 'm_nHalfWidth',
                'field_2EE', 'm_puffPoints', 'm_nPuffSpacing',
                'm_nPuffSpeed', 'm_nPuffSpeedRandom', 'm_nFrames',
                'm_nWaveInterval', 'm_bRandomPuffFrame', 'field_317',
                'm_nHeight', 'm_nType', 'm_nFrame', 'm_bDelivered',
                'm_animation', 'field_1DE', 'field_2A0', 'field_2A1',
                'm_bHasHeight'),
    'field_mapped': True,
    'vptr_norm': True,
    # string lane: m_sPuff.  Entry 1 drops each side's representation
    # writes (exe default span = the 16-byte TString object 0x2DE..0x2EE;
    # ours default span = the 24-byte std::string object, resolved live
    # below) and compares the buffer CONTENT instead.  Entry 2 exists only
    # to drop the exe's second dead byte: the 1-byte orig span at +0x2F2
    # contains exactly the `mov [ebp+0x2F2],al` store (0x579BF7) -- it
    # cannot contain exe field_2EE at +0x2EE (starts below it) or ours'
    # 4-byte capacity write (already dropped by entry 1's ours span).
    # ours offsets are filled live from the PDB (side == 'ours' in
    # build); the ints below are validation placeholders build()
    # overwrites before any run reads them (c572830 precedent).
    'strings': [{'orig': 0x2E2, 'ours': 0x2E2},
                {'orig': 0x2E2, 'ours': 0x2E2,
                 'orig_span': (0x2F2, 0x2F3)}],
    'extra': {
        'base_orig': 0x577E40,
        'base_ours': ('map', '??0CProjectileSingleTarget@@QAE@XZ'),
        'free_orig': 0x448D50,
        'grow_orig': 0x44BC20,
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'vc_orig': 0x7ACE50,
        'vc_ours': ('map', '??0CVidCell@@QAE@VCResRef@@H@Z'),
        'cs_orig': 0x7FCC88,
        'cs_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'cd_orig': 0x7FCC1A,
        'cd_ours': ('map', '??1CString@@QAE@XZ'),
        'rc_orig': 0x78A970,
        'rc_ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
        'rm_orig': 0x78A990,
        'rm_ours': ('map', '??0CResRef@@QAE@PBD@Z'),
        'asn_ours': ('map', '?Assign@TString@@AAEAAV1@PBDH@Z'),
        'memcpy_ours': ('import', 'memcpy'),
        'memmove_ours': ('import', 'memmove'),
    },
    'returns': 'void',
}


# exe offset -> member path.  The exe entry names the m_pData slot
# (object base 0x2DE + 4: the default 16-byte TString reach anchors
# there); the ours side resolves the std::string OBJECT BASE itself
# (no +4 -- the default 24-byte reach and the SSO decode anchor there).
_EXE_STRING_PATHS = {
    0x2E2: ('m_sPuff',),
}


def _resref_words(name):
    b = name.upper().encode()[:8].ljust(8, b'\0')
    return (int.from_bytes(b[:4], 'little'),
            int.from_bytes(b[4:], 'little'))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    p = struct.pack

    an_blob = blk_alloc(0x20)
    puff_blob = blk_alloc(0x20)
    an_cell = blk_alloc(8)
    puff_cell = blk_alloc(8)
    vcell = blk_alloc(0x200)
    puffbuf = blk_alloc(0x40)

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        for entry in CASE['strings']:
            # the entry names the std::string OBJECT BASE (no +4): the
            # default non-tstring ours reach [base, base+24) drops our SSO
            # buffer/size/capacity writes and decodes the SSO content
            # (ours' m_sPuff is a real std::string, not a TString).
            entry['ours'] = layout.nested_offset(
                pdb, CASE['this_class'], _EXE_STRING_PATHS[entry['orig']])
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('sAnimation', an_cell, 4, 'val'),
                 ('sPuff', puff_cell, 4, 'val')])
    # set_arg's 2nd parameter is a BYTE OFFSET WITHIN the named block (not an
    # arg index): the stack slot is built from the cell at start(), so off 0.
    m.set_arg('sAnimation', 0, p('<I', an_blob))
    m.set_arg('sPuff', 0, p('<I', puff_blob))
    m.uc.mem_write(an_blob, (inp['anim'] or '').encode()[:31] + b'\0')
    m.uc.mem_write(puff_blob, (inp['puff'] or '').encode()[:31] + b'\0')

    # base CProjectileSingleTarget ctor: stubbed both sides -- receiver
    # (this) compares, body is invisible (no listed members in it).
    m.add_stub({'name': 'CProjectileSingleTarget::CProjectileSingleTarget',
                'kind': 'code', 'addr': addrs['base_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    # operator new (exe: CVidCell alloc 0xDA; ours: sizeof(CVidCell)).
    # cdecl = CALLER pops -- both call sites do their own `add esp,4`
    # (exe 0x579CE4/0x579D66), so the stub must pop 0.  A pop:4 stub
    # plus the exe's add esp,4 desyncs esp by +4 and the `ret 8` at
    # 0x579DAF returns into the arg blob (wild heap exec, both sides).
    # NOTE: applied at the row's turn cap, NOT yet rerun.
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': vcell}})
    # CVidCell ctor: receiver is the symmetric new block; the compared
    # args are the resref dwords the CResRef stubs planted.
    m.add_stub({'name': 'CVidCell::CVidCell', 'kind': 'code',
                'addr': addrs['vc_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'ret': 'ecx'})
    if side == 'orig':
        # exe-only TString helpers (ours goes through TString::Assign):
        # receiver is this+0x2DE; Grow plants m_pData at +4 = 0x2E2 and
        # must return nonzero or the exe skips the copy loop.
        m.add_stub({'name': 'TString::FreeIf', 'kind': 'code',
                    'addr': addrs['free_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'ret': 0})
        m.add_stub({'name': 'TString::Grow', 'kind': 'code',
                    'addr': addrs['grow_orig'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'inline_ok': True,
                    'action': 'store_this',
                    'stores': [(4, 4, puffbuf)],
                    'ret': puffbuf})
    else:
        # ours' inline operator= calls the out-of-line Assign(s, len).
        plen = len(inp['puff'] or '')
        m.add_stub({'name': 'TString::Assign', 'kind': 'code',
                    'addr': addrs['asn_ours'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'inline_ok': True,
                    'action': 'store_this',
                    'stores': [(4, 4, puffbuf), (8, 4, plen)],
                    'ret': 'ecx'})
        # ours' inline operator= SSO fast path also calls CRT memmove
        # (the compiler cannot prove dst/src non-overlap) through the
        # VCRUNTIME140 IAT -- thunk 0x6e218c -> [0x1036a1c], slot IS
        # memmove, not memcpy; memcpy is stubbed too for the long-string
        # path.  An unstubbed slot keeps its raw bound value and the run
        # jumps into stale garbage (c44ba90/c4f8fa0 memcpy precedent).
        m.add_stub({'name': 'memmove', 'kind': 'iat',
                    'addr': addrs['memmove_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    # arm-2 string temps: receivers live in each side's own frame, so
    # mask them; szAnimation itself is a symmetric blob pointer.
    m.add_stub({'name': 'CString::CString', 'kind': 'code',
                'addr': addrs['cs_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'ret': 'ecx'})
    # the temp dtor is inline_ok on BOTH sides: same call, same (masked)
    # receiver, but VC7 destroys the szAnimation temp after the new +
    # CVidCell pair (exe 0x579D1A follows 0x579CB7) while VS2022 orders it
    # before the allocation -- a compiler temp-lifetime codegen artifact
    # with no observable state effect, so its call-list position is not a
    # semantic compare (vptr_norm precedent).
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'inline_ok': True, 'ret': 'ecx'})
    # the CResRef temps: mask receiver+arg (both per-side addresses),
    # plant the resref bytes as stores -- the CVidCell ctor's compared
    # args read them back.
    lo, hi = _resref_words(inp['anim'] or 'MMISSIT')
    m.add_stub({'name': 'CResRef::CResRef(const CString&)', 'kind': 'code',
                'addr': addrs['rc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': 'store_this',
                'stores': [(0, 4, lo), (4, 4, hi)],
                'ret': 'ecx'})
    mlo, mhi = _resref_words('MMISSIT')
    m.add_stub({'name': 'CResRef::CResRef(const char*)', 'kind': 'code',
                'addr': addrs['rm_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': 'store_this',
                'stores': [(0, 4, mlo), (4, 4, mhi)],
                'ret': 'ecx'})
    return m


def _s(**kw):
    base = dict(anim='', puff='SPUFF01')
    base.update(kw)
    return base


SETS = {
    'A-empty-default': _s(),
    'B-named': _s(anim='ACONET'),
    'C-empty-longpuff': _s(puff='LONGPUFFNM'),
    'D-empty-emptypuff': _s(puff=''),
}
