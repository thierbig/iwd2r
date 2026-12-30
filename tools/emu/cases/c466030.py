"""0x466030 CGameAIBase::RevealAreaOnMap() -- reveal an area on the
world map: sArea = m_curAction.GetString1(); pWorldMap =
g_pBaldurChitin->GetObjectGame()->GetWorldMap(sArea);
pWorldMap->EnableArea(pWorldMap->sub_55A3A0(), CResRef(sArea), TRUE);
g_pBaldurChitin->GetObjectGame()->FeedBack(FEEDBACK_WORLDMAP_UPDATE, 0,
TRUE); g_pBaldurChitin->GetBaldurMessage()->SendMapWorldRevealArea(
m_curAction.GetString1()); return ACTION_DONE.

Evidence docs/evidence/466030.md.  Exe body (SEH frame) at
/tmp/466030.dis, ours (src/CGameAIBase.cpp:4639) at
/tmp/466030.ours.dis -- same shape with ONE known asymmetry: the exe
INLINES the second GetObjectGame as `mov edx,[0x8CF6DC]; mov
ecx,[edx+0x1C54]` (CBaldurChitin::m_pObjectGame read) while ours keeps
it out-of-line (two 0x4E- / 0x40D55D-thunk calls, src calls the getter
twice) -- Task 208 doctrine: both-side inline_ok stub with default ret
= the inline-read value (the planted game block), so the count
asymmetry is absorbed and the exe's inlined read still sees the same
pointer via the planted global.

Global plumbing: exe reads g_pBaldurChitin from its .data global
0x8CF6DC (exe literal, src/CBaldurChitin.cpp); ours reads its own
g_pBaldurChitin (resolved via the build map -- no ours address
literal).  Both are planted with the same chitin block, and the exe's
inlined m_pObjectGame read [chitin+0x1C54] is planted with the game
block on both sides so FeedBack's this compares too.

Contracts (read side by side again, Task 260): every callee is
stubbed except CResRef::CResRef(const CString&), which runs FOR REAL on
both sides (it reads only the planted CString bytes -- c78a970).  What
the old sets never compared: the AREA NAME itself -- GetString1's
by-value CStrings were masked and the CResRef argument of EnableArea was
a masked pointer.  Now the two GetString1 calls hand back case-planted
CStringData blobs (per set 'a' then 'b'; the game answers the same
string twice -- two different answers tell the two lanes apart) and the
stubs that take a by-value string record its CONTENT:

  GetWorldMap        'cstr:<text>'  of the temp the copy ctor built
  CResRef ctor       real: 8 bytes written into the caller's temp
  EnableArea         idx, 'resref:<8 bytes>' (upcased/clipped by the real
                     ctor), TRUE
  SendMapWorldRevealArea 'cstr:<text>' of the by-value temp

CString copy ctor = init_cstr/ecx_deref_arg0 (share the data pointer,
the exe's nRefs >= 0 arm of 0x7FC98F; no refcount traffic is modelled).
The frame starts zeroed, so a temp nobody wrote reads 'cstr:<null>'.

Known, absorbed asymmetries: the exe INLINES the second GetObjectGame
(`mov ecx,[edx+0x1C54]`, exe 0x4660B3) where ours calls the getter
twice; the exe constructs the second GetString1 result straight into
SendMapWorldRevealArea's by-value slot (0x4660CB..0x4660D5: one copy
ctor 0x466070, one ~CString 0x466104) where the source's named local
sAreaSend gives ours a second copy ctor and a second ~CString.  All
three are inline_ok stubs, so the count difference is absorbed; the
order GetString1 (0x4660D5) before GetBaldurMessage (0x4660E5) is the
same.  The exe's `mov [esp+0x28],0` / `mov BYTE [esp+0x24],0` are its
EH state byte (the pushed -1 of the SEH record), not a member store.

Still masked / stubbed: CString copy ctor, ~CString, GetObjectGame,
GetWorldMap (ret world-map block), sub_55A3A0 (ret = the per-set idx),
FeedBack (SHORT id 10 = FEEDBACK_WORLDMAP_UPDATE, 0, TRUE -- compared),
GetBaldurMessage (ret message block).  Return: ACTION_DONE = -1 (exe
`mov si,[0x8485C4]`).
"""

import struct

CASE = {
    'name': 'CGameAIBase::RevealAreaOnMap',
    'short': 'RevealAreaOnMap: GetWorldMap + EnableArea(sub_55A3A0(), CResRef, TRUE) + FeedBack + SendMapWorldRevealArea',
    'exe': 0x466030,
    'ours': ('map', '?RevealAreaOnMap@CGameAIBase@@QAEFXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x5A0,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'u16',
    'extra': {
        'gpc_orig': 0x8CF6DC,
        'gpc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gs1_orig': 0x41E1B0,
        'gs1_ours': ('map', '?GetString1@CAIAction@@QBE?AVCString@@XZ'),
        'cscc_orig': 0x7FC98F,
        'cscc_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'gog_orig': 0x40CB10,
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'gwm_orig': 0x5C78F0,
        'gwm_ours': ('map', '?GetWorldMap@CInfGame@@QAEPAVCWorldMap@@VCString@@@Z'),
        'crr_orig': 0x78A970,
        'crr_ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
        's55_orig': 0x55A3A0,
        's55_ours': ('map', '?sub_55A3A0@CWorldMap@@QAEIXZ'),
        'ea_orig': 0x55A320,
        'ea_ours': ('map', '?EnableArea@CWorldMap@@QAEXIABVCResRef@@H@Z'),
        'fb_orig': 0x5C2630,
        'fb_ours': ('map', '?FeedBack@CInfGame@@QAEXFHE@Z'),
        'gbm_orig': 0x425CA0,
        'gbm_ours': ('map', '?GetBaldurMessage@CBaldurChitin@@QAEPAVCBaldurMessage@@XZ'),
        'smw_orig': 0x436050,
        'smw_ours': ('map', '?SendMapWorldRevealArea@CBaldurMessage@@QAEEVCString@@@Z'),
        'csdtor_orig': 0x7FCC1A,
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
        # the real CResRef ctor: ours imports memcpy (unbound IAT), the
        # exe copies inline (rep movs 0x78ACEE) -- c78a970 precedent
        'memcpy_ours': ('import', 'memcpy'),
    },
}

THIS_SIZE = 0x5A0
CURACTION = 0x476             # m_curAction (static_asserted in src)
MOBJGAME = 0x1C54             # CBaldurChitin::m_pObjectGame (exe pins the inline read here)
CHITIN_SIZE = 0x2000          # covers MOBJGAME + 4
WM_SIZE = 0x100
BM_SIZE = 0x100


def cstr_blob(m, text):
    """A planted CStringData (nRefs 1, nDataLength at chars-8,
    nAllocLength at chars-4) + the chars + NUL in one case block; returns
    m_pchData (the char pointer)."""
    from machine import blk_alloc
    d = blk_alloc(12 + len(text) + 1)
    m.uc.mem_write(d, struct.pack('<iii', 1, len(text), len(text))
                   + bytes(text) + b'\0')
    return d + 12


def cstr_of(m, data):
    """'cstr:<text>' of a CString passed BY VALUE: a CString is one dword
    (m_pchData), so the argument slot itself holds the data pointer.  The
    frame starts zeroed, so a temp nobody wrote into reads
    'cstr:<null>'."""
    if not data:
        return 'cstr:<null>'
    try:
        return m._cstr_at(data)
    except Exception:
        return 'cstr:<unreadable %#x>' % data


def enable_area(m, raw):
    """CWorldMap::EnableArea(UINT, const CResRef&, int): raw = [this, idx,
    &CResRef, flag].  The 8 resref bytes the real ctor wrote are the
    claim; the pointer itself is a per-side stack temp."""
    try:
        res = bytes(m.uc.mem_read(raw[2], 8)).rstrip(b'\0').decode('latin-1')
    except Exception:
        res = '<unreadable %#x>' % raw[2]
    return 0, [m._norm(raw[0]), '%#x' % raw[1], 'resref:' + res,
               '%#x' % raw[3]]


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(max(THIS_SIZE, ctx.get('our_end') or 0))
    pg = blk_alloc(CHITIN_SIZE)     # CBaldurChitin
    pwm = blk_alloc(WM_SIZE)        # CWorldMap
    pbm = blk_alloc(BM_SIZE)        # CBaldurMessage

    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE, [])
    blob = b'\xAA' * max(THIS_SIZE, ctx.get('our_end') or 0)
    m.set_this(0, blob)

    # g_pBaldurChitin = chitin block, both sides (exe .data literal;
    # ours resolved through the build map -- no ours address literal)
    m.uc.mem_write(addrs['gpc_' + side], struct.pack('<I', pg))
    # exe inlines GetObjectGame as `mov ecx,[edx+0x1C54]` for the
    # FeedBack call -- plant m_pObjectGame = game block so the inlined
    # read and ours' stubbed call hand FeedBack the same this
    m.uc.mem_write(pg + MOBJGAME, struct.pack('<I', pg))

    # what m_curAction.GetString1() answers: 'a' the first time, 'b' the
    # second -- each a planted CStringData (nRefs, nDataLength at chars-8,
    # nAllocLength) + chars; the sret slot gets the m_pchData of it
    pa = cstr_blob(m, inp['a'])
    pb = cstr_blob(m, inp['b'])
    m.add_stub({'name': 'CAIAction::GetString1', 'kind': 'code',
                'addr': addrs['gs1_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0],       # sret = per-side stack temp
                'ret': 'arg0',
                'rets_writes': [[(0, [pa])], [(0, [pb])]]})
    m.add_stub({'name': 'CString::CString(CString const&)', 'kind': 'code',
                'addr': addrs['cscc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True,
                'arg_masks': [0, 0],          # in-place temp + src temp
                'action': 'init_cstr', 'via': 'ecx_deref_arg0'})  # share
    # exe: 1 out-of-line call (0x46607B) + 1 INLINED read [gpc+0x1C54];
    # ours: 2 out-of-line calls.  inline_ok absorbs the count asymmetry
    # (Task 208); default ret = the planted game block either way.
    m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                'addr': addrs['gog_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'default': {'ret': pg}})
    # the by-value string's CONTENT is the claim: a stack temp's address
    # is 'STACK*' on both sides, its m_pchData text is not
    m.add_stub({'name': 'CInfGame::GetWorldMap', 'kind': 'code',
                'addr': addrs['gwm_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0],        # CString by-value temp
                'action': lambda m, raw: (pwm, [m._norm(raw[0]),
                                                 cstr_of(m, raw[1])])})
    # CResRef::CResRef(const CString&) runs FOR REAL on both sides (no
    # stub; c78a970: it reads only the planted CString bytes and returns
    # this -- ours reads EAX right after the call, 0x4E5AF3 `mov esi,eax`).
    # Its one call: ours' memcpy import (honest 3-arg copy, cdecl; the
    # exe's inline rep movs is its counterpart -> inline_ok).
    if side == 'ours':
        m.add_stub({'name': 'memcpy', 'addr': addrs['memcpy_' + side],
                    'kind': 'iat', 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'inline_ok': True,
                    'action': 'copy'})
    # the varied plumbing value -> EnableArea's UINT arg
    m.add_stub({'name': 'CWorldMap::sub_55A3A0', 'kind': 'code',
                'addr': addrs['s55_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': inp['idx']}})
    m.add_stub({'name': 'CWorldMap::EnableArea', 'kind': 'code',
                'addr': addrs['ea_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'action': enable_area})
    m.add_stub({'name': 'CInfGame::FeedBack', 'kind': 'code',
                'addr': addrs['fb_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12})         # id=10, 0, TRUE + this all compared
    m.add_stub({'name': 'CBaldurChitin::GetBaldurMessage', 'kind': 'code',
                'addr': addrs['gbm_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': pbm}})
    m.add_stub({'name': 'CBaldurMessage::SendMapWorldRevealArea', 'kind': 'code',
                'addr': addrs['smw_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'action': lambda m, raw: (0, [m._norm(raw[0]),
                                              cstr_of(m, raw[1])])})
    m.add_stub({'name': '~CString', 'kind': 'code',
                'addr': addrs['csdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'arg_masks': [0]})              # receiver = stack temp
    return m


# idx = sub_55A3A0's answer (EnableArea's UINT); a / b = what
# m_curAction.GetString1() answers the first / the second time.  In the
# game it is the same member both times; two different answers tell the
# GetWorldMap lane (a) from the SendMapWorldRevealArea lane (b).
SETS = {
    'idx-one': dict(idx=1, a=b'AR1000', b=b'AR1000'),
    'idx-zero': dict(idx=0, a=b'AR1100', b=b'AR1200'),
    'idx-u32-max': dict(idx=0xFFFFFFFF, a=b'ar2000', b=b'AR2000'),
    'idx-mid': dict(idx=0x1234, a=b'LONGNAME12', b=b'X'),
    'empty-first': dict(idx=2, a=b'', b=b'AR3000'),
    'eight': dict(idx=0x7FFFFFFF, a=b'ar4000xy', b=b'AR4000XY'),
}
