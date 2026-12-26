"""0x78AA30 CResRef::GetResRefStr() const -> CString (by value).

Formats the 8-byte m_resRef as a CString via "%.*s" with precision 8.

exe (iwd2.exe, VC6, 0x78aa30..0x78aaae, `ret 4` -- the one stack arg is
the hidden CString sret buffer, `this` comes in ECX):
  0x78aa48 mov eax,[0x8c1758]; 0x78aa56 mov [esp+4],eax
      local CString = nil-pool store (inline default ctor, no call)
  0x78aa5a push ecx            ; vararg: &this->m_resRef (m_resRef at +0)
  0x78aa5b push 8              ; precision
  0x78aa66 push ecx' (=lea ecx,[esp+0xc] = &local)  ; dest&
  0x78aa61 push 0x8b9d84       ; fmt literal, DAT bytes b'%.*s\\0'
  0x78aa6f call 0x7faee8       ; CString_Format, caller-cleans (add esp,0x10)
      -- MSVC variadic-thiscall ABI: this is ALSO in ECX at the call
  0x78aa74 mov esi,[esp+0x2c]  ; hidden sret buffer (param_1)
  0x78aa7f mov ecx,esi; 0x78aa81 push edx (&local)
  0x78aa82 call 0x7fc98f       ; CString_Construct(sret <- local) by-value copy
  0x78aa98 call 0x7fcc1a       ; ~CString on the local
  0x78aaa1 mov eax,esi; ret 4  ; returns the sret pointer in EAX
  VC6 has no NRVO here: Format fills a STACK LOCAL, then the return runs
  the copy-construct + local-dtor traffic.

Ours (src/CResRef.cpp:53 `CString sResRef; sResRef.Format("%.*s",
RESREF_SIZE, m_resRef); return sResRef;`, map ?GetResRefStr@CResRef@@
QBE?AVCString@@XZ 0x6f1160, `ret 4`, this=ecx -> esi):
  0x6f1190 mov edi,[ebp+8]     ; hidden sret buffer
  0x6f1193 mov ecx,edi; 0x6f119c call 0x416176 (ILT -> ??0CString@@QAE@XZ)
      -- NRVO: the default ctor constructs sResRef DIRECTLY in the sret
  0x6f11a1 push esi            ; &m_resRef (this+0, listing-verified both
      sides: exe 0x78aa5a push ecx with ecx=this / ours 0x6f11a1 push esi
      with esi=mov ecx,this 0x6f1187)
  0x6f11b0 mov [ebp-0x14],8    ; the precision 8 in a frame slot
  0x6f11b7 call 0x415e0b (ILT -> 0x6f0bf0 = `mov eax,[ebp+8]; ret`,
      identity) -> eax = &m_resRef -- pushed as the SECOND vararg
  0x6f11c4 call 0x41126b (ILT -> 0x48ac60 = `mov eax,[ebp+8]; mov
      eax,[eax]; ret`, one deref) -> eax = [slot] = 8 -- pushed as the
      FIRST vararg, so ours' Format call args are (sret, "%.*s", 8,
      &m_resRef), exactly the exe's (&local, "%.*s", 8, &m_resRef)
  0x6f11cd push 0xc6a4e4       ; fmt literal b'%.*s\\0' (image bytes read)
  0x6f11d2 push edi; 0x6f11d3 call 0x40fc59 (ILT -> ?FormatPrintf@CString@
      @AAAXPBDZZ); add esp,0x10
  0x6f11db mov eax,edi; ret 4  -- NRVO: NO copy ctor, NO local dtor.
  The exe's copy-vs-ours'-NRVO traffic divergence is the c43bf80 /
  c54cfe0 compiler-traffic class: both shapes produce the same observable
  contract (the sret CString ends up holding the formatted buffer), so
  the case absorbs it with stub boundaries instead of demanding a
  source rewrite into a copy the exe itself does not keep.

Stub boundary (both sides under ONE comparable name 'CString::Format'):
the printf WORK itself is inside the stub -- what stays live and compared
is the arg plumbing into it (fmt literal deref-compared as a cstring so
the two images' separate literals must MATCH BYTE-WISE, the precision 8,
and the &m_resRef source pointer at this+0) plus the dest& (masked: exe
&local vs ours sret -- the NRVO divergence by design).  The stub plants
the honest "%.*s" rendering of the set's m_resRef through dest&, so a
wrong precision, a wrong source pointer, or a wrong fmt literal shows as
a call-args DIFF, and a wrong return plumbing shows as an sret
final-state DIFF.  exe-only leaves: CString_Construct 0x7fc98f as a
'copy_ecx' action with n=4 (copies the planted buffer pointer from
&local through ECX into the sret -- the write lane then carries the same
sret dword ours' Format plant writes directly), inline_ok because ours'
NRVO never makes this call; exe local ~CString 0x7fcc1a inline_ok
no-action.  ours-only leaves: the default ctor ??0CString@@QAE@XZ
inline_ok no-action (exe's nil-pool store is its inline counterpart; the
Format plant overwrites both).

this+0 = m_resRef on both images (listing-verified above; this_class is
left empty so no header-derived layout is consulted, c4a4fc0 precedent).
Sets drive the resref bytes and the exact rendering "%.*s" would produce
at precision 8: NUL-padded name, full 8 chars (precision never clips an
8-byte buffer), embedded NUL, binary junk, and the empty resref.
"""

import struct

CASE = {
    'name': 'CResRef::GetResRefStr',
    'short': 'ResRef -> "%.*s" CString, exe copy vs ours NRVO',
    'exe': 0x78AA30,
    'ours': ('map', '?GetResRefStr@CResRef@@QBE?AVCString@@XZ'),
    'convention': 'thiscall',
    'this_class': '',
    'this_size': 8,                # m_resRef[8] at +0, no other state
    'members': (),
    'field_mapped': False,
    'returns': 'u32',              # both sides return the sret pointer
    'extra': {
        'fmt_orig': 0x7FAEE8,      # exe CString_Format
        'fmt_ours': ('map', '?FormatPrintf@CString@@AAAXPBDZZ'),
        'construct_orig': 0x7FC98F,
        'cdtor_orig': 0x7FCC1A,
        'ctor0_ours': ('map', '??0CString@@QAE@XZ'),
    },
}


def _render(resref):
    """What printf("%.*s", 8, resref) produces: bytes up to the first NUL,
    capped at 8."""
    s = bytes(resref).split(b'\0', 1)[0]
    return s[:8]


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(8)
    sret = blk_alloc(16)           # hidden CString sret buffer (stack arg 0)
    chars = blk_alloc(16)          # the stub's planted string buffer
    m = Machine(side, pe, addrs[side], 'thiscall', this, 8,
                [('sret', sret, 16, 'ref')])

    resref = inp['resref'].ljust(8, b'\0')[:8]
    m.uc.mem_write(this, resref)
    rendered = _render(resref)
    assert rendered == inp['chars'], 'fixture set must carry the honest render'
    m.uc.mem_write(chars, inp['chars'] + b'\0')

    # -- the Format boundary, one comparable name on both sides ------------
    # conv cdecl pop 0 (both callers clean 0x10 = 4 stack args); arg0 =
    # dest& (exe &local / ours sret -- NRVO divergence, masked); arg1 =
    # fmt literal, deref-compared as a cstring (each image's own literal
    # must read b'%.*s'); arg2 = precision 8 (exe immediate / ours via the
    # deref helper); arg3 = &m_resRef (exe push ecx / ours via the
    # identity helper -- same `this` blk address both sides).
    m.add_stub({'name': 'CString::Format', 'kind': 'code',
                'addr': addrs['fmt_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, None, None],
                'arg_cstr': [False, True, False, False],
                'default': {'ret': 0,
                            'writes': [(0, [(chars, 4)])]}})
    if side == 'orig':
        # exe-only return traffic (ours' NRVO never makes these calls):
        # CString_Construct(sret <- &local) as a live 4-byte copy through
        # ECX so the exe's sret lands where ours' Format plant lands.
        m.add_stub({'name': 'CString::Construct', 'kind': 'code',
                    'addr': addrs['construct_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'action': 'copy_ecx', 'n': 4, 'ret': 0})
        m.add_stub({'name': 'CString::~CString local', 'kind': 'code',
                    'addr': addrs['cdtor_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
    else:
        # ours-only inline default ctor on the sret (exe: nil-pool store
        # 0x78aa48/0x78aa56); no-action, the Format plant overwrites.
        m.add_stub({'name': 'CString::CString()', 'kind': 'code',
                    'addr': addrs['ctor0_' + side], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
    return m


def _s(resref):
    return dict(resref=resref, chars=_render(resref))


SETS = {
    'set1-nul-padded': _s(b'AR1000\x00\x00\x00'),
    'set2-full8': _s(b'MAGMISS!'),
    'set3-embedded-nul': _s(b'AB\x00CDEFG'),
    'set4-binary': _s(b'\xff\xfe\x00\x01\x02\x03\x04\x05'),
    'set5-empty': _s(b'\x00' * 8),
}
