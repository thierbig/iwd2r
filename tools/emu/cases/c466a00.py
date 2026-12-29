"""0x466A00 CGameAIBase::FinalSave() -- chapter-end autosave dispatch.

SHORT FinalSave()   thiscall, no stack args, plain ret (no /GS check).

Session gate: al = byte [g_pChitin 0x8CF6D8 + 0x1032] (CChitin::cNetwork
session-open, 0x952 + 0x6E0); nonzero -> also require byte [+0x1033]
(session-hosting) == 1, else jump to the tail with word [0x8485C4]
(ACTION_DONE -1) (0x466A1B-32).  So the MP JOINER (open && !hosting) is
blocked; SP (open==0 short-circuits the je) and the session HOST
(hosting==1 satisfies the cmp) both proceed to the save.

Open path (0x466A38): CInfGame = [g_pBaldurChitin 0x8CF6DC + 0x1C54];
ReleaseDeny 0x59A010(m_id [this+0x5C], THREAD_ASYNCH byte [0x851873]=0,
-1) on GetObjectArray (= CInfGame+0x372C); rc != SUCCESS [0x85186C]=0 ->
tail -1 (0x466A5D).  CString("000000002-Final-Save") literal 0x8A813C
ctor 0x7FCC88 on a stack temp; operator= 0x7FCD07 into CInfGame+0x4220
(m_sSaveGame) and into the SAVE_NAME static 0x8F3338; dtor 0x7FCC1A.
SaveGame 0x5AC430(1, 0, 1) on CInfGame.  Deny loop 0x466AD0-0x466B09:
GetDeny 0x599C70(m_id, THREAD_ASYNCH, &stack temp, -1), retry while rc
== SHARED [0x851870]=4 or DENIED [0x851871]=5 (backward je 0x466AD0);
exit: rc == SUCCESS -> word [0x8485C4] (ACTION_DONE -1) else word
[0x8485CA] (ACTION_ERROR -2) (0x466B0B-17).

OURS (src/CGameAIBase.cpp:4792, map ?FinalSave@CGameAIBase@@QAEFXZ; our
build addresses move with every build, so none are listed here):
arm-for-arm identical.  The session gate calls the real out-of-line
getters ?GetSessionOpen@CNetwork@@QAEEXZ = mov al,[ecx+0x6E0] /
?GetSessionHosting@CNetwork@@QAEEXZ = mov al,[ecx+0x6E1] on cNetwork
(CChitin+0x952, static_assert src/CChitin.h:295) -- 0x952+0x6E0 =
0x1032, the SAME absolute offsets the exe reads inline, so one plant
serves both sides.  The chitin chain runs real getters with the same
offsets (GetObjectGame = mov eax,[ecx+0x1C54], GetObjectArray = lea
eax,[ecx+0x372C]); retry codes are real static constants with the exe
values.  m_sSaveGame at CInfGame+0x4220 is static_assert'd
(src/CInfGame.h:615); SAVE_NAME is baked into code (exe static 0x8F3338,
ours ?SAVE_NAME@CScreenCharacter@@2VCString@@A, both "default").  The
literal is baked .rdata (exe 0x8A813C).

Task 260 (2026-12-29): the whole listing (0x466A00-0x466B2E) read again
next to ours and the source -- gate, ReleaseDeny, both assignments,
SaveGame(1,0,1), the SHARED/DENIED retry loop and the SUCCESS / else -2
exit are the same; no fix.  What the old case could not see is now
compared (CString bullet): the save name as text and both assignment
destinations.

Fixtures:
- BOTH chitin cells planted -> the same CHIT blob on both sides: gate
  cell (exe 0x8CF6D8 / ours ?g_pChitin@@3PAVCChitin@@A) and main cell
  (exe 0x8CF6DC / ours ?g_pBaldurChitin@@3PAVCBaldurChitin@@A); chain
  CHIT+0x1C54 -> OG, OG+0x372C -> ARRY; gate bytes at CHIT+0x1032/
  0x1033.  Unlike c467720 the gate cell is also deref'd (ours' getters
  really run through it).
- this 0x600 (m_id +0x5C per set), all blobs in identical order.
- CString ctor / operator= / dtor stubbed at FUNCTION level on BOTH
  sides (exe 0x7FCC88/0x7FCD07/0x7FCC1A, ours ??0CString@@QAE@PBD@Z /
  ??4CString@@QAEAAV0@ABV0@@Z / ??1CString@@QAE@XZ): the real bodies
  pull the MFC fixed-alloc heap (exe AllocBuffer -> EnterCriticalSection
  IAT) which is out of scope for this row.  Only the stack-temp `this`
  slots and the operator= source slot are masked (per-side stack
  addresses).  Everything a player can notice compares:
  * the ctor's literal as TEXT (arg_cstr: cstr:000000002-Final-Save on
    both sides) -- a wrong or truncated save name is a DIFF;
  * each operator= by its DESTINATION: the stub action records
    'm_sSaveGame' (game object + 0x4220, both sides), 'SAVE_NAME' (exe
    static 0x8F3338 / ours map symbol) or 'other' -- a wrong offset, a
    wrong static or a swapped order of the two assignments is a DIFF;
  * the ORDER of the ctor -> op=(m_sSaveGame) -> op=(SAVE_NAME) -> dtor
    stream in m.calls.
  One-sided flip proofs on scratch copies: the exe destinations no
  longer matching -> 6/8 DIFF; the exe literal changed by one letter ->
  6/8 DIFF (mp-joiner and releasedeny-fail return before the
  assignment and stay EQUAL).
- GetDeny: per-set rets; slots 0 (this = OG+0x372C, stable) / 1 (id) /
  4 (trailing -1) compare, the &out stack temp masked and the threadNum
  slot masked 0xFF.  No rets_writes -- the out param is never read;
  only rc drives the loop.  ReleaseDeny: id / threadNum(byte) / -1
  compare, per-set default ret.  SaveGame: this = OG and all three args
  (1, 0, 1) compare.  The threadNum byte mask: exe zero-extends
  (xor ecx,ecx; mov cl,[0x851873] 0x466A46-4E / 0x466ADC-E4) while ours
  keeps stale ecx upper bits (mov cl,[0xC54AC7] after GetObjectArray) --
  a uchar parameter makes only the low byte observable, so the fixture
  compares exactly that byte.
- sets cover: MP joiner (open && !hosting -> -1 with ZERO stub calls),
  SP full save -> -1, host (open && hosting) proceeds -> -1,
  ReleaseDeny failure -> -1 with only ReleaseDeny called,
  SHARED/DENIED retry -> -1, TIMEOUT(1) -> ACTION_ERROR -2, long retry
  [4,4,5,5,0] -> -1, m_id propagation into both deny calls.

No ours-side struct offsets pinned; exe image constants and cells are
exe-side literals (allowed).
"""
import struct

CASE = {
    'name': 'CGameAIBase::FinalSave', 'short': 'FinalSave',
    'exe': 0x466A00,
    'ours': ('map', '?FinalSave@CGameAIBase@@QAEFXZ'),
    'convention': 'thiscall', 'returns': 'u16',
    'this_class': None, 'this_size': 0x600,
    'members': (), 'field_mapped': False, 'vptr_norm': True,
    'extra': {
        # exe side (iwd2.exe literals are allowed)
        'gchitin_orig': 0x8CF6DC,       # g_pBaldurChitin cell (main chain)
        'gchitingate_orig': 0x8CF6D8,   # g_pChitin cell (session gate)
        'getdeny_orig': 0x599C70,       # CGameObjectArray::GetDeny
        'releasedeny_orig': 0x59A010,   # CGameObjectArray::ReleaseDeny
        'savegame_orig': 0x5AC430,      # CInfGame::SaveGame(BYTE,BYTE,BYTE)
        'ctor_orig': 0x7FCC88,          # CString::CString(LPCTSTR)
        'assign_orig': 0x7FCD07,        # CString::operator=(const CString&)
        'dtor_orig': 0x7FCC1A,          # CString::~CString
        'savename_orig': 0x8F3338,      # CScreenCharacter::SAVE_NAME
        # ours side (map symbols)
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gchitingate_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'getdeny_ours': ('map',
                         '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'releasedeny_ours': ('map',
                             '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'savegame_ours': ('map', '?SaveGame@CInfGame@@QAEHEEE@Z'),
        'ctor_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'assign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'savename_ours': ('map', '?SAVE_NAME@CScreenCharacter@@2VCString@@A'),
    },
}

W = dict(mid=0xBEEF000, open=0, host=0, rd=0, deny=[0])
SETS = {
    # MP joiner: session open, not hosting -> tail -1, ZERO stub calls
    'mp-joiner': dict(W, open=1, host=0),
    # SP: gate open==0 passes -> full save path -> -1
    'sp-save': W,
    # host: open && hosting -> gate PASSES -> full save path -> -1
    'hosting': dict(W, open=1, host=1),
    # ReleaseDeny rc 7 != SUCCESS -> tail -1, only ReleaseDeny called
    'releasedeny-fail': dict(W, rd=7),
    # SHARED -> DENIED -> SUCCESS through the deny retry loop -> -1
    'retry': dict(W, deny=[4, 5, 0]),
    # TIMEOUT (1): not SHARED/DENIED -> exit, not SUCCESS -> ACTION_ERROR
    'deny-error': dict(W, deny=[1]),
    # long retry: two SHARED, two DENIED, then SUCCESS -> -1
    'long-retry': dict(W, deny=[4, 4, 5, 5, 0]),
    # m_id propagation into the ReleaseDeny and GetDeny args
    'id-propagation': dict(W, mid=0x777),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    pack_into = struct.pack_into
    a = lambda n: addrs[n + '_orig' if side == 'orig' else n + '_ours']

    # both chitin cells -- exe literals / ours map symbols (both deref'd)
    GCHITIN = a('gchitin')
    GATEG = a('gchitingate')

    # blk-band blobs; allocation order identical on both sides so the
    # planted pointers are cross-side stable
    THISD = blk_alloc(0x600)   # CGameAIBase this (m_id +0x5C)
    CHIT = blk_alloc(0x2000)   # CChitin band (+0x1032/33 gate, +0x1C54)
    OG = blk_alloc(0x4480)     # CInfGame band (+0x372C array, +0x4220)
    ARRY = blk_alloc(0x10)     # CGameObjectArray this (stubs only)

    # -- blobs ----------------------------------------------------------
    th = bytearray(0x600)
    pack_into('<I', th, 0x5C, inp['mid'])

    deny = inp.get('deny', [0])

    m = Machine(side, pe, addrs[side], CASE['convention'], THISD, 0x600, [])
    m.uc.mem_write(THISD, bytes(th))
    # chitin: [gate cell] -> CHIT and [main cell] -> CHIT; gate bytes at
    # CHIT+0x1032/+0x1033 (exe reads them inline, ours via the real
    # GetSessionOpen/GetSessionHosting getters -- same absolutes);
    # CHIT+0x1C54 -> OG; OG+0x372C -> ARRY (real getters both sides)
    m.uc.mem_write(GCHITIN, pack('<I', CHIT))
    m.uc.mem_write(GATEG, pack('<I', CHIT))
    m.uc.mem_write(CHIT + 0x1032, pack('<B', inp['open']))
    m.uc.mem_write(CHIT + 0x1033, pack('<B', inp['host']))
    m.uc.mem_write(CHIT + 0x1C54, pack('<I', OG))
    m.uc.mem_write(OG + 0x372C, pack('<I', ARRY))
    m.this_init = bytes(m.uc.mem_read(THISD, 0x600))

    def stub(name, addr, conv, nargs, pop, kind='code', **kw):
        d = {'name': name, 'kind': kind, 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # CString machinery: function-level stubs on BOTH sides (real bodies
    # pull the MFC fixed-alloc heap -- see docstring).  task 260: the
    # literal is compared as TEXT and each assignment by its destination
    # (m_sSaveGame = the game object + 0x4220, or the SAVE_NAME static of
    # this image) -- a wrong name, offset or order of the two assignments
    # is a DIFF, not a masked slot.
    stub('CString(LPCTSTR)', a('ctor'), 'thiscall', 1, 4,
         arg_masks=[0, None], arg_cstr=[False, True], default={'ret': 0})

    def _assign(m, raw):
        dest = raw[0]
        tag = ('m_sSaveGame' if dest == OG + 0x4220 else
               'SAVE_NAME' if dest == a('savename') else 'other')
        return 0, [tag, 0]

    stub('CString::operator=', a('assign'), 'thiscall', 1, 4,
         action=_assign)
    stub('~CString', a('dtor'), 'thiscall', 0, 0,
         arg_masks=[0], default={'ret': 0})
    # ReleaseDeny(id, threadNum, -1): rc != SUCCESS -> tail; per-set rc.
    # threadNum is a uchar parameter (mangle ...QAEEHEI@Z: H,E,I) but the
    # callers load it differently: exe xor ecx,ecx + mov cl,[0x851873]
    # (0x466A46-4E, clean dword 0), ours mov cl,[0xC54AC7] with ecx still
    # holding the CInfGame ptr (stale upper bits, low byte 0).  Only the
    # byte the prototype consumes is observable -> mask that slot 0xFF.
    stub('ReleaseDeny', a('releasedeny'), 'thiscall', 3, 12,
         arg_masks=[0xFFFFFFFF, 0xFFFFFFFF, 0xFF, 0xFFFFFFFF],
         default={'ret': inp['rd']})
    # SaveGame(1, 0, 1) on CInfGame: all slots compare (this = OG)
    stub('SaveGame', a('savegame'), 'thiscall', 3, 12,
         arg_masks=[0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF],
         default={'ret': 0})
    # GetDeny(id, threadNum, &out, -1): scripted rc per set; the &out
    # stack temp is slot-index 2 in arg_masks (this excluded from nargs
    # but included at arg_masks[0]); threadNum slot masked 0xFF (uchar,
    # same codegen variance as ReleaseDeny above).  NOTE: per-set stub
    # returns must ride in 'default'/'rets' -- a top-level 'ret' key is
    # dead for plain stubs (machine._apply_stub overwrites it)
    stub('GetDeny', a('getdeny'), 'thiscall', 4, 16,
         arg_masks=[0xFFFFFFFF, 0xFFFFFFFF, 0xFF, 0, 0xFFFFFFFF],
         rets=deny)
    return m
