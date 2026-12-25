"""0x598D30 CInfToolTip::SetTextRef(CString, const STRREF&, const STRREF&, const STRREF&) (thiscall, ret 0x10).

Evidence docs/evidence/598D30.md (built here); survey task-224 row 7.
Exe body 0x598d30..0x5990ea (this=esi, SEH frame, ret 0x10 = 4 stack
args: sExtra passed BY VALUE (4-byte CString copy whose m_pchData is
pushed), then three const STRREF& pointers).  Prologue constructs TWO
vestigial CSound locals (0x7a8bb0 @0x598d6f and @0x598d90) plus an
always-constructed empty CString local at [esp+0x90] (raw
afx-empty-init @0x598d7a), and destructs sExtra's stack copy at
0x5990ca.  textRef1 = [[esp+0x10c]]; textRef1 == -1 (0x598d9c): early
exit -- destruct CSound#2 + the CString local, jmp epilogue; field_5E6
NOT zeroed, lines[] NOT initialized.

Main path (0x598dde): field_5E6 = 0; operator=(lines[0],"") and
operator=(lines[1],"") loop (0x7fcd57 with "" @0x8c5cf8, 2 iterations
0x598df0-e00); GetFrameSize 0x7add80 twice ((1, [esi+0x5DA], &size1,
0) @0x598e17 and (2, [esi+0x5DC], &size2, 0) @0x598e31 -- trailing
BYTE flags pushed 0 @0x598e0b/0x598e25), nMaxWidth =
(WORD)([esi+0x5E4] - size2.cx - size1.cx) (0x598e36-e4d), CResCell::
Demand 0x77f4e0 on [esi+0x182] @0x598e4f.

Fetch chain: CTlkTable::Fetch 0x7941d0 on [[0x8cf6dc]+0x1cac] for
textRef1 into strRes1 @0x598e68; FAIL (test al / je 0x598e71):
Release 0x77f820 + destruct CSound#2 + CString local + jmp epilogue
(skips trim/gsr/clamp).  OK: textRef2 = [[esp+0x110]] != -1
(0x598eb1): Fetch textRef2 into strRes2 @0x598ed4, and on success
strRes1.szText = strRes2.szText + strRes1.szText (concat 0x7fcdfd
@0x598eef -> operator=(const CString&) 0x7fcd07 @0x598f01 -> temp dtor
0x7fcc1a @0x598f12).  textRef3 = [[esp+0x114]] != -1 (0x598f17):
Fetch textRef3 into strRes2 @0x598f3a, on success strRes1.szText =
strRes1.szText + strRes2.szText (concat @0x598f55 -> operator=
@0x598f67 -> dtor @0x598f78).  Unconditionally: strRes1.szText =
strRes1.szText + sExtra (concat @0x598f8f, sExtra = the stack arg slot
[esp+0x108]; -> operator= @0x598fa4 -> dtor @0x598fb5).  Exe concat
arity: 3 stack args pushed (s2 deepest, s1, &temp last) and the
post-SplitString `add esp,0x24` covers exactly SplitString's 9 args --
so the callee pops all 12 (SG static stdcall) and eax = &temp (the
sret slot), pushed as operator='s arg.

Shared tail: CUtil::SplitString 0x780cf0 (&m_font, strRes1.szText,
nMaxWidth-8 (lea eax,[edi-8] @0x598fce), max=2, out esi+0x5EC, FALSE,
TRUE, TRUE, -1) @0x598fe1; bl = al @0x598fe6; if nLines: ONE TrimRight
0x781520 of the LAST field_5EC element (lea eax,[esi+edx*4+0x5e8]
@0x598ffd -- single call, no loop) @0x599005, then the GetStringLength
0x792d40 loop (receiver &m_font = this+0xDA via ebp @0x598fda, arg
TRUE) clamping [esi+0x5E6] (cmp ax / mov @0x59902e-37).  Then
CResCell::Release @0x599052, final clamp [esi+0x5E6] =
min(field_5E6+8, nMaxWidth) @0x599057-67, dtors, ret 0x10.

Ours (src/CInfCursor.cpp SetTextRef 4-arg, // 0x598D30): same lane
lattice with one exe-matching fix in c52304855: GetFrameSize flags
TRUE->FALSE (exe pushes 0 @0x598e0b/0x598e25).  Ours compiles
`strRes2.szText + strRes1.szText` as its free compat
CString operator+(const CString&, const CString&) ('map',
??H@YA?AVCString@@ABV0@0@Z, cdecl sret-first = same 3-stack-arg shape
with (sret, a, b) matching exe's (&temp, s2, s1) arg order), then
operator=(const CString&) + temp dtor -- stubbed under ONE shared name
per side so the concat ORDER+COUNT is the compared witness.
DEVIATION (not compared): ours closes the textRef1!=-1 block under
s_toolTipTextLock -- inlined CSingleLock ctor/dtor dispatching virtual
CCriticalSection::Lock 0x499760 / Unlock 0x499920 through the
s_toolTipTextLock vtable (slots +4/+8) -- then copies lines[0]/lines[1]
into field_5EC via operator= (@62d1c0-image), where the exe splits
straight into field_5EC and takes no lock.  Ours default-ctors
lines[0]/lines[1] (exe operator=("") x2 into field_5EC @0x598df0-e00,
absorbed one-sided inline_ok) and runs its out-of-line GetTlkTable
(exe inlines the +0x1cac); both absorbed.  Ours has NO CSound locals
(exe's two vestigial pairs absorbed one-sided inline_ok).

Stub net: gfs/demand/release/fetch/concat/split/trim/gsr are COMPARED
(inline_ok False) code stubs with token-normalized action records --
the ordered call stream is the primary witness (demand x1 always;
release x1 on every measured path incl. the fetch1-fail exit; concat
x1..3 picks the lane lattice; trim x1 iff nLines; gsr x nLines; fetch
carries the per-call scripted rets and fetch COUNT witnesses which of
the three refs ran), plus value witnesses inside the records: split
width (raw[2] & 0xffff = nMaxWidth-8 = 0x172 ALWAYS on this overload)
and max (raw[3] & 0xff = 2), gsr ret 0x2A feeding both clamps, gfs
flags raw[4] & 0xff = 0 (the c52304855 witness).  Per-call fetch rets
drive the lane; all compared rets are identical across sides by
construction.  inline_ok True (excluded from comparison, still
executed): CString operator=(const CString&)/operator=(LPCTSTR)/dtor
and exe-only CSound ctor/dtor -- absorbing ours' extra field_5EC
copies + lock tail, exe's direct concat-temp writes and lines-init,
exe's prologue empty-CString init (ours default-ctors), and exe's
two CSound pairs + sExtra-copy dtor (ours has none).  Runs REAL:
ours' real GetTlkTable (reads the planted g_pBaldurChitin), real
default CString ctors on ours' stack locals (stack writes dropped).
ours' zero-init s_toolTipTextLock gets a planted fake vtable (c405e00
pattern) so the CSingleLock virtual dispatches land on inline_ok
Lock/Unlock stubs (Lock ret 1 so the dtor takes the Unlock branch,
matching the live object).

Fixture: this = blk_alloc(0x658); field_5DA=0x11, field_5DC=0x12,
field_5E4=0x200 (nMaxWidth = 0x200 - 0x44 - 0x42 = 0x17A from the gfs
action's 0x40+2n / 0x20+2n CSize writes; split width witness 0x172);
font res cell planted at [this + m_font + CVidFont::pRes] (== exe
0x182; layout-asserted); textRef1/2/3 passed as 'ref' arg cells;
sExtra passed BY VALUE: a 4-byte 'val' cell whose dword is the
planted blob's data pointer (blob header (-1, n, max(n,4)) at blob,
NUL-terminated data at blob+12, m_pchData = blob+12 -- the callee's
dtor on the stack arg slot is refcount -1, no free);
[[0x8cf6dc]] = GAME blk(0x2000) (fetch receiver = GAME+0x1cac,
tokenized 'TLK').  BLK_PTR[0] = BLK_LO pins identical plant addresses
across run_case's two build() calls, so raw BLK pointer values pass
through records unchanged; only per-side frame addresses (strRes
locals, CSize locals, ours' lines[]) get 'STACK*' tokens, and the
split OUT pointer (exe field_5EC elem vs ours &lines[k]) gets the
constant 'SPLIT_OUT' token.

Sets (8): s01 all three fetches ok (concat x3, trim x1, gsr x2); s02
fetch1 fail (gfs+demand+fetch+release only, no split); s03 textRef2 ==
-1 (fetch x2, concat x2: t3 lane + sExtra); s04 fetch2 fail (fetch x3,
concat x2); s05 textRef3 == -1 (fetch x2, concat x2: t2 lane + sExtra);
s06 fetch3 fail (fetch x3, concat x2: t2 lane + sExtra); s07 zero-split (split ret 0 ->
skip trim/gsr both sides, final clamp min(0+8, 0x17A)=8); s08
textRef1 == -1 (empty compared stream: pure both-sides-completion
witness; field_5E6 untouched, lock tail skipped both sides).
"""
import struct

EXE_OFF = dict(font=0xDA, vres=0xA8, f5da=0x5DA, f5dc=0x5DC, f5e4=0x5E4,
               f5e6=0x5E6)

CASE = {
    'name': 'CInfToolTip::SetTextRef',
    'short': 'CInfToolTip::SetTextRef',
    'exe': 0x598D30,
    'ours': ('map', '?SetTextRef@CInfToolTip@@QAEXVCString@@ABI11@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x658,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gpbc_orig': 0x8CF6DC,
        'gpbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gfs_orig': 0x7ADD80,
        'gfs_ours': ('map', '?GetFrameSize@CVidCell@@QAEHFFAAVCSize@@E@Z'),
        'demand_orig': 0x77F4E0,
        'demand_ours': ('map', '?Demand@CResCell@@QAEPAXXZ'),
        'release_orig': 0x77F820,
        'release_ours': ('map', '?Release@CResCell@@QAEHXZ'),
        'fetch_orig': 0x7941D0,
        'fetch_ours': ('map', '?Fetch@CTlkTable@@QAEEIAAUSTR_RES@@@Z'),
        'concat_orig': 0x7FCDFD,
        'concat_ours': ('map', '??H@YA?AVCString@@ABV0@0@Z'),
        'split_orig': 0x780CF0,
        'split_ours': ('map',
                       '?SplitString@CUtil@@SAEPAVCVidFont@@ABVCString@@'
                       'GEPAV3@HHHG@Z'),
        'trim_orig': 0x781520,
        'trim_ours': ('map', '?TrimRight@CUtil@@SAXAAVCString@@@Z'),
        'gsr_orig': 0x792D40,
        'gsr_ours': ('map',
                     '?GetStringLength@CVidFont@@QAEHABVCString@@E@Z'),
        'cs_asg_orig': 0x7FCD07,
        'cs_asg_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'asgcstr_orig': 0x7FCD57,
        'asgcstr_ours': ('map', '??4CString@@QAEAAV0@PBE@Z'),
        'cs_dtor_orig': 0x7FCC1A,
        'cs_dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'snd_ctor_orig': 0x7A8BB0,
        'snd_ctor_ours': ('map', '??0CSound@@QAE@XZ'),
        'snd_dtor_orig': 0x7A8E20,
        'snd_dtor_ours': ('map', '??1CSound@@UAE@XZ'),
        'critlock_ours': ('map', '?Lock@CCriticalSection@@UAEHI@Z'),
        'critunlock_ours': ('map', '?Unlock@CCriticalSection@@UAEHXZ'),
        'ttlock_ours': ('map', '?s_toolTipTextLock@@3VCCriticalSection@@A'),
    },
    'returns': 'void',
}

def _first(v):
    e = v[0] if isinstance(v, (list, tuple)) and v else v
    if isinstance(e, tuple):
        e = e[0]
    return e

def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STACK_LO, STACK_SZ, Machine,
                         blk_alloc)
    BLK_PTR[0] = BLK_LO

    def _srec(vals):
        return ['STACK*' if isinstance(v, int)
                and STACK_LO <= v < STACK_LO + STACK_SZ else v
                for v in vals]

    exe = side == 'orig'
    this = blk_alloc(CASE['this_size'])
    res = blk_alloc(0x40)
    game = blk_alloc(0x2000)
    tref1 = blk_alloc(4)
    tref2 = blk_alloc(4)
    tref3 = blk_alloc(4)
    sval = blk_alloc(4)
    data = inp.get('blob', b'')
    blob = blk_alloc(16 + len(data))

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [
        ('sExtra', sval, 4, 'val'),
        ('textRef1', tref1, 4, 'ref'),
        ('textRef2', tref2, 4, 'ref'),
        ('textRef3', tref3, 4, 'ref'),
    ])

    if exe:
        off = EXE_OFF
    else:
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        tt = layout.our_offsets(pdb, 'CInfToolTip')
        vf = layout.our_offsets(pdb, 'CVidFont')
        off = dict(font=_first(tt['m_font']),
                   vres=_first(vf['pRes']),
                   f5da=_first(tt['field_5DA']),
                   f5dc=_first(tt['field_5DC']),
                   f5e4=_first(tt['field_5E4']),
                   f5e6=_first(tt['field_5E6']))
        assert off['font'] == EXE_OFF['font'], 'm_font'
        assert off['vres'] == EXE_OFF['vres'], 'CVidFont::pRes'
        for k in ('f5da', 'f5dc', 'f5e4', 'f5e6'):
            assert off[k] == EXE_OFF[k], k

    m.uc.mem_write(addrs['gpbc_' + side], struct.pack('<I', game))
    m.uc.mem_write(this + off['font'] + off['vres'],
                   struct.pack('<I', res))
    m.uc.mem_write(this + off['f5da'], struct.pack('<H', 0x11))
    m.uc.mem_write(this + off['f5dc'], struct.pack('<H', 0x12))
    m.uc.mem_write(this + off['f5e4'], struct.pack('<H', 0x200))
    m.uc.mem_write(tref1, struct.pack('<I', inp.get('t1', 100)))
    m.uc.mem_write(tref2, struct.pack('<I', inp.get('t2', 101)))
    m.uc.mem_write(tref3, struct.pack('<I', inp.get('t3', 102)))
    # sExtra by value: the pushed dword IS the CString object (m_pchData).
    m.uc.mem_write(sval, struct.pack('<I', blob + 12))
    m.uc.mem_write(blob, struct.pack('<iii', -1, len(data),
                                     max(len(data), 4)))
    if data:
        m.uc.mem_write(blob + 12, data)
    if not exe:
        # ours' static CCriticalSection is zero-init in the image (the CRT
        # dynamic initializer never runs in emu): plant a fake vtable so the
        # inlined CSingleLock ctor/dtor virtual dispatches (call *0x4 Lock /
        # *0x8 Unlock) land on the inline_ok stubs (c405e00 pattern).
        vtab = blk_alloc(0x10)
        m.uc.mem_write(vtab, struct.pack('<III', 0,
                                         addrs['critlock_ours'],
                                         addrs['critunlock_ours']))
        m.uc.mem_write(addrs['ttlock_ours'], struct.pack('<I', vtab))

    def code(name, key, conv, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code',
                'addr': addrs[key + '_' + side], 'conv': conv,
                'nargs': nargs, 'pop': pop, 'inline_ok': True,
                'default': {'ret': 0}}
        spec.update(kw)
        m.add_stub(spec)

    def gfs_action(mm, raw):
        # raw = [m_font, nFrame, fieldShort, &CSize(STACK*), BYTE flag]
        n = raw[1] & 0xFFFF
        mm.uc.mem_write(raw[3], struct.pack('<ii', 0x40 + 2 * n,
                                            0x20 + 2 * n))
        return (0, _srec([raw[0], raw[1] & 0xFFFF, raw[2] & 0xFFFF,
                          raw[3], raw[4] & 0xFF]))

    # --- COMPARED stubs: the ordered call stream + width/max witnesses ---
    code('CVidCell::GetFrameSize', 'gfs', 'thiscall', 4, 0x10,
         action=gfs_action, inline_ok=False)
    code('CResCell::Demand', 'demand', 'thiscall', 0, 0,
         action=lambda mm, raw: (res + 0x20, _srec([raw[0]])),
         inline_ok=False)
    code('CResCell::Release', 'release', 'thiscall', 0, 0,
         action=lambda mm, raw: (1, _srec([raw[0]])), inline_ok=False)
    fetch_rets = list(inp.get('fetch', [1]))
    fidx = [0]

    def fetch_action(mm, raw):
        r = fetch_rets[fidx[0]] if fidx[0] < len(fetch_rets) \
            else fetch_rets[-1]
        fidx[0] += 1
        return (r & 0xFF, _srec(['TLK', raw[1] & 0xFFFF, 'STACK*']))

    code('CTlkTable::Fetch', 'fetch', 'thiscall', 2, 8,
         action=fetch_action, inline_ok=False)
    # exe Concat = SG static stdcall (callee pops 12 -- the deferred
    # `add esp,0x24` after SplitString covers exactly its 9 args);
    # ours' free operator+ = cdecl (caller pops).  Same name, same
    # 3-arg (sret-first, a, b) shape; the record is a constant token so
    # the concat ORDER+COUNT is the witness.
    code('CString::operator+', 'concat', 'cdecl', 3, 12 if exe else 0,
         action=lambda mm, raw: (raw[0], ['CONCAT']), inline_ok=False)
    code('CUtil::SplitString', 'split', 'cdecl', 9, 0,
         action=lambda mm, raw: (inp.get('split', 2) & 0xFF,
                                 _srec([raw[0], 'SPLIT_SRC',
                                        raw[2] & 0xFFFF, raw[3] & 0xFF,
                                        'SPLIT_OUT', raw[5] & 0xFF,
                                        raw[6] & 0xFF, raw[7] & 0xFF,
                                        raw[8] & 0xffff])),
         inline_ok=False)
    code('CUtil::TrimRight', 'trim', 'cdecl', 1, 0,
         action=lambda mm, raw: (0, ['TRIM']), inline_ok=False)
    code('CVidFont::GetStringLength', 'gsr', 'thiscall', 2, 8,
         action=lambda mm, raw: (0x2A, _srec([raw[0], 'GSRTXT',
                                              raw[2] & 0xFF])),
         inline_ok=False)
    # --- absorbed asymmetries (inline_ok True via the code() default) ---
    code('CString::operator=(const CString&)', 'cs_asg', 'thiscall', 1, 4)
    code('CString::operator=(LPCTSTR)', 'asgcstr', 'thiscall', 1, 4)
    code('CString::~CString', 'cs_dtor', 'thiscall', 0, 0)
    code('CSound::CSound', 'snd_ctor', 'thiscall', 0, 0)
    code('CSound::~CSound', 'snd_dtor', 'thiscall', 0, 0)
    if not exe:
        code('CCriticalSection::Lock', 'critlock', 'thiscall', 1, 4,
             default={'ret': 1})
        code('CCriticalSection::Unlock', 'critunlock', 'thiscall', 0, 0)
    return m

SETS = {
    's01-all3': dict(blob=b'X', t1=100, t2=101, t3=102,
                     fetch=[1, 1, 1], split=2),          # concat x3
    's02-fetch1fail': dict(blob=b'X', t1=100,
                           fetch=[0], split=2),          # no split path
    's03-t2minus1': dict(blob=b'X', t1=100, t2=0xFFFFFFFF, t3=102,
                         fetch=[1, 1], split=2),         # concat x2
    's04-fetch2fail': dict(blob=b'X', t1=100, t2=101, t3=102,
                           fetch=[1, 0, 1], split=2),    # concat x2
    's05-t3minus1': dict(blob=b'X', t1=100, t2=101, t3=0xFFFFFFFF,
                         fetch=[1, 1], split=2),         # concat x1
    's06-fetch3fail': dict(blob=b'X', t1=100, t2=101, t3=102,
                           fetch=[1, 1, 0], split=2),    # concat x1
    's07-zerosplit': dict(blob=b'X', t1=100, t2=101, t3=102,
                          fetch=[1, 1, 1], split=0),     # clamp min(8,..)
    's08-not1': dict(blob=b'X', t1=0xFFFFFFFF,
                     fetch=[0], split=2),                # empty stream
}
