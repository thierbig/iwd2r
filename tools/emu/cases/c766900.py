"""0x766900 CMarker::AsynchronousUpdate(CGameSprite*) -> void,
differential emu.

Vanilla (0x766900-0x766E35, ret 4): head reads m_nEnemyAlly [edi+0x3dfe]
0x766912 and decrements m_nRecticleForceRender/Target bytes [esi+4]/[esi+5]
0x766908-0x76692c (jbe-guarded).  Dialog-viewport block 0x766954-0x7669cd
(mode 386/1282 gate [objgame+0x43e2]; IAT call [0x8474d8], GetViewPosition
0x5cecb0, vtable GetPos [edx+0x1c]) is NOT covered: every set plants
m_mode=0 so the gate is false on both sides (needs IAT + fake-vtable
stubs for pure view math with no observable marker effect).  Talking
block 0x766bc6+: m_rgbColor=0xffffff, m_bTalking [esi+0x22]=1, Orderable
0x728460 compared (the flip witness), then portraits -- exe passes 2 args
to GetCharacterPortraitNum 0x5af4e0 / 1 to UpdatePortrait 0x5af360 while
ours declares 1/2 (pre-existing CInfGame.h arity quirk, Task 192
precedent), so both portrait stubs are inline_ok and dropped from the
compared call sequence.  Tail 0x766c06: talkingCounter<=0 ->
m_talkingRenderCount byte [esi+0x712e]-- plus the portrait pair.
Flash block 0x766c43: id==m_iPicked/m_iPickedTarget ([area+0x246]/[+0x24a])
-> rem = nAUCounter [g_pBaldurChitin+0x190e] % 20 (0x766cf1 div 0x14),
four sub-branches (<5, <10, <15, else) with 0xcccccccd magic /5, compose
R|G<<8|B<<16 at 0x766e16.

Color decision tree findings (all confirmed against the exe before the
fix, src/CMarker.cpp):
1. controlled-path netid test: exe 0x766ac0-0x766ac9
   `mov ecx,[eax+0x104c]; cmp ecx,[edi+0x62]; sete al; test al,al;
   je 0x766b18` -- ids EQUAL -> controlled PC_COLOR 0x8000 (+gamma),
   ids DIFFER -> PC_NONECONTROLED_COLOR 0xc66473.  Ours had `!=`
   (inverted) at the <=GOODCUTOFF site and the ARENAPC site.
2. <=GOODCUTOFF morale-fail: exe 0x7669ff/0x766a09/0x766a17/0x766a23/
   0x766a2c all jump 0x766a55 `mov dword ptr [esi+6],0xffff` (with no
   gamma pass); ours had no else in that branch and kept the previous
   color.  The arena/neutral/enemy branches' fail writes exist in ours.
3. berserk clause: exe `test al,2; je skip; test [edi+0x722e]; jne fail`
   = fail iff BERSERK && berserkActive; ours' `(gstate & BERSERK)==0 ||
   !m_berserkActive` pass-condition complements to the same thing (no
   finding; sets pc-berserk/pc-berserk-inactive pin it).  Enemy flag
   gate: exe 0x766b6a `test ah,0x80; jne 0x766a55` = flagged -> fail
   color, matching ours `(m_flags & 0x8000) == 0` conjunction.
Gamma: exe 0x766ae1-0x766b0d [chitin+0x3c4]->[+4]->[vid+0xa9] byte,
G-7*gamma, B=0 -- only the controlled PC path passes through it.

Ours (map ?AsynchronousUpdate@CMarker@@QAEXPAVCGameSprite@@@Z): same
shape.  Ours-only inline_ok stubs mirror exe inline reads (GetId/GetArea/
GetBaseStats/GetDerivedStats/GetObjectGame/GetGameSave/GetCurrentVideoMode/
GetServiceProvider); ret values equal what the exe inlines so the ours
call sequence reduces to the exe's.  One shared chitin block serves both
g_pChitin and g_pBaldurChitin (exe 0x8cf6d8/0x8cf6dc read the same
singleton).  m_rgbColor seeded 0x11223344 so any path that should write
but doesn't shows the seed in final_state.  38 sets: controlled/gamma,
selected, unselectable, netid-differ/equal (pre-fix DIFF pair), arena
selected/unselectable/netid/morale/panic/sp179/berserk/animalrage,
morale/panic/sp179/animalrage/berserk x2 in the PC branch, neutral
(+panic/morale/sp179/berserk), enemy (+flagged/morale/panic/sp179/
berserk), talking orderable/not (Orderable ret flip), tail decrement,
flash rem 3/7/13/17 (one per sub-branch).  The 10 morale/panic/sp179/
berserk arm additions (sweep: every fail check in the arena/enemy/
neutral arms funnels to the same 0x766a55; before this only one check
per arm fired — a wrong member in ours' per-arm || chain was invisible).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CMarker::AsynchronousUpdate',
    'short': 'CMarker::AsynchronousUpdate(CGameSprite*) -> void',
    'exe': 0x766900,
    'ours': ('map', '?AsynchronousUpdate@CMarker@@QAEXPAVCGameSprite@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CMarker',
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'extra': {
        'ord': 0x728460,
        'ord_ours': ('map', '?Orderable@CGameSprite@@QAEHH@Z'),
        'gcpn': 0x5AF4E0,
        'gcpn_ours': ('map', '?GetCharacterPortraitNum@CInfGame@@QAEFH@Z'),
        'up': 0x5AF360,
        'up_ours': ('map', '?UpdatePortrait@CInfGame@@QAEXFI@Z'),
        'gbs_ours': ('map',
                     '?GetBaseStats@CGameSprite@@QAEPAVCCreatureFileHeader@@XZ'),
        'gds_ours': ('map',
                     '?GetDerivedStats@CGameSprite@@QAEPAVCDerivedStats@@XZ'),
        'gid_ours': ('map', '?GetId@CGameObject@@QAEHXZ'),
        'garea_ours': ('map', '?GetArea@CGameObject@@QAEPAVCGameArea@@XZ'),
        'gog_ours': ('map',
                     '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'ggs_ours': ('map', '?GetGameSave@CInfGame@@QAEPAVCGameSave@@XZ'),
        'gvm_ours': ('map',
                     '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
        'gsp_ours': ('map', '?GetServiceProvider@CNetwork@@QAEHXZ'),
        'gbc': 0x8CF6DC,
        'gbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gch': 0x8CF6D8,
        'gch_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'void',
}


def _s(**kw):
    d = dict(ea=1, gamma=0, provider=0, local=0x555, remote=0x555,
             unsel=0, selected=0, morale=0, gstate=0, berserk=0,
             sp179=0, animal=0, flags=0, talkCnt=0, talkRender=0,
             orderable=1, au=3, picked=0xDEAD, pickedTarget=0xBEEF,
             mode=0, spriteId=0x1234, portraitNum=0)
    d.update(kw)
    return d


SETS = {
    'controlled':       _s(gamma=3),
    'selected':         _s(selected=1),
    'unselectable':     _s(provider=7, unsel=5),
    'netids-differ':    _s(provider=7, remote=0x222, gamma=2),
    'netids-equal':     _s(provider=7, gamma=2),
    'pc-morale':        _s(morale=1),
    'pc-panic':         _s(gstate=4),
    'pc-sp179':         _s(sp179=1),
    'pc-animalrage':    _s(animal=1),
    'pc-berserk':       _s(gstate=2, berserk=1),
    'pc-berserk-inact': _s(gstate=2, berserk=0),
    'neutral':          _s(ea=100),
    'neutral-panic':    _s(ea=100, gstate=4),
    'neutral-morale':   _s(ea=100, morale=1),
    'neutral-sp179':    _s(ea=100, sp179=1),
    'neutral-berserk':  _s(ea=100, gstate=2, berserk=1),
    'enemy':            _s(ea=200),
    'enemy-flagged':    _s(ea=200, flags=0x8000),
    'enemy-morale':     _s(ea=200, morale=1),
    'enemy-panic':      _s(ea=200, gstate=4),
    'enemy-sp179':      _s(ea=200, sp179=1),
    'enemy-berserk':    _s(ea=200, gstate=2, berserk=1),
    'arenapc':          _s(ea=253),
    'arenapc-selected': _s(ea=253, selected=1),
    'arenapc-morale':   _s(ea=253, morale=1),
    'arenapc-unselect': _s(ea=253, provider=7, unsel=5),
    'arenapc-netdiff':  _s(ea=253, provider=7, remote=0x222, gamma=2),
    'arenapc-animal':   _s(ea=253, animal=1),
    'arenapc-panic':    _s(ea=253, gstate=4),
    'arenapc-sp179':    _s(ea=253, sp179=1),
    'arenapc-berserk':  _s(ea=253, gstate=2, berserk=1),
    'talking':          _s(ea=200, talkCnt=1, orderable=1),
    'talk-not-order':   _s(ea=200, talkCnt=1, orderable=0),
    'talkrender-dec':   _s(talkCnt=0, talkRender=3),
    'flash3':           _s(pickedTarget=0x1234, au=3),
    'flash7':           _s(pickedTarget=0x1234, au=7),
    'flash13':          _s(pickedTarget=0x1234, au=13),
    'flash17':          _s(pickedTarget=0x1234, au=17),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import layout

    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # only `this` (color/talking writes) and the sprite block
    # (m_talkingRenderCount--) get runtime writes; everything below is
    # input-only and overflows the 32KB blk budget, so map it as an aux
    # region instead (planted bytes are invisible to final_state anyway)
    this = blk_alloc(CASE['this_size'])
    spr = blk_alloc(0x7400)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pSprite', spr, 0x7400, 'ref')])

    S = side == 'orig'

    AUX = 0x30000000
    m.uc.mem_map(AUX, 0x10000)
    area = AUX
    game = AUX + 0x1000
    chit = AUX + 0x6000
    engine = AUX + 0x8000
    vid = AUX + 0x9000

    if not S:
        pdb = Path(pe.path).with_suffix('.pdb')
        cs_off = layout.our_offsets(pdb, 'CGameSprite')
        bs = spr + cs_off['m_baseStats'][0]
        ds = spr + cs_off['m_derivedStats'][0]
        gsave = game + layout.our_offsets(pdb, 'CInfGame')['m_gameSave'][0]

    # CMarker receiver (exe: [esi+4]/[esi+5] dec 0x76691e/0x76692a,
    # [esi+6] m_rgbColor, [esi+0x22] m_bTalking 0x766bd8)
    m.uc.mem_write(this + 0x04, pack('<B', 5))
    m.uc.mem_write(this + 0x05, pack('<B', 7))
    m.uc.mem_write(this + 0x06, pack('<I', 0x11223344))
    m.uc.mem_write(this + 0x22, pack('<B', 0))

    # sprite plants at exe offsets (all verified against ours PDB)
    m.uc.mem_write(spr + 0x12, pack('<I', area))
    m.uc.mem_write(spr + 0x5C, pack('<i', inp['spriteId']))
    m.uc.mem_write(spr + 0x62, pack('<i', inp['remote']))
    m.uc.mem_write(spr + 0x3DFE, pack('<B', inp['ea']))
    m.uc.mem_write(spr + 0x5AC, pack('<I', inp['flags']))
    m.uc.mem_write(spr + 0x920, pack('<I', inp['gstate']))
    m.uc.mem_write(spr + 0xA10, pack('<B', 0x80 if inp['animal'] else 0))
    m.uc.mem_write(spr + 0xA20, pack('<I',
                                     0x80000 if inp['sp179'] else 0))
    m.uc.mem_write(spr + 0x50B2, pack('<I', inp['selected']))
    m.uc.mem_write(spr + 0x7114, pack('<I', inp['morale']))
    m.uc.mem_write(spr + 0x712A, pack('<I', inp['talkCnt']))
    m.uc.mem_write(spr + 0x712E, pack('<B', inp['talkRender']))
    m.uc.mem_write(spr + 0x722E, pack('<I', inp['berserk']))
    m.uc.mem_write(spr + 0x724E, pack('<I', inp['unsel']))

    # area / game / chitin / video chain
    m.uc.mem_write(area + 0x246, pack('<i', inp['picked']))
    m.uc.mem_write(area + 0x24A, pack('<i', inp['pickedTarget']))
    m.uc.mem_write(game + 0x43E2, pack('<I', inp['mode']))
    m.uc.mem_write(chit + 0x1C54, pack('<I', game))
    m.uc.mem_write(chit + 0x190E, pack('<i', inp['au']))
    m.uc.mem_write(chit + 0x96E, pack('<I', inp['provider']))
    m.uc.mem_write(chit + 0x104C, pack('<i', inp['local']))
    m.uc.mem_write(chit + 0x3C4, pack('<I', engine))
    m.uc.mem_write(engine + 4, pack('<I', vid))
    m.uc.mem_write(vid + 0xA9, pack('<B', inp['gamma']))

    m.uc.mem_write(addrs['gbc' if S else 'gbc_ours'], pack('<I', chit))
    m.uc.mem_write(addrs['gch' if S else 'gch_ours'], pack('<I', chit))

    # Orderable: the compared flip witness (exe 0x7bc6 `push 0;
    # call 0x728460` vs ours Orderable(FALSE))
    m.add_stub({'name': 'CGameSprite::Orderable', 'kind': 'code',
                'addr': addrs['ord' if S else 'ord_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None],
                'default': {'ret': inp['orderable']}})
    # portraits: exe 2/1 args vs ours 1/2 (pre-existing arity quirk)
    # -> inline_ok on both sides, dropped from the compared calls
    m.add_stub({'name': 'CInfGame::GetCharacterPortraitNum',
                'kind': 'code',
                'addr': addrs['gcpn' if S else 'gcpn_ours'],
                'conv': 'thiscall', 'nargs': 2 if S else 1,
                'pop': 8 if S else 4, 'arg_masks': [0, None],
                'inline_ok': True,
                'default': {'ret': inp['portraitNum']}})
    m.add_stub({'name': 'CInfGame::UpdatePortrait', 'kind': 'code',
                'addr': addrs['up' if S else 'up_ours'],
                'conv': 'thiscall', 'nargs': 1 if S else 2,
                'pop': 4 if S else 8, 'arg_masks': [0, None, None],
                'inline_ok': True, 'default': {'ret': 0}})
    if not S:
        # ours-only inline-read mirrors: exe inlines these (direct
        # [edi+..] / global derefs); rets equal the exe's inline values
        m.add_stub({'name': 'CGameObject::GetId', 'kind': 'code',
                    'addr': addrs['gid_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True,
                    'default': {'ret': inp['spriteId']}})
        m.add_stub({'name': 'CGameObject::GetArea', 'kind': 'code',
                    'addr': addrs['garea_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': area}})
        m.add_stub({'name': 'CGameSprite::GetBaseStats', 'kind': 'code',
                    'addr': addrs['gbs_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': bs}})
        m.add_stub({'name': 'CGameSprite::GetDerivedStats',
                    'kind': 'code', 'addr': addrs['gds_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0], 'inline_ok': True,
                    'default': {'ret': ds}})
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame',
                    'kind': 'code', 'addr': addrs['gog_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0], 'inline_ok': True,
                    'default': {'ret': game}})
        m.add_stub({'name': 'CInfGame::GetGameSave', 'kind': 'code',
                    'addr': addrs['ggs_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': gsave}})
        m.add_stub({'name': 'CChitin::GetCurrentVideoMode',
                    'kind': 'code', 'addr': addrs['gvm_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0], 'inline_ok': True,
                    'default': {'ret': vid}})
        m.add_stub({'name': 'CNetwork::GetServiceProvider',
                    'kind': 'code', 'addr': addrs['gsp_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0], 'inline_ok': True,
                    'default': {'ret': inp['provider']}})

    return m
