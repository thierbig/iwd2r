"""Emu case 0x4286B0 CBaldurChitin::AddMusicPosition.

exe: void AddMusicPosition(CResRef cResRef, INT nSong), thiscall, ret 0xc
(vanilla iwd2.exe listing addresses throughout).  The 8-byte CResRef
arrives BY VALUE: two dword pushes, lo at [esp+4], hi at [esp+8], nSong
at [esp+0xc] (the case passes three 'val' blocks in that order; Machine
pushes right-to-left so lo lands lowest).

Flow (guards in order, every exit -> 0x42880c epilog):
- 0x4286b6 `cmp dword [ebp+0x4f40],0` / je exit: m_pMusicPositions NULL.
- 0x4286c5 `push 0x8a6e70` (image bytes 58x8+NUL = "XXXXXXXX") /
  0x4286ca `lea ecx,[esp+0x20]` / 0x4286ce call 0x78abb0
  CResRef::operator==(const char*) / 0x4286d3 test eax,eax / 0x4286d5
  `jne 0x42880c`: equal -> exit.  0x78abb0 case-folds a-z -> A-Z both
  sides and stops at a NUL in the folded this-side byte.
- 0x4286db mov esi,[esp+0x24] (nSong) / 0x4286df test / 0x4286e1 jle
  exit: nSong <= 0.
- 0x4286e7 mov eax,[0x8cf6dc] (g_pBaldurChitin, BSS-zero in the emu) /
  0x4286ec lea ecx,[eax+0x3c8] / 0x4286f2 call 0x7aca20 GetSongPlaying /
  0x4286f7 cmp eax,esi / jne exit: must equal nSong.
- 0x42870b call 0x7ac840 GetSectionPlaying / 0x428710 test / jl exit:
  nSection >= 0.
- search 0x42872e-0x428740 over 64 x 0x14-byte entries at [ebp+0x4f40]:
  compares entry[0..7] against the arg resref lo (stack spill) + hi
  (edx); `cmp eax,0x3f / jge 0x42878b` exhaust -> nIndex=63.
- match at 0x428742 `test eax,eax / jle 0x4287c2` (index 0, no shift),
  else shift loop 0x428750-0x428787: for nIndex down to 1, entry copy
  entry[n]=entry[n-1] -- resref via call 0x78ac30 (below) + manual
  dwords [+8,+0xc,+0x10].
- insert 0x4287c2-0x428808: 0x78ac30(&arr[0].resRef, src=&arg), [+8]=
  nSong ([esp+0x2c]), [+0xc]=nSection ([esp+0x14]), 0x4287fc call
  0x7ac890 GetMusicPosition, [+0x10]=eax.  Epilog `ret 0xc`.

Stub contract:
- CResRef_eq_lit (exe 0x78abb0) vs CResRef_ne_lit (ours
  ??9CResRef@@QBEHPBD@Z, the negated same-compare): genuinely different
  callees with opposite returns, and the stub record includes the
  normalized retval (machine.py _apply_stub), so both are inline_ok --
  excluded from call comparison while their rets still drive control
  flow.  rets computed with the exe's fold+NUL-early-out semantics
  (_lit_eq below).
- CResRef_assign: exe 0x78ac30 is a TWO-stack-arg thiscall `ret 8` --
  mov eax,[esp+8] / mov edx,[eax] / mov [ecx],edx / mov eax,[eax+4] /
  mov [ecx+4],eax / mov eax,[esp+4] / mov [eax],edx / mov ecx,[ecx+4] /
  mov [eax+4],ecx / ret 8: it copies the 8-byte source (stack_args[1])
  through ECX AND through stack_args[0] (the caller's dead stack
  scratch, written but never read).  Both call sites push src first,
  scratch second: shift 0x428750-0x42876a `push edi / lea
  eax,[esp+0x1c] / push eax / mov ecx,esi / call 0x78ac30`, insert
  0x4287c2-0x4287d2 `lea eax,[esp+0x24] / push eax / lea
  ecx,[esp+0x1c] / push ecx / mov ecx,[ebp+0x4f40] / call 0x78ac30`.
  Stub: BOTH sides nargs 2 pop 8 action copy_ecx2 (machine.py, mirrors
  that body) -- ours ??4CResRef@@QAE?AV0@ABV0@@Z has the SAME ABI: its
  real body at 0x6ef1d0 (thunk 0x409e76) is `mov edi,ecx / mov
  ecx,[ebp+0xc] / call 0x416fe0 (source conversion) / mov esi,[eax+4] /
  mov edx,[eax] / mov eax,[ebp+8] / mov [edi+4],esi / mov [edi],edx /
  mov [eax+4],esi / mov [eax],edx / ret 8` -- ECX=dst1, [ebp+8]=dst2
  (the caller's dead temp at ebp-0xc), [ebp+0xc]=src.  Ours' call sites
  match: shift 0x48c310-0x48c312 `push esi / push eax (&[ebp-0xc]) /
  call 0x409e76`, insert 0x48c343-0x48c348 `push eax (&param) / lea
  eax,[ebp-0xc] / push eax / call 0x409e76`.  One stub spec serves both
  sides; inline_ok=True so the call records drop out of calls_eq and
  the write lane carries the comparison (the 8-byte dst1 write; both
  sides' dst2 scratch write lands in the stack region, dropped by
  keep()).
- GetSongPlaying (0x7aca20 / ?GetSongPlaying@CSoundMixer@@QAEHXZ),
  GetSectionPlaying (0x7ac840 / ...), GetMusicPosition (0x7ac890 / ...):
  same names both sides, thiscall nargs 0 pop 0 (pop>0 drifts esp -- the
  row-7 run-1 lesson), arg_masks[0] for ECX (exe 0+0x3c8 vs ours
  0+its cSoundMixer offset: both globals read BSS-zero, constants
  differ).  rets feed the guard compares / the insert store.
- No global preseed needed: g_pBaldurChitin is BSS-zero on both sides
  and every getter is out-of-line in ours (iwd2r.map), so the
  `mov eax,[g]; lea ecx,[eax+off]` shapes never deref the null pointer.

Plants:
- The 64-entry array (64 x 0x14) is blk_alloc'd identically both sides
  and planted via plain uc.mem_write (unrecorded): entries 0-3 filled
  (AAAABBBB/CCCCDDDD/EEEEFFFF/GGGGHHHH with songs 101-104), entries
  4-63 zero.  m_pMusicPositions points at it.  All body writes go
  through the array pointer, so they land in the blk region and are
  compared as ORDERED write sequences -- that is the verdict lane for
  the shift/insert/drop-oldest arms; the function writes nothing into
  this itself.
"""
import struct

# exe literals (call targets; the "XXXXXXXX" literal 0x8a6e70 is modeled
# by the CResRef_eq_lit stub's rets, not planted)
EXE_CMP = 0x78ABB0     # CResRef::operator==(const char*)
EXE_ASSIGN = 0x78AC30  # CResRef::operator=(const CResRef&)
EXE_SONG = 0x7ACA20    # CSoundMixer::GetSongPlaying
EXE_SEC = 0x7AC840     # CSoundMixer::GetSectionPlaying
EXE_POS = 0x7AC890     # CSoundMixer::GetMusicPosition

CASE = {
    'name': 'CBaldurChitin::AddMusicPosition',
    'short': 'musicpos: XXXXXXXX/empty/nSong/section guards, MRU shift, '
             'drop-oldest insert',
    'exe': 0x4286B0,
    'ours': ('map', '?AddMusicPosition@CBaldurChitin@@QAEXVCResRef@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurChitin',
    'this_size': 0x4F80,
    'members': ('m_pMusicPositions',),
    'field_mapped': False,
    'extra': {
        'cmp': EXE_CMP,
        'cmp_ours': ('map', '??9CResRef@@QBEHPBD@Z'),
        'assign': EXE_ASSIGN,
        'assign_ours': ('map', '??4CResRef@@QAE?AV0@ABV0@@Z'),
        'song': EXE_SONG,
        'song_ours': ('map', '?GetSongPlaying@CSoundMixer@@QAEHXZ'),
        'sec': EXE_SEC,
        'sec_ours': ('map', '?GetSectionPlaying@CSoundMixer@@QAEHXZ'),
        'pos': EXE_POS,
        'pos_ours': ('map', '?GetMusicPosition@CSoundMixer@@QAEHXZ'),
    },
    'returns': 'void',
}

# canonical prefill: 4 entries x (resref 8, song, section, position)
_E0 = b'AAAABBBB' + struct.pack('<iii', 101, 11, 201)
_E1 = b'CCCCDDDD' + struct.pack('<iii', 102, 12, 202)
_E2 = b'EEEEFFFF' + struct.pack('<iii', 103, 13, 203)
_E3 = b'GGGGHHHH' + struct.pack('<iii', 104, 14, 204)
ARR = _E0 + _E1 + _E2 + _E3


def _lit_eq(resref):
    # CResRef::operator==(const char*) 0x78abb0: fold a-z -> A-Z on the
    # this-side byte, compare against "XXXXXXXX", stop at a NUL in the
    # folded byte (return equal only if the NUL lands at index 8).
    lit = b'XXXXXXXX'
    for i in range(8):
        c = resref[i]
        c = c - 32 if 97 <= c <= 122 else c
        if c != lit[i]:
            return 0
        if c == 0:
            return 1
    return 1


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO  # same block addresses both sides
    this_size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(this_size)
    reslo = blk_alloc(4)
    reshi = blk_alloc(4)
    songblk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, this_size,
                [('resrefLo', reslo, 4, 'val'),
                 ('resrefHi', reshi, 4, 'val'),
                 ('nSong', songblk, 4, 'val')])

    arrblk = blk_alloc(0x500)
    m.uc.mem_write(arrblk, ARR + b'\x00' * (0x500 - len(ARR)))

    off = ctx['off'][side]['m_pMusicPositions']
    if inp.get('null'):
        m.set_this(off, struct.pack('<I', 0))
    else:
        m.set_this(off, struct.pack('<I', arrblk))
    m.set_arg('resrefLo', 0, inp['resref'][:4])
    m.set_arg('resrefHi', 0, inp['resref'][4:])
    m.set_arg('nSong', 0, struct.pack('<i', inp['song']))

    eq = _lit_eq(inp['resref'])
    if side == 'orig':
        m.add_stub({'name': 'CResRef_eq_lit', 'kind': 'code',
                    'addr': addrs['cmp'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'rets': [eq], 'inline_ok': True,
                    'default': {'ret': 0}})
    else:
        m.add_stub({'name': 'CResRef_ne_lit', 'kind': 'code',
                    'addr': addrs['cmp_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'rets': [1 - eq],
                    'inline_ok': True, 'default': {'ret': 0}})

    # BOTH sides share the ABI: ours ??4CResRef (0x6ef1d0, via thunk
    # 0x409e76) has the same two-stack-arg ret-8 dual-write shape as exe
    # 0x78ac30 -- mov edi,ecx / mov ecx,[ebp+0xc] / call 0x416fe0 (source
    # conversion) / copy [eax],[eax+4] to [edi] AND to [ebp+8]
    # (stack_args[0], the caller's dead temp) / ret 8.
    m.add_stub({'name': 'CResRef_assign', 'kind': 'code',
                'addr': addrs['assign'] if side == 'orig'
                else addrs['assign_ours'],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'action': 'copy_ecx2', 'arg_masks': [None, 0, 0],
                'inline_ok': True, 'default': {'ret': 0}})

    m.add_stub({'name': 'GetSongPlaying', 'kind': 'code',
                'addr': addrs['song'] if side == 'orig'
                else addrs['song_ours'],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'rets': [inp['cur'] & 0xFFFFFFFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'GetSectionPlaying', 'kind': 'code',
                'addr': addrs['sec'] if side == 'orig'
                else addrs['sec_ours'],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'rets': [inp['section'] & 0xFFFFFFFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'GetMusicPosition', 'kind': 'code',
                'addr': addrs['pos'] if side == 'orig'
                else addrs['pos_ours'],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'rets': [inp['position'] & 0xFFFFFFFF],
                'default': {'ret': 0}})

    return m


SETS = {
    # arg resref matches entry 2: two entry shifts (2<-1<-0), insert at 0,
    # entries 3+ untouched -- E2 is evicted
    'match-2-shift': dict(resref=b'EEEEFFFF', song=7, cur=7, section=3,
                          position=999),
    # matches entry 0: search index 0, no shift, insert at 0
    'match-0-noshift': dict(resref=b'AAAABBBB', song=42, cur=42, section=0,
                            position=1),
    # no match: full 63-entry shift drops E3 (the oldest live entry),
    # insert at 0
    'nomatch-full-shift': dict(resref=b'ZZZZ8888', song=9, cur=9, section=5,
                               position=77),
    # m_pMusicPositions NULL: exit before the compare call, zero calls,
    # zero writes
    'null-array': dict(resref=b'AAAABBBB', song=7, cur=7, section=3,
                       position=999, null=1),
    # the XXXXXXXX sentinel (exact bytes): compare equal -> exit after
    # the compare call, no getters, no writes
    'lit-XXXXXXXX': dict(resref=b'XXXXXXXX', song=7, cur=7, section=3,
                         position=999),
    # nSong <= 0: past the compare (EE.. != XXXXXXXX), jle exit
    'nsong-0': dict(resref=b'EEEEFFFF', song=0, cur=0, section=2,
                    position=5),
    # GetSongPlaying() != nSong: exit after one getter call
    'song-mismatch': dict(resref=b'EEEEFFFF', song=7, cur=101, section=3,
                          position=999),
    # nSection < 0: exit after both getter calls, no insert
    'section-neg': dict(resref=b'EEEEFFFF', song=7, cur=7, section=-1,
                        position=999),
    # all-NUL resref: NOT equal to XXXXXXXX (fold mismatch at index 0) so
    # the exe PROCEEDS and inserts it at 0 -- pre-fix ours exited here
    'empty-resref-inserts': dict(resref=b'\x00' * 8, song=5, cur=5,
                                 section=1, position=33),
}
