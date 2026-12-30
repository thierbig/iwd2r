"""0x598940 CInfToolTip::SetTextRef(TEXT_REF&, const CString&) (thiscall, ret 8).

Evidence docs/evidence/598940.md (built here); survey task-224 row 6.
Exe body 0x598940..0x598d1f (this=esi, SEH frame, ret 8): prologue
constructs a vestigial CSound local (CSound::CSound 0x7a8bb0 @0x598977)
and empty-inits the split output field_5EC[0..1] = "" (operator=(LPCTSTR)
0x7fcd57 loop 0x59899b-0x5989ab, 2 iterations from this+0x5EC);
strRes is default-constructed by an inlined copy of the shared
empty-string m_pchData ([0x8c1758] -> [esp+0x2c] @0x598966),
then GetFrameSize 0x7add80 twice ((1, [esi+0x5DA], &size1, 0) @0x5989c2
and (2, [esi+0x5DC], &size2, 0) @0x5989dc -- both trailing BYTE flags
pushed 0), nMaxWidth = (WORD)([esi+0x5E4] - size2.cx - size1.cx)
(movsx + two 16-bit subs 0x5989f6-f8, kept in ebx and saved at
[esp+0x14] for the final clamp), CResCell::Demand 0x77f4e0 on
[esi+0x182] @0x5989fe, then the branch on strcmp(sExtra.m_pchData, ""
@0x8c5cf8) @0x598a13.

NONEMPTY lane (0x598b23): if textRef.nID != -1 (0x598b2c) and
CTlkTable::Fetch 0x7941d0 on [[0x8cf6dc]+0x1cac] succeeds (@0x598b42):
lines[0] = strRes.szText (CString::operator=(const CString&) 0x7fcd07
into [esi+0x5EC] @0x598b52), TrimRight(lines[0]) @0x598b58, then
CUtil::SplitString 0x780cf0 (&m_font, sExtra, **nMaxWidth -- push ebx
@0x598b78, NO -8**, max=1, out [esi+0x5F0], FALSE,TRUE,TRUE,-1); bl = al
@0x598b89, jmp into the shared inc bl @0x598c66.  Fetch fails OR
nID == -1 (0x598b90): pos = CUtil::Find 0x781100 (sExtra, '\\n', 0);
pos == -1: SplitString(&m_font, sExtra, nMaxWidth-8 (add ebx,-8
@0x598bb9), max=2, out edi=[esi+0x5EC], ...), bl = al @0x598bcd, NO inc
(jmp 0x598c68); pos != -1: CString::Left 0x7faa72 -> operator= into
[esi+0x5EC] @0x598bf1 -> Left-temp dtor -> TrimRight @0x598c08 -> inc
ebp (pos+1) @0x598c17 -> CString::Mid 0x7fa93d -> SplitString(&m_font,
Mid-temp, nMaxWidth-8 @0x598c37, max=1, out [esi+0x5F0], ...), falls
through into the shared inc bl (so both +1 lanes measure lines[0..ret]).

EMPTY lane (0x598a23): if nID != -1 (@0x598a2f) and Fetch (@0x598a5d)
succeeds: SplitString(&m_font, strRes.szText, nMaxWidth-8 (lea eax,[ebx-8]
@0x598a9f), max=2, out edi=[esi+0x5EC], ...), bl = al @0x598ab9, NO inc;
its measure block (single TrimRight of the last element @0x598ad5 +
GetStringLength clamp loop 0x598af6-0x598b1c) jumps straight to
0x598cbd.  nID == -1 (@0x598a39 Release) or Fetch fail (@0x598a66
Release): early exit -- Release only, no trim/gsr/clamp; field_5E6 keeps
its prologue zero.

Shared tail: if nLines: ONE TrimRight of the LAST field_5EC element
(edx = nLines, lea eax,[esi+edx*4+0x5e8] @0x598c77, call 0x781520
@0x598c82 -- single call, no loop), then the GetStringLength 0x792d40
loop (receiver this+0xDA, arg TRUE) clamping [esi+0x5E6] @0x598cac.
Then ebx = [esp+0x14], CResCell::Release 0x77f820 on [esi+0x182]
@0x598cc3, final clamp [esi+0x5E6] = min(field_5E6+8, nMaxWidth)
@0x598cd8, ~CSound 0x7a8e20 on the vestigial local @0x598cee, strRes
~CString 0x7fcc1a @0x598d02, ret 8.

Ours (src/CInfCursor.cpp SetTextRef, // 0x598940): same lane lattice
with five exe-matching fixes in bf368bda9: (1)+(2) GetFrameSize FALSE
flags (exe pushes 0 @0x5989b6/0x5989d0); (3)+(4) split-count +1 on the
fetch-ok and pos!=-1 lanes (exe inc bl 0x598c66); (5) fetch-ok
SplitString width nMaxWidth (exe push ebx 0x598b78 -- ours had
nMaxWidth-8).
DEVIATION (not compared): ours closes EVERY path (early exits included)
under s_toolTipTextLock -- inlined CSingleLock ctor/dtor dispatching
virtual CCriticalSection::Lock 0x499760 / Unlock 0x499920 through the
s_toolTipTextLock vtable (slots +4/+8) -- then copies lines[0]/lines[1]
into field_5EC via operator= (@62d02c/62d03e), where the exe splits
straight into field_5EC and takes no lock.  Ours also runs its
out-of-line GetTlkTable (exe inlines the +0x1cac) and an extra
Mid(pos+1)+dtor pair in the pos==-1 lane (exe splits sExtra directly);
both absorbed by inline_ok stubs / real-call asymmetry.

Stub net: gfs/demand/release/fetch/find/split/trim/gsr are COMPARED
(inline_ok False) code stubs with token-normalized action records -- the
ordered call stream is the primary witness (demand x1 always; release
x1 on every path incl. early exits; trim x2 / gsr x nLines per
measuring lane; split/fetch/find carry the lane-selecting scripted
rets), plus value witnesses inside the records: split width
(raw[2] & 0xffff -- fetch-ok nMaxWidth vs nMaxWidth-8 elsewhere) and
max (raw[3] & 0xff -- 1 vs 2), gsr ret 0x2A feeding both clamps.
Split/fetch/find rets pick the lane; all compared rets are identical
across sides by construction.  inline_ok True (excluded from
comparison, still executed): CString operator=/operator=(LPCTSTR)/
Left/Mid/dtor and CSound ctor/dtor -- absorbing ours' extra Mid+dtor in
the pos==-1 lane, exe's direct-to-field_5EC operator= writes, exe's
prologue strRes = "" (ours default-ctors strRes), and ours'
lines[]->field_5EC copies + lock tail on every path.  Runs REAL:
exe's strcmp vs ours' CStringCompare-based operator!= -- different
callees, identical ""-vs-sExtra verdict from identical planted blobs,
ret drives the branch and is never recorded; ours' real GetTlkTable
(reads the planted g_pBaldurChitin), real default CString ctor /
??_L literal helper / ??_M array dtor on stack locals (stack writes are
dropped).  ours' zero-init s_toolTipTextLock gets a planted fake
vtable (c405e00 pattern) so the CSingleLock virtual dispatches land on
inline_ok Lock/Unlock stubs (Lock ret 1 so the dtor takes the Unlock
branch, matching the live object).

Fixture: this = blk_alloc(0x658); field_5DA=0x11, field_5DC=0x12,
field_5E4=0x200 (nMaxWidth = 0x200 - 0x44 - 0x42 = 0x17A from the gfs
action's 0x40+2n / 0x20+2n CSize writes); font res cell planted at
[this + m_font + CVidFont::pRes] (== exe 0x182; layout-asserted);
textRef/sExtra passed as 'ref' arg cells; sExtra's CString object ->
blob ptr -> VC6 CStringData header (-1, n, max(n,4)) + NUL-terminated
data; [[0x8cf6dc]] = GAME blk(0x2000) (fetch receiver = GAME+0x1cac,
tokenized 'TLK' in the record).  BLK_PTR[0] = BLK_LO pins identical
plant addresses across run_case's two build() calls, so raw BLK
pointer values pass through records unchanged; only per-side frame
addresses (strRes, CSize locals, ours' lines[]) get 'STACK*' tokens,
and the split OUT pointer (exe field_5EC elem vs ours &lines[k]) gets
the constant 'SPLIT_OUT' token.

Sets (9): s01 fetch-ok (split max=1 width=0x17A witness, trim x2, gsr
x2); s02 fetch fail -> Find pos!=1 Left/Mid lane (+1, gsr x3); s03
nID == -1 -> Find pos == -1 lane (max=2, no +1); s04 empty sExtra +
fetch ok (strRes lane, max=2, width-8); s05 empty + nID == -1
(Release-only early exit: no split/trim/gsr/clamp, field_5E6 stays 0);
s06 empty + fetch fail (same early exit); s07 strRes lane with split
ret 0 (zero-split: no trim/gsr, final clamp = min(0+8, 0x17A) = 8);
s08/s09 plant gsr ret 0x18000 (low WORD negative): the exe reads only
AX signed (cmp ax 0x598b00 / 0x598ca3) so field_5E6 stays 0, ours read
the full LONG and stored (SHORT)0x8000 -> clamp went negative (s08
strRes-lane loop 0x598af6, s09 shared tail loop 0x598c99).
"""
import struct

EXE_OFF = dict(font=0xDA, vres=0xA8, f5da=0x5DA, f5dc=0x5DC, f5e4=0x5E4,
               f5e6=0x5E6)

CASE = {
    'name': 'CInfToolTip::SetTextRef',
    'short': 'CInfToolTip::SetTextRef',
    'exe': 0x598940,
    'ours': ('map', '?SetTextRef@CInfToolTip@@QAEXABIABVCString@@@Z'),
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
        'split_orig': 0x780CF0,
        'split_ours': ('map',
                       '?SplitString@CUtil@@SAEPAVCVidFont@@ABVCString@@'
                       'GEPAV3@HHHG@Z'),
        'find_orig': 0x781100,
        'find_ours': ('map', '?Find@CUtil@@SAHABVCString@@DH@Z'),
        'trim_orig': 0x781520,
        'trim_ours': ('map', '?TrimRight@CUtil@@SAXAAVCString@@@Z'),
        'gsr_orig': 0x792D40,
        'gsr_ours': ('map',
                     '?GetStringLength@CVidFont@@QAEHABVCString@@E@Z'),
        'cs_asg_orig': 0x7FCD07,
        'cs_asg_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'asgcstr_orig': 0x7FCD57,
        'asgcstr_ours': ('map', '??4CString@@QAEAAV0@PBE@Z'),
        'cs_left_orig': 0x7FAA72,
        'cs_left_ours': ('map', '?Left@CString@@QBE?AV1@H@Z'),
        'cs_mid_orig': 0x7FA93D,
        'cs_mid_ours': ('map', '?Mid@CString@@QBE?AV1@H@Z'),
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
    tref = blk_alloc(8)
    xref = blk_alloc(4)
    data = inp.get('blob', b'')
    blob = blk_alloc(16 + len(data))

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [
        ('textRef', tref, 8, 'ref'),
        ('sExtra', xref, 4, 'ref'),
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
    m.uc.mem_write(tref, struct.pack('<I', inp.get('nid', 100)))
    m.uc.mem_write(xref, struct.pack('<I', blob + 12))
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
    code('CTlkTable::Fetch', 'fetch', 'thiscall', 2, 8,
         action=lambda mm, raw: (inp.get('fetch', 1),
                                 _srec(['TLK', raw[1] & 0xFFFF,
                                        'STACK*'])),
         inline_ok=False)
    code('CUtil::Find', 'find', 'cdecl', 3, 0,
         action=lambda mm, raw: (inp.get('find', -1) & 0xFFFFFFFF,
                                 _srec([raw[0], raw[1] & 0xFF, raw[2]])),
         inline_ok=False)
    code('CUtil::SplitString', 'split', 'cdecl', 9, 0,
         action=lambda mm, raw: (inp.get('split', 1) & 0xFF,
                                 _srec([raw[0], 'SPLIT_SRC',
                                        raw[2] & 0xFFFF, raw[3] & 0xFF,
                                        'SPLIT_OUT', raw[5] & 0xFF,
                                        raw[6] & 0xFF, raw[7] & 0xFF,
                                        raw[8] & 0xFFFF])),
         inline_ok=False)
    code('CUtil::TrimRight', 'trim', 'cdecl', 1, 0,
         action=lambda mm, raw: (0, ['TRIM']), inline_ok=False)
    code('CVidFont::GetStringLength', 'gsr', 'thiscall', 2, 8,
         action=lambda mm, raw: (inp.get('gsr', 0x2A) & 0xFFFFFFFF,
                                 _srec([raw[0], 'GSRTXT', raw[2] & 0xFF])),
         inline_ok=False)
    # --- absorbed asymmetries (inline_ok True via the code() default) ---
    code('CString::operator=(const CString&)', 'cs_asg', 'thiscall', 1, 4)
    code('CString::operator=(LPCTSTR)', 'asgcstr', 'thiscall', 1, 4)
    code('CString::Left', 'cs_left', 'thiscall', 2, 8)
    code('CString::Mid', 'cs_mid', 'thiscall', 2, 8)
    code('CString::~CString', 'cs_dtor', 'thiscall', 0, 0)
    code('CSound::CSound', 'snd_ctor', 'thiscall', 0, 0)
    code('CSound::~CSound', 'snd_dtor', 'thiscall', 0, 0)
    if not exe:
        code('CCriticalSection::Lock', 'critlock', 'thiscall', 2, 8,
             default={'ret': 1})
        code('CCriticalSection::Unlock', 'critunlock', 'thiscall', 0, 0)
    return m


SETS = {
    # nonempty sExtra + fetch ok: split(sExtra, max=1, width=nMaxWidth
    # -- the fix-5 witness) then +1: trim x2, gsr x2, release, clamp
    # min(0x2A+8, 0x17A) = 0x32.
    's01-fetchok': dict(blob=b'Hello world', nid=100,
                        fetch=1, find=0, split=1),
    # fetch FAILS -> Find(pos=5) lane: Left/TrimRight(lines[0])/Mid/
    # split(width nMaxWidth-8, max=1, out lines[1]) +1: trim x2, gsr x3.
    's02-findpos': dict(blob=b'Line A\nLine B', nid=100,
                        fetch=0, find=5, split=2),
    # nID == -1 -> Find(pos=-1) lane: Mid(0)/split(width-8, max=2, out
    # lines[0]), NO +1: trim x1, gsr x2.
    's03-noid': dict(blob=b'Line A\nLine B', nid=0xFFFFFFFF,
                     find=-1, split=2),
    # empty sExtra + fetch ok: strRes lane split(strRes.szText, width-8,
    # max=2, out lines[0]), NO +1: trim x1, gsr x2, release + clamp.
    's04-strres': dict(blob=b'', nid=100, fetch=1, split=2),
    # empty + nID == -1: Release-only early exit -- no split/trim/gsr,
    # no clamp; field_5E6 keeps its prologue zero; then the lock+copy
    # tail (deviation lane, not compared).
    's05-empty-noid': dict(blob=b'', nid=0xFFFFFFFF),
    # empty + fetch fails: same Release-only early exit.
    's06-empty-fetchfail': dict(blob=b'', nid=100, fetch=0),
    # strRes lane with split ret 0: no trim/gsr; final clamp =
    # min(0+8, 0x17A) = 8.
    's07-zerosplit': dict(blob=b'', nid=100, fetch=1, split=0),
    # gsr ret >= 0x10000, low WORD negative: the exe call site reads only
    # AX and compares SIGNED against field_5E6 (cmp ax 0x598af6-loop
    # 598b00 / tail loop 598ca3), so no store; ours compared the full
    # LONG and stored (SHORT)0x8000 -> clamp went negative. Diff set for
    # the SHORT-reading fix in both measure loops.
    's08-gsrwide-strres': dict(blob=b'', nid=100, fetch=1, split=2,
                               gsr=0x18000),
    # same witness through the nonempty fetch-ok lane (shared tail loop
    # at 0x598c99): split ret 1 -> +1 -> gsr x2 at 0x18000.
    's09-gsrwide-tail': dict(blob=b'Hello world', nid=100, fetch=1,
                             find=0, split=1, gsr=0x18000),
}
