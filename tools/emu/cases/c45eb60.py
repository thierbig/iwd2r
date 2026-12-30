"""0x45EB60 CGameAIBase::PlaySound(LONG x, LONG y, BOOL bPoint)

Builds a CSound from the current action's string1 resref, cancels a still
loading previous res, requests the new one, and plays it at (x, y) --
or at m_pos when bPoint is FALSE.  Returns ACTION_ERROR (-2) when the
sound is looping, else ACTION_DONE (-1).  The exe's connected-host
message block is omitted in ours (NOTE in src + ADR 0002); the fixture
plants zero host flags so the exe takes the same single-player path and
that region is not compared.

Fixture contract:
- CSound is a stack local in both frames: exe entry_esp-0x70 (lea ecx,
  [esp+0x24] at 0x45EB77 with esp=entry-0x94), ours entry_esp-0x80
  (lea ecx,[ebp-0x7c] at 0x4DEA98, ebp=entry-4).  CSound::CSound is
  stubbed on both sides (its exe body pokes the mixer global 0x9060EC;
  ours sets a member), so the fixture PRESEEDS the object instead:
  bLoading +4, pRes +8, cResRef +0xC, m_nLooping +0x48 (CResHelper
  header offsets + CSound.h /* 0048 */, proven by both listings:
  exe cmp [esp+0x6c] at 0x45ECAA, ours cmp [ebp-0x34] at 0x4DEBF1).
  Every set drives the looping gate through real code on both sides.
- Exe INLINES the outer resref compare (2x dword cmp at 0x45EBD3);
  ours calls operator!=(const CResRef&) out-of-line -> ours-only
  inline_ok stub whose ret is computed from the planted bytes.
  The empty-string guard compares pair exe operator!= with ours
  operator!= at empty#1 but exe operator== with ours operator!= at
  empty#2 (and ours hits ONE address twice) -> all four compare
  callees are inline_ok with rets computed from the compared object's
  first byte; the dance's real outcomes (CancelRequest / GetResObject
  / operator= calls) are recorded and carry the semantics.
- GetString1 (sret) and CResRef(const CString&) are stubbed with
  callable semantics: the sret gets a planted CString object at an
  address identical on both sides (BLK trick), the ctor folds
  min(8,len) buffer bytes upper-case into the temp and records the
  folded bytes, so every later compare sees the same content.
- operator= variants return CResRef by value (2 stack pushes, ret 8):
  stubbed 'copy_ecx2' n=8 on both sides, recorded by name.  ours'
  empty source is the "" literal ??_C@_00CNPNBAHC@@ (recording.obj,
  1 byte in image); the fixture zeroes 8 bytes there so the copy
  matches the exe's 16-zero global at 0x8C5CF8.
- CRes::CancelRequest/Request, CDimm::GetResObject and the CSound
  method calls are stubbed and recorded on both sides; GetResObject's
  ret (0 vs planted CRes*) is the per-set control-flow flip proven by
  --verbose record counts.  Bart-lane CSound callees are stubs here,
  which the batch rules allow.
- Sound-play coordinates ride the compared Play(x,y,0,0) args: the
  bPoint=FALSE sets prove both sides read m_pos at this+6/+0xA and
  ignore the stack x/y.  m_pArea (this+0x12) is planted at the same
  address on both sides and compared inside SetChannel's args.
- g_pChitin: exe reads [0x8CF6D8] (src/CChitin.cpp:538) in the dance
  (lea +0x542 cDimm) and in the MP block; ours reads its own cell.
  Both cells planted with the same block address; the image lane
  compares the cells byte-wise.

Task 260 re-read (0x45EB60-0x45EDC9 vs src/CGameAIBase.cpp:6332 and
the inlined CResHelper::SetResRef src/CRes.h:93), no code difference.
Ticked off: bPoint is tested against 0 (0x45EB90 cmp eax,edi); when it
is 0 the y ARGUMENT slot is overwritten with m_pos.y (0x45EBA1) and
ebx takes m_pos.x, both read as dwords (0x45EB9B / 0x45EB9E); the
outer compare is two inlined dword compares (0x45EBD7 / 0x45EBE1);
the cancel guard is pRes, then cResRef != "", then bLoading (0x45EBEF
/ 0x45EC01 / 0x45EC07), CancelRequest 0x45EC0D; cNewResRef == "" ->
pRes = NULL and cResRef = "" (0x45EC24-0x45EC36); GetResObject gets
(&cNewResRef, 4, 1) (0x45EC42-0x45EC51); a miss resets the same way
(0x45EC5A-0x45EC6C); a hit stores pRes, then bLoading = 1, Request,
and only then cResRef = cNewResRef (0x45EC75-0x45EC94); the temp
CString dies before the looping gate (0x45ECA5); m_nLooping is
compared as a dword (0x45ECAA); SetFireForget(1), SetChannel(2,
m_pArea this+0x12), Play(x, y, 0, 0), ACTION_DONE / ACTION_ERROR in ax.
Two fixture faults, fixed: m_pos was planted as two SHORTs (pack
'<hh' at this+6) although both sides read two LONGs (x at +6, y at
+0xA) -- every bPoint=0 set played at (30 | 40<<16, 0) on both sides;
and ours' operator!=(const CResRef&) stub folded both sides although
the function is a memcmp of the 8 raw bytes (src/CResRef.cpp:77) like
the exe's inline compare.  Lanes that had never run: cNewResRef == ""
inside the dance (the old empty-resref-string set skips the dance
because the stored resref is empty too), a stored name equal in its
first four bytes, a full dance before the looping gate.  7 sets: empty
new name after a loaded old one, GONG02 vs GONG01, a lowercase stored
name, negative point coordinates, bPoint = 2, m_pos through cancel +
request, ACTION_ERROR after a full dance with m_nLooping = -1.
"""
from struct import pack, unpack_from

CASE = {
    'name': 'CGameAIBase::PlaySound',
    'short': 'CGameAIBase::PlaySound',
    'exe': 0x45EB60,
    # ours' member is PlaySound; mmsystem.h's PlaySound macro renames the
    # symbol to PlaySoundA in ours' build (source name unchanged).
    'ours': ('map', '?PlaySoundA@CGameAIBase@@QAEFHHH@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x700,
    'members': (),
    'field_mapped': False,
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gs1_orig': 0x41E1B0,            # CAIAction::GetString1
        'gs1_ours': ('map', '?GetString1@CAIAction@@QBE?AVCString@@XZ'),
        'rrctor_orig': 0x78A970,         # CResRef::CResRef(const CString&)
        'rrctor_ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
        'rrne_cstr_orig': 0x78AB40,      # CResRef::operator!=(const char*)
        'rrne_cstr_ours': ('map', '??9CResRef@@QBEHPBD@Z'),
        'rreq_cstr_orig': 0x78ABB0,      # CResRef::operator==(const char*)
        'rrne_ref_ours': ('map', '??9CResRef@@QBEHABV0@@Z'),
        'rrassign_ref_orig': 0x78AC30,   # CResRef::operator=(const CResRef&)
        'rrassign_ref_ours': ('map', '??4CResRef@@QAE?AV0@ABV0@@Z'),
        'rrassign_str_orig': 0x78AD40,   # CResRef::operator=(const char*)
        'rrassign_str_ours': ('map', '??4CResRef@@QAE?AV0@PBD@Z'),
        'cancel_orig': 0x77E370,         # CRes::CancelRequest
        'cancel_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'getres_orig': 0x786DF0,         # CDimm::GetResObject
        'getres_ours': ('map',
                        '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'request_orig': 0x77E610,        # CRes::Request
        'request_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'sndctor_orig': 0x7A8BB0,        # CSound::CSound
        'sndctor_ours': ('map', '??0CSound@@QAE@XZ'),
        'sff_orig': 0x7A8F60,            # CSound::SetFireForget
        'sff_ours': ('map', '?SetFireForget@CSound@@QAEHH@Z'),
        'setch_orig': 0x7AA4B0,          # CSound::SetChannel
        'setch_ours': ('map', '?SetChannel@CSound@@QAEHHI@Z'),
        'play_orig': 0x7A9DB0,           # CSound::Play
        'play_ours': ('map', '?Play@CSound@@QAEHHHHH@Z'),
        'snddtor_orig': 0x7A8E20,        # ~CSound
        'snddtor_ours': ('map', '??1CSound@@UAE@XZ'),
        'strdtor_orig': 0x7FCC1A,        # ~CString
        'strdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'empty_orig': 0x8C5CF8,          # exe global empty CResRef
        'empty_ours': ('map', '??_C@_00CNPNBAHC@@'),
    },
    'returns': 'u16',
    'image': [
        {'name': 'g_pChitin cell', 'orig': 0x8CF6D8, 'size': 4,
         'ours': ('map', '?g_pChitin@@3PAVCChitin@@A')},
    ],
}


def _fold(b):
    return bytes((c - 32) if 96 < c < 123 else c for c in b)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, blk_alloc, Machine, ESP0

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0x700)
    area = blk_alloc(0x400)
    chitin = blk_alloc(0x1100)
    pres = blk_alloc(0x40)
    cx, cy, cbp = blk_alloc(4), blk_alloc(4), blk_alloc(4)
    csbase = blk_alloc(32)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('x', cx, 4, 'val'), ('y', cy, 4, 'val'),
                 ('bPoint', cbp, 4, 'val')])

    # stack args
    m.uc.mem_write(cx, pack('<i', inp['x']))
    m.uc.mem_write(cy, pack('<i', inp['y']))
    m.uc.mem_write(cbp, pack('<i', inp['bpoint']))

    # this: m_pos +6/+0xA, m_pArea +0x12 (CGameObject.h offsets, proven by
    # both listings: exe mov ebp+0xa/ebp+6 at 0x45EB8A; ours esi+6/esi+0xa
    # at 0x4DEAB6, and both push [esi+0x12] into SetChannel)
    # Two LONGs: x at +6, y at +0xA (both sides load dwords: exe
    # 0x45EB9B / 0x45EB9E).  Task 260: was pack '<hh', so y always read
    # as 0 and x carried y in its high word.
    m.uc.mem_write(this + 6, pack('<ii', inp['px'], inp['py']))
    m.uc.mem_write(this + 0x12, pack('<I', area))

    # g_pChitin: same planted pointer in both cells (compared in the image
    # lane); cDimm at +0x542 is only ever lea'd (GetResObject stubbed).
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))

    # sound local: entry_esp = ESP0 - 4*(3 args + ret) = ESP0-16 (start()
    # pushes exactly that); exe frame -0x70, ours frame -0x80.
    sound = ESP0 - 16 - (0x70 if side == 'orig' else 0x80)
    m.uc.mem_write(sound + 4, pack('<I', inp['bloading']))
    m.uc.mem_write(sound + 8, pack('<I', pres if inp['pres'] else 0))
    old = inp['old']
    m.uc.mem_write(sound + 0xC, old + b'\0' * (8 - len(old)))
    m.uc.mem_write(sound + 0x48, pack('<i', inp['looping']))

    # ours' "" literal is 1 byte in the image; exe's empty CResRef global
    # is 16 zero bytes.  operator=(const char*) copies 8 bytes from the
    # source, so zero 8 bytes there to keep the copies identical.
    if side == 'ours':
        m.uc.mem_write(addrs['empty_ours'], b'\0' * 8)

    # planted CString object (identical address both sides): header
    # {nRefs=1, len, alloc=128} + buffer; m_pchData = base+12.
    name = inp['resref']
    m.uc.mem_write(csbase, pack('<iii', 1, len(name), 128))
    m.uc.mem_write(csbase + 12, name + b'\0' * (8 - len(name)))
    pdata = csbase + 12

    def _gs1(mm, raw):
        # sret fill: the caller's CString temp := planted object.  A real
        # sret callee returns the temp's address in EAX (Task 203) -- the
        # exe pushes EAX into the CResRef ctor, so returning pdata here
        # would hand it the buffer pointer instead of the object.
        mm.uc.mem_write(raw[1], pack('<I', pdata))
        return raw[1], pdata

    def _rrctor(mm, raw):
        # CResRef(const CString&): fold min(8,len) buffer bytes into the
        # temp at ECX; record the folded bytes the compares will see.
        cptr = unpack_from('<I', mm.uc.mem_read(raw[1], 4))[0]
        n = unpack_from('<i', mm.uc.mem_read(cptr - 8, 4))[0]
        data = _fold(bytes(mm.uc.mem_read(cptr, min(n, 8))))
        data = data + b'\0' * (8 - len(data))
        mm.uc.mem_write(raw[0], data)
        return raw[0], data.hex()

    def _first(mm, addr):
        c = bytes(mm.uc.mem_read(addr, 1))[0]
        return c - 32 if 96 < c < 123 else c

    def _ne_cstr(mm, raw):
        # operator!=(const char*): nonzero first byte of *this => differs.
        return (1 if _first(mm, raw[0]) else 0), None

    def _eq_cstr(mm, raw):
        return (0 if _first(mm, raw[0]) else 1), None

    def _ne_ref(mm, raw):
        # operator!=(const CResRef&): memcmp of the 8 raw bytes
        # (src/CResRef.cpp:77) -- the same bytes the exe compares
        # inline.  No folding here: a lowercase stored name differs.
        a = bytes(mm.uc.mem_read(raw[0], 8))
        b = bytes(mm.uc.mem_read(raw[1], 8))
        return (1 if a != b else 0), None

    # recorded on both sides
    m.add_stub({'name': 'CAIAction::GetString1', 'kind': 'code',
                'addr': addrs['gs1_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': _gs1})
    m.add_stub({'name': 'CResRef::CResRef(const CString&)', 'kind': 'code',
                'addr': addrs['rrctor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': _rrctor})
    m.add_stub({'name': 'CResRef::operator=(const CResRef&)', 'kind': 'code',
                'addr': addrs['rrassign_ref_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': 'copy_ecx2', 'n': 8,
                'arg_masks': [0, 0, 0]})
    m.add_stub({'name': 'CResRef::operator=(const char*)', 'kind': 'code',
                'addr': addrs['rrassign_str_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': 'copy_ecx2', 'n': 8,
                'arg_masks': [0, 0, 0]})
    m.add_stub({'name': 'CRes::CancelRequest', 'kind': 'code',
                'addr': addrs['cancel_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CDimm::GetResObject', 'kind': 'code',
                'addr': addrs['getres_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [0, None, None],
                'default': {'ret': pres if inp['res_ok'] else 0}})
    m.add_stub({'name': 'CRes::Request', 'kind': 'code',
                'addr': addrs['request_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CSound::CSound', 'kind': 'code',
                'addr': addrs['sndctor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CSound::SetFireForget', 'kind': 'code',
                'addr': addrs['sff_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CSound::SetChannel', 'kind': 'code',
                'addr': addrs['setch_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CSound::Play', 'kind': 'code',
                'addr': addrs['play_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'arg_masks': [0],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CSound::~CSound', 'kind': 'code',
                'addr': addrs['snddtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['strdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    # absorbed compare asymmetries: exe inlines the outer compare and pairs
    # operator== with ours' operator!= at empty#2; ours reuses one address
    # for both != calls.  Rets computed from the compared object's bytes.
    m.add_stub({'name': 'CResRef::operator!=(const char*)', 'kind': 'code',
                'addr': addrs['rrne_cstr_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': _ne_cstr, 'inline_ok': True})
    if side == 'orig':
        m.add_stub({'name': 'CResRef::operator==(const char*)', 'kind': 'code',
                    'addr': addrs['rreq_cstr_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                    'action': _eq_cstr, 'inline_ok': True})
    else:
        m.add_stub({'name': 'CResRef::operator!=(const CResRef&)',
                    'kind': 'code', 'addr': addrs['rrne_ref_ours'],
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'arg_masks': [0, 0], 'action': _ne_ref,
                    'inline_ok': True})

    return m


W = dict(x=100, y=200, bpoint=1, px=30, py=40,
         resref=b'GONG01', old=b'', pres=0, bloading=0,
         res_ok=0, looping=0)

SETS = {
    # bPoint: play at the given coords; new resref misses -> res=NULL,
    # cResRef reset to "", ACTION_DONE.
    'point-new-missing': dict(W),
    # bPoint FALSE: both sides must take m_pos (30,40) and ignore the
    # stack x/y; different resref name to keep the ctor honest.
    'area-pos-normalize': dict(W, bpoint=0, x=0x3FFFFFFF, y=0x3FFFFFFF,
                               resref=b'AMBIEN1'),
    # GetResObject returns a res: Request fires, operator=(const CResRef&)
    # copies the new bytes into the sound's cResRef.
    'new-res-found-request': dict(W, resref=b'AMBIEN1', res_ok=1),
    # looping sound: dance still runs, then ACTION_ERROR (-2), no play.
    'looping-action-error': dict(W, looping=1),
    # new == current: outer compare false, whole dance skipped.
    'same-resref-skip-dance': dict(W, old=b'GONG01'),
    # guard fully true: CancelRequest on the old res, then reset to "".
    'cancel-old-res-loading': dict(W, old=b'OLDRES1', pres=1, bloading=1),
    # empty CString name: temp is all zeros, outer compare equal, skip.
    'empty-resref-string': dict(W, resref=b''),
    # guard clause 1 boundary: pRes NULL -> no cancel even though the
    # resref is non-empty and bLoading is set.
    'cancel-gate-pres-null': dict(W, old=b'OLDRES1', bloading=1),
    # guard clause 2 boundary: pRes set, bLoading set, but cResRef "".
    'cancel-gate-empty-resref': dict(W, pres=1, bloading=1),
    # guard clause 3 boundary: pRes set, resref set, bLoading FALSE.
    'cancel-gate-not-loading': dict(W, old=b'OLDRES1', pres=1),
    # Task 260: lanes that had never run.
    # A loaded old res and an empty new name: CancelRequest, then the
    # cNewResRef == "" branch resets pRes and cResRef.
    'empty-new-cancels-old': dict(W, resref=b'', old=b'OLDRES1', pres=1,
                                  bloading=1),
    # Equal in the first four bytes: only the second dword compare
    # (0x45EBE1) tells the names apart.
    'same-first-four': dict(W, resref=b'GONG01', old=b'GONG02'),
    # A lowercase stored name: the compares are raw, so the dance runs.
    'stored-lowercase': dict(W, resref=b'GONG01', old=b'gong01', pres=1,
                             bloading=1, res_ok=1),
    'point-negative': dict(W, x=-5, y=-7),
    'point-flag-two': dict(W, bpoint=2, px=30, py=40),
    # m_pos through the whole dance: cancel, new res found, request.
    'area-pos-found': dict(W, bpoint=0, x=0x3FFFFFFF, y=0x3FFFFFFF,
                           resref=b'AMBIEN1', old=b'OLDRES1', pres=1,
                           bloading=1, res_ok=1),
    # Full dance, then m_nLooping = -1 (dword compare): ACTION_ERROR,
    # nothing played.
    'looping-after-request': dict(W, old=b'OLDRES1', pres=1, bloading=1,
                                  res_ok=1, looping=-1),
}
