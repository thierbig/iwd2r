"""0x41E200 CAIScriptFile::DecodeActionType(CString IDLine, LONG& paramCount)
-> SHORT (ours ?DecodeActionType@CAIScriptFile@@QAEFVCString@@AAH@Z;
thiscall ret 0xC = 2 stack dwords: IDLine by value -- one dword, the
CString's m_pchData -- plus LONG& paramCount; SHORT result in AX).

exe listing /tmp/task203w86/41E200.txt (0x41E200-0x420A5E, 349 instrs).
The decoder walks GetParameter(n, IDLine) / GetParameterType(param)
handles down a token ladder (top-level P / O / P / A / I / I / else='S'
chain with nested GPT re-compares inside each region) and returns the
action-ID constant, writing paramCount through the LONG& on most arms.

Every ladder decision is a CString CONTENT compare.  The exe spells
those as raw CRT strcmp 0x7E7A54 calls (param.m_pchData vs a
FromRepeatedChar-built 1-char temp buffer or an image "" literal,
caller-side `add esp,8`); ours lowers `paramType == CString('I')` to
the compat inline op== -> CStringCompare -> MSVC strcmp INTRINSIC (no
iwd2r.map symbol), so the exe-side strcmp stub is single-side with
inline_ok and both sides decide their branches over the same live
bytes.

Fixture: per-set GetParameter/GetParameterType return scripts.  Both
callees are stubbed BOTH sides (exe GP 0x420AD0 / GPT 0x420A60, ours
map names) NOT inline_ok, with rets_writes [[(0,[handle])] ...] storing
planted CStringData blob pointers into the sret slot 0 -- script
exhaustion is lockstep, so the GP/GPT call COUNT and ORDER are part of
the verdict, and the masked SHORT n arg (0xFFFF) still compares the
GetParameter index sequence while the pushed by-value CString cells
compare in full (same planted handles both sides).  Every token
literal ('I', 'S', ...) is materialised through one scratch CStringData
buffer: the 'cstr_char' machine action serves BOTH the ctor shape (exe
FromRepeatedChar 0x7FA7C1 (ch,count) / ours ??0CString@@QAE@DH@Z) and
the operator=(TCHAR) shape (exe 0x7FA827 / ours ??4CString@@QAEAAV0@D@Z):
it resets [at]=ch, [at+1]=0, nDataLength [at-8]=1, stores `at` through
ECX and returns ECX, so the recorded byte stream is identical whichever
construction each side used (exe's stray `paramType = 'S'` opchar call
included).  inline_ok hides call-shape asymmetries that carry no logic:
exe trims param AND paramType (2+2) where ours trims only param (1+1 --
ours' missing paramType trim is documented, a semantic no-op for the
stub-fed token strings), dtor/copy/op= counts differ where a side
inlines them, and ours runs a /GS cookie check the VC6 exe lacks
(ret=this so the epilogue EAX survives, c403a40 recipe).

The one code delta this row fixes: exe 0x41F612 `je 0x41F8CA` falls out
of the SECOND top-level 'I' compare into 0x41F8CA
`push 0x53; lea ecx,[esp+0x14]; call op=(TCHAR); cmp [eax],0; je exit`
-- an unconditional `paramType = 'S';` opening the S-body, not an
`else if (paramType == CString('S'))` compare.  ours had the compare,
so a top token outside {P,O,A,I,S} -- reachable, since ours'
GetParameterType returns ReadToChar(param, ':') and any colon-free
prefix -- returned -1 on ours but entered the S-body on the exe.  Set
'foreign' proves the fixed shape: both sides take the else,
GetParameter(2) returns "" and both return 11 with paramCount=1.

Sets drive the ladder arm by arm through the GP/GPT scripts: the empty
entry, both P branches, both O branches plus their deep arms, the
second P-check region, A, four I-region shapes (including the nested
GPT re-compares), the S body's six nested shapes, and the foreign
token.
"""
import struct

CASE = {
    'name': 'CAIScriptFile::DecodeActionType',
    'short': 'action-ID decoder: GP/GPT token walk over the IDLine',
    'exe': 0x41E200,
    'ours': ('map', '?DecodeActionType@CAIScriptFile@@QAEFVCString@@AAH@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIScriptFile',
    'this_size': 0x400,          # receiver never dereferenced (pure parser)
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'gp_orig': 0x420AD0,     # exe CAIScriptFile::GetParameter
        'gp_ours': ('map', '?GetParameter@CAIScriptFile@@QAE?AVCString@@FV2@@Z'),
        'gpt_orig': 0x420A60,    # exe CAIScriptFile::GetParameterType
        'gpt_ours': ('map', '?GetParameterType@CAIScriptFile@@QAE?AVCString@@V2@@Z'),
        'frc_orig': 0x7FA7C1,    # exe CString(TCHAR, int) / FromRepeatedChar
        'frc_ours': ('map', '??0CString@@QAE@DH@Z'),
        'opc_orig': 0x7FA827,    # exe CString::operator=(TCHAR)
        'opc_ours': ('map', '??4CString@@QAEAAV0@D@Z'),
        'opass_orig': 0x7FCD07,  # exe CString::operator=(const CString&)
        'opass_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'cc_orig': 0x7FC98F,     # exe CString copy ctor
        'cc_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'dtor_orig': 0x7FCC1A,   # exe CString_Destruct
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'triml_orig': 0x7FAF47,  # exe CString::TrimLeft
        'triml_ours': ('map', '?TrimLeft@CString@@QAEXXZ'),
        'trimr_orig': 0x7FAEFB,  # exe CString::TrimRight
        'trimr_ours': ('map', '?TrimRight@CString@@QAEXXZ'),
        'strcmp_orig': 0x7E7A54,  # exe CRT strcmp (ours: intrinsic, inlined)
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
    'returns': 'u16',            # SHORT; -1 works through the 16-bit compare
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    idl = blk_alloc(4)                     # IDLine object cell (m_pchData)
    pc = blk_alloc(4)                      # LONG& paramCount target
    atbuf = blk_alloc(0x40)                # scratch CStringData for tokens
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [
        ('IDLine', idl, 4, 'val'),
        ('paramCount', pc, 4, 'ref')])

    at = atbuf + 12
    m.uc.mem_write(atbuf, struct.pack('<iii', 1, 0, 0x40))
    m.uc.mem_write(at, bytes(0x30))
    data = b'IDLINE'
    blob = blk_alloc(0x40)
    m.uc.mem_write(blob, struct.pack('<iii', 1, len(data), 0x40) + data + b'\0')
    m.uc.mem_write(idl, struct.pack('<I', blob + 12))
    m.uc.mem_write(pc, struct.pack('<i', 0))

    def strblob(s):
        d = s.encode()
        b = blk_alloc(0x40)
        m.uc.mem_write(b, struct.pack('<iii', 1, len(d), 0x40) + d + b'\0')
        return b + 12

    gp_h = [strblob(s) for s in inp['gp']]
    gpt_h = [strblob(s) for s in inp['gpt']]

    def stub(name, addr, conv, nargs, pop, masks=None, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        if masks is not None:
            d['arg_masks'] = masks
        d.update(kw)
        m.add_stub(d)

    which = 'orig' if side == 'orig' else 'ours'
    stub('GetParameter', addrs['gp_' + which], 'thiscall', 3, 12,
         masks=[0, 0, 0xFFFF, 0], ret='arg0',
         rets_writes=[[(0, [h])] for h in gp_h])
    stub('GetParameterType', addrs['gpt_' + which], 'thiscall', 2, 8,
         masks=[0, 0, 0], ret='arg0',
         rets_writes=[[(0, [h])] for h in gpt_h])
    stub('CString(TCHAR)', addrs['frc_' + which], 'thiscall', 2, 8,
         action='cstr_char', at=at, masks=[0, 0xFF, 0xFFFFFFFF],
         inline_ok=True)
    stub('CString::op=TCHAR', addrs['opc_' + which], 'thiscall', 1, 4,
         action='cstr_char', at=at, masks=[0, 0xFF], inline_ok=True)
    stub('CString::op=CRef', addrs['opass_' + which], 'thiscall', 1, 4,
         action='assign_ecx', deref=True, masks=[0, 0], inline_ok=True)
    stub('CString::copy', addrs['cc_' + which], 'thiscall', 1, 4,
         action='assign_ecx', deref=True, masks=[0, 0], inline_ok=True)
    stub('CString::dtor', addrs['dtor_' + which], 'thiscall', 0, 0,
         default={'ret': 0}, inline_ok=True)
    stub('CString::TrimLeft', addrs['triml_' + which], 'thiscall', 0, 0,
         default={'ret': 0}, inline_ok=True)
    stub('CString::TrimRight', addrs['trimr_' + which], 'thiscall', 0, 0,
         default={'ret': 0}, inline_ok=True)
    if side == 'orig':
        # ours compares through the inline MSVC strcmp intrinsic; the exe
        # calls CRT strcmp with caller-side stack cleanup.
        stub('strcmp', addrs['strcmp_orig'], 'cdecl', 2, 0,
             action='strcmp', inline_ok=True)
    else:
        stub('@__security_check_cookie@4', addrs['secchk_ours'], 'cdecl',
             0, 0, default={'ret': this}, inline_ok=True)
    return m


SETS = {
    # gp = GetParameter return strings in call order; gpt =
    # GetParameterType return strings in call order.  Comments give the
    # arm each set drives (ret / paramCount).
    'empty':    dict(gp=[''], gpt=[]),                       # 5 / -
    'p1':       dict(gp=['P:', ''], gpt=['P']),              # 1 / 1
    'p2':       dict(gp=['P:', 'a'], gpt=['P']),             # 2 / 2
    'o1':       dict(gp=['O:', ''], gpt=['O']),              # 4 / 1
    'o2':       dict(gp=['O:', 'a'], gpt=['O']),             # 8 / 2
    'o35':      dict(gp=['O:', 'a', 'b', 'c'], gpt=['O']),   # 35 / 3
    'o36':      dict(gp=['O:', 'a', 'b', 'c', 'd'], gpt=['O']),   # 36 / 4
    'pcheck':   dict(gp=['P:', 'a', 'b', 'c'], gpt=['P']),   # 7/43/44 region
    'atoken':   dict(gp=['A:', 'a', 'b'], gpt=['A', 'I']),   # no top-level
                 # 'A' compare on either side: P/O/I compares all fail, both
                 # fall into the unconditional else-'S' and walk the S-body
                 # (same tail as s2)
    'i1':       dict(gp=['I:', 'a'], gpt=['I']),             # 9 / 2
    'i2':       dict(gp=['I:', 'a', 'b', 'c'], gpt=['I', 'O']),   # 19/29 region
    'i3':       dict(gp=['I:', 'a', 'b', 'c', 'd'], gpt=['I', 'S']),  # 37-42
    'i4':       dict(gp=['I:', 'a', 'b', 'c', 'd', 'e'], gpt=['I', 'I']),
    's1':       dict(gp=['S:', ''], gpt=['S']),              # 11 / 1
    's2':       dict(gp=['S:', 'a', 'b'], gpt=['S', 'I']),   # 12/20/21
    's3':       dict(gp=['S:', 'a', 'b', 'c'], gpt=['S', 'P']),   # 16/17
    's4':       dict(gp=['S:', 'a', 'b', 'c', 'd'], gpt=['S', 'S']),  # 18..34
    's5':       dict(gp=['S:', 'a', 'b', 'c', 'd', 'e'], gpt=['S', 'O']),
    's6':       dict(gp=['S:', 'a', 'b', 'c', 'd', 'e', 'f'], gpt=['S', 'P']),
    'foreign':  dict(gp=['Q:', ''], gpt=['Q']),              # else-'S' fix: 11 / 1
}
