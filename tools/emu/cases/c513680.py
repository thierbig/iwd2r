"""0x513680 CMessageFloatText::Run(void).

Deny wheel: GetDeny(m_targetId, THREAD_ASYNCH, &ppObj, -1) on the
shared CGameObjectArray (game+0x372C both sides), retrying on
SHARED/DENIED (call 0x5136C0), bailing without any release on anything
else.  On SUCCESS the target's virtual GetObjectType gates the body
through a C++ short-circuit OR: vcall [eax+4] 0x5136FA compared against
TYPE_SPRITE, and only on mismatch a SECOND vcall 0x513707 compared
against TYPE_DOOR -- exe compares both against immediates 0x31/0x21,
ours against its mapped .data bytes (asserted 0x31/0x21 both images).

The spell byte m_bSpell (this+0x10, read [esi+0x10] both sides) picks
the arm:

- spell: STR_RES strRes local (CString szText + CSound cSound ctors,
  destroyed before the release), then GetTlkTable().Fetch(m_strRef,
  strRes) and GetTlkTable().SetToken(CRuleTables::CASTSPELL,
  strRes.szText), then pObject->FloatText(39799, 10, 5).  The exe
  INLINES GetTlkTable (receiver lea ecx,[chitin+0x1CAC] into Fetch
  0x7941D0) and SetToken (token-map operator[] 0x7FC1A5 on
  chitin+0x1CC8 feeding CString operator= 0x7FCD57); ours calls both
  out of line.  FloatText 0x4C80E0 is a direct non-virtual call on
  both sides with the GetDeny out-param as receiver.
- clear: pObject->FloatText(m_strRef, 0, 5) (0x5137B4) and nothing
  else.

ReleaseDeny(m_targetId, THREAD_ASYNCH, -1) closes every SUCCESS arm
(0x5137E5); a failed deny returns without it.  No UtilAsserts in this
function.

Shape-clone of c5111F0 (CMessageVisibilityMapMove::Run, 6/6 EQUAL):
same planted STUB_PAGE GetObjectType pocket (vtbl slot +4, identical
address both sides), same game_pad rebase so ours' real getters end at
receiver game+0x372C, same rc bytes read live per image (asserted
literals on the exe), same GetDeny/ReleaseDeny stub specs.

Deltas driven by this function's callees: FloatText is stubbed on BOTH
sides (the compared proof: (39799, 10, 5) spell vs (m_strRef, 0, 5)
clear, receiver = tgt on both) as is Fetch (receiver aligned via ours'
GetTlkTable stub returning the exe's inlined chitin+0x1CAC; strRes
stack address masked -- it differs per frame).  Everything CString/-
CSound-shaped around the strRes local is stubbed on its own side AND
inline_ok -- the exe inlines the CString default ctor (its spell arm
calls CSound's ctor first) and decomposes SetToken into the token-map
operator pair, ours calls all of it out of line -- so the positional
call comparison rides on GetDeny/GetObjectType/Fetch/FloatText/
ReleaseDeny alone while the per-side plumbing records remain in the
--verbose logs as the forwarding proof (c5111F0 precedent).

Not driven: GetDeny returning SUCCESS with a NULL object -- both
sides deref the object vtable before any guard could help.
"""

import struct
from pathlib import Path

# exe-side frozen literals (decompile 0x513680 + callees)
EXE_CHITINB = 0x8CF6DC     # CBaldurChitin* g_pBaldurChitin (exe .data)
EXE_CHITIN_GAME = 0x1C54   # CBaldurChitin::m_pObjectGame (exe)
EXE_ARRAY_OFF = 0x372C     # CInfGame::m_cObjectArray (exe)
EXE_MSG_TARGET = 0x4       # CMessage::m_targetId (exe)
EXE_MSG_STRREF = 0xC       # CMessageFloatText::m_strRef (exe)
EXE_MSG_BSPELL = 0x10      # CMessageFloatText::m_bSpell (exe)
EXE_GETDENY = 0x599C70     # CGameObjectArray::GetDeny (exe)
EXE_RELEASEDENY = 0x59A010  # CGameObjectArray::ReleaseDeny (exe)
EXE_FLOATTEXT = 0x4C80E0   # CGameObject::FloatText (exe, non-virtual)
EXE_FETCH = 0x7941D0       # CTlkTable::Fetch (exe)
EXE_CSOUND_CTOR = 0x7A8BB0  # CSound::CSound() (exe, strRes local)
EXE_CSOUND_DTOR = 0x7A8E20  # CSound::~CSound() (exe)
EXE_CSTRING_DESTRUCT = 0x7FCC1A  # CString release helper (exe)
EXE_TOKEN_AT = 0x7FC1A5    # inlined SetToken: token-map operator[]
EXE_TOKEN_SET = 0x7FCD57   # inlined SetToken: CString operator=
EXE_TLKTAB = 0x1CAC        # CBaldurChitin::m_cTlkTable (inlined getter)

# STUB_PAGE pocket, identical address both sides (planted vtable)
OFF_GT = 0x110             # CGameObject::GetObjectType slot (+4)

CASE = {
    'name': 'CMessageFloatText::Run',
    'short': 'MessageFloatText::Run',
    'exe': 0x513680,
    'ours': ('map', '?Run@CMessageFloatText@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageFloatText',
    'this_size': 0x14,
    'members': ('m_targetId', 'm_strRef', 'm_bSpell'),
    'field_mapped': False,   # offsets read live from the PDB
    'extra': {
        'gd_orig': EXE_GETDENY,
        'gd_ours': ('map',
                    '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@'
                    'I@Z'),
        'rd_orig': EXE_RELEASEDENY,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'ft_orig': EXE_FLOATTEXT,
        'ft_ours': ('map', '?FloatText@CGameObject@@QAEXIHH@Z'),
        'fe_orig': EXE_FETCH,
        'fe_ours': ('map', '?Fetch@CTlkTable@@QAEEIAAUSTR_RES@@@Z'),
        'gt_ours': ('map', '?GetTlkTable@CBaldurChitin@@QAEAAVCTlkTable@@XZ'),
        'st_ours': ('map', '?SetToken@CTlkTable@@QAEXABVCString@@0@Z'),
        'cs_ct_ours': ('map', '??0CString@@QAE@XZ'),
        'cs_dt_ours': ('map', '??1CString@@QAE@XZ'),
        'sn_ct_ours': ('map', '??0CSound@@QAE@XZ'),
        'sn_dt_ours': ('map', '??1CSound@@UAE@XZ'),
        'typ_spr_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
        'typ_dor_ours': ('map', '?TYPE_DOOR@CGameObject@@2EB'),
        'chitinb_orig': EXE_CHITINB,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'rc_suc_orig': 0x85186C,
        'rc_suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'rc_sha_orig': 0x851870,
        'rc_sha_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'rc_den_orig': 0x851871,
        'rc_den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'rc_asy_orig': 0x851873,
        'rc_asy_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    tgt = blk_alloc(0x80)    # denied object: only its vtable slot is read
    vt = blk_alloc(0x20)     # planted vtable: slot +4
    game = blk_alloc(0x10)
    chb = blk_alloc(0x2000)  # hosts the inlined m_cTlkTable receiver too

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # ours-side live offsets; the orig branch uses frozen literals only
    # (pe.path on the orig side is the vanilla exe, which has no PDB)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        msgo = layout.our_offsets(pdb, 'CMessageFloatText')
        msg_tid = msgo['m_targetId'][0]
        msg_ref = msgo['m_strRef'][0]
        msg_spl = msgo['m_bSpell'][0]
        ch_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_pad = EXE_ARRAY_OFF - \
            layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        assert (msg_tid, msg_ref, msg_spl) \
            == (EXE_MSG_TARGET, EXE_MSG_STRREF, EXE_MSG_BSPELL)
        assert m.uc.mem_read(addrs['typ_spr_ours'], 1)[0] == 0x31
        assert m.uc.mem_read(addrs['typ_dor_ours'], 1)[0] == 0x21
    else:
        msg_tid = EXE_MSG_TARGET
        msg_ref = EXE_MSG_STRREF
        msg_spl = EXE_MSG_BSPELL
        ch_game = EXE_CHITIN_GAME
        game_pad = 0
        assert (EXE_MSG_TARGET, EXE_MSG_STRREF, EXE_MSG_BSPELL) \
            == (0x4, 0xC, 0x10)
        assert (EXE_CHITIN_GAME, EXE_ARRAY_OFF) == (0x1C54, 0x372C)

    # message state: the three members Run reads
    m.uc.mem_write(this + msg_tid, pack('<I', inp['tid']))
    m.uc.mem_write(this + msg_ref, pack('<i', inp['strref']))
    m.uc.mem_write(this + msg_spl, pack('<B', inp['bspell']))

    # target object: vtable -> the planted pocket, identical address
    # both sides (c5111F0 pattern)
    m.uc.mem_write(vt + 4, pack('<I', STUB_PAGE + OFF_GT))
    m.uc.mem_write(tgt, pack('<I', vt))

    # chitin -> game chain; ours' real GetObjectGame reads the same
    # 0x1C54 slot the exe inlines, and ours' real GetObjectArray returns
    # its own offset, so the planted pointer is re-based by game_pad to
    # make both sides end at the same receiver game+0x372C (c5109E0)
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chb))
    if side == 'ours':
        m.uc.mem_write(chb + ch_game, pack('<I', game + game_pad))
    else:
        m.uc.mem_write(chb + EXE_CHITIN_GAME, pack('<I', game))

    # rc bytes live out of each image
    rc = {k: m.uc.mem_read(addrs['rc_' + sfx + '_' + side], 1)[0]
          for k, sfx in (('SUCCESS', 'suc'), ('SHARED', 'sha'),
                         ('DENIED', 'den'), ('THREAD_ASYNCH', 'asy'))}
    if side == 'orig':
        assert rc['SUCCESS'] == 0 and rc['SHARED'] == 4 \
            and rc['DENIED'] == 5 and rc['THREAD_ASYNCH'] == 0
    rets = [rc.get(r, r) if isinstance(r, str) else r for r in inp['dq']]
    rets_writes = [[(2, [tgt])] if r == rc['SUCCESS'] else []
                   for r in rets]

    # GetDeny: scripted status wheel; the target lands in the &ppObj
    # slot (stack index 2) on SUCCESS only.  Flag arg masked: ours'
    # `mov cl,[THREAD_ASYNCH]` leaves the upper ecx bytes garbage; the
    # exe's load happens to be clean.  &ppObj masked: a caller stack
    # slot whose address differs per frame.  INFINITE masked: exe
    # pushes -1 with a different encoding trail.  (c5111F0 verbatim.)
    m.add_stub({'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
                'addr': addrs['gd_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, 0, None],
                'rets': rets, 'rets_writes': rets_writes})
    # flag arg masked for symmetry with GetDeny
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny',
                'kind': 'code', 'addr': addrs['rd_' + side],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})
    # CGameObject::FloatText -- the compared proof: spell arm must call
    # (39799, 10, 5), non-spell (m_strRef, 0, 5).  Receiver raw: the
    # GetDeny out-param, which rets_writes plants as `tgt` on both.
    m.add_stub({'name': 'CGameObject::FloatText', 'kind': 'code',
                'addr': addrs['ft_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, None, None],
                'default': {'ret': 0}})
    # CTlkTable::Fetch: receiver raw -- exe inlines GetTlkTable as
    # lea ecx,[chitin+0x1CAC] and ours' out-of-line getter stub below
    # returns the same address; &strRes masked (caller stack slot).
    m.add_stub({'name': 'CTlkTable::Fetch', 'kind': 'code',
                'addr': addrs['fe_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, 0],
                'default': {'ret': 1}})

    # Everything strRes-shaped around the Fetch is compiler plumbing
    # with per-image shapes: the exe INLINES the CString default ctor
    # (its spell arm calls the CSound ctor first) and decomposes
    # SetToken into the token-map operator pair, while ours calls
    # CString ctor/dtor, CSound ctor/dtor, GetTlkTable and SetToken out
    # of line.  All of it is stubbed (so neither image walks real
    # string/mixer code under emulation) and marked inline_ok: the
    # call RECORDS stay in each side's log as the forwarding proof but
    # are excluded from the positional comparison (machine.py drops
    # c[3] when building the compared sequences; the surviving
    # GetDeny/GetObjectType/Fetch/FloatText/ReleaseDeny records align
    # 1:1).  Fetch stays compared -- its receiver token already
    # aligns (ours' GetTlkTable stub returns the exe's inlined
    # chitin+0x1CAC) and both strRef/&strRes args normalize equal.
    if side == 'ours':
        m.add_stub({'name': 'CBaldurChitin::GetTlkTable', 'kind': 'code',
                    'addr': addrs['gt_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': chb + EXE_TLKTAB},
                    'inline_ok': True})
        m.add_stub({'name': 'CTlkTable::SetToken', 'kind': 'code',
                    'addr': addrs['st_ours'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'arg_masks': [None, 0, 0],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['cs_ct_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                    'addr': addrs['cs_dt_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CSound::CSound', 'kind': 'code',
                    'addr': addrs['sn_ct_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CSound::~CSound', 'kind': 'code',
                    'addr': addrs['sn_dt_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': 0}, 'inline_ok': True})
    else:
        m.add_stub({'name': 'CSound::CSound', 'kind': 'code',
                    'addr': EXE_CSOUND_CTOR, 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CSound::~CSound', 'kind': 'code',
                    'addr': EXE_CSOUND_DTOR, 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CString_Destruct', 'kind': 'code',
                    'addr': EXE_CSTRING_DESTRUCT, 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'token operator[]', 'kind': 'code',
                    'addr': EXE_TOKEN_AT, 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'token operator=', 'kind': 'code',
                    'addr': EXE_TOKEN_SET, 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                    'default': {'ret': 0}, 'inline_ok': True})

    # target dispatch through the planted table; receiver raw (tgt).
    # Rets wheel covers the short-circuit second vcall (TYPE_DOOR /
    # neither-type sets make two calls, sprite makes one).
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': STUB_PAGE + OFF_GT, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'rets': [inp['typ'], inp['typ']]})
    return m


W = dict(tid=0x4001, typ=0x31, bspell=0, strref=777, dq=('SUCCESS',))

SETS = {
    # sprite on the first vcall, non-spell: FloatText(m_strRef, 0, 5)
    'sprite-nospell': dict(W),
    # door via the short-circuit second vcall, non-spell
    'door-nospell': dict(W, typ=0x21, strref=888),
    # spell arm: Fetch + SetToken + FloatText(39799, 10, 5)
    'sprite-spell': dict(W, bspell=1, strref=99),
    # deny wheel spins twice (SHARED then DENIED) into the clear arm
    'retry': dict(W, strref=55, dq=('SHARED', 'DENIED', 'SUCCESS')),
    # neither sprite nor door: spell arm NOT taken despite bspell=1 --
    # no Fetch/SetToken/FloatText, ReleaseDeny still runs
    'neither-type': dict(W, typ=0x33, bspell=1, strref=123),
    # deny fails outright: early return, no vcalls/FloatText/ReleaseDeny
    'deny-fail': dict(W, bspell=1, dq=(0x42,)),
}
