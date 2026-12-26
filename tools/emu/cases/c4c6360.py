"""0x4C6360 CGameJournal::AddEntry(STRREF strText, WORD nType) -- wrapper.

exe decode (0x4C6360-0x4C63AE, /tmp/t116/4C6360.txt): thiscall, 2 stack
args, `ret 8`.  ecx=[0x8CF6DC] g_pBaldurChitin -> [baldur+0x1C54]
m_pObjectGame -> call 0x428620 CInfGame::GetCurrentChapter (stubbed both
sides -- the real one walks GetVariables()->FindKey with a CString temp,
nothing this wrapper needs).  Clamp: >=6 -> 6, <0 -> 0 (ours
max(min(n, NUM_CHAPTERS-1), 0), NUM_CHAPTERS==7).  Then the time dword:
exe loads it INLINE from [game+0x1B78]; ours goes through the real
out-of-line GetWorldTimer() 0x4531?? -> &m_worldTime (CTimerWorld member
of CInfGame) then loads m_gameTime -- both offsets resolved LIVE
(layout.our_offsets), never literals.  Tail-call 0x4C63B0 full
AddEntry(strText, nChapter, nTime, nType) stubbed both sides: the stub
record stream IS the pin for the clamp + the 4-arg marshal (exe push
order nType,time,chapter,strText rebuilt to (strText,chapter,time,
nType) at the callee -- ours' compiler does the same reshuffle).
default ret=inp['fullret'] exercises BOOL propagation to the wrapper's
own return.

Sets: chapter in {3, -5, 9, 6, 0} x full-ret {1, 0}.
"""

import struct
from pathlib import Path

EXE_ADD_FULL = 0x4C63B0        # CGameJournal::AddEntry full overload
EXE_GETCHAP = 0x428620         # CInfGame::GetCurrentChapter (heavy, stubbed)
EXE_G_BALDUR = 0x8CF6DC
EXE_CH_GAME = 0x1C54           # CBaldurChitin::m_pObjectGame (exe inline read)
EXE_TIME = 0x1B78              # exe: the gameTime dword, read inline
TIME = 0x44332211

CASE = {
    'name': 'CGameJournal::AddEntry',
    'short': 'CGameJournal::AddEntry',
    'exe': 0x4C6360,
    'ours': ('map', '?AddEntry@CGameJournal@@QAEHIG@Z'),   # (STRREF, WORD)
    'convention': 'thiscall',
    'this_class': 'CGameJournal',
    'this_size': 0x18,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'baldur_orig': EXE_G_BALDUR,
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getobj_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'getchap_orig': EXE_GETCHAP,
        'getchap_ours': ('map', '?GetCurrentChapter@CInfGame@@QAEHXZ'),
        'addfull_orig': EXE_ADD_FULL,
        'addfull_ours': ('map', '?AddEntry@CGameJournal@@QAEHIHHG@Z'),
    },
}

SETS = {
    'chap3':     dict(chapter=3, fullret=1),
    'chap-neg':  dict(chapter=-5, fullret=1),
    'chap-big':  dict(chapter=9, fullret=0),
    'chap6':     dict(chapter=6, fullret=1),
    'chap0':     dict(chapter=0, fullret=1),
}

STRTEXT = 0x1337
NTYPE = 7


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    baldur = blk_alloc(0x1C58)
    game = blk_alloc(0x2000)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('strText', blk_alloc(4), 4, 'val'),
                 ('nType', blk_alloc(4), 4, 'val')])
    m.set_arg('strText', 0, struct.pack('<I', STRTEXT))
    m.set_arg('nType', 0, struct.pack('<I', NTYPE))

    o = 'orig' if side == 'orig' else 'ours'
    m.uc.mem_write(addrs['baldur_' + o], struct.pack('<I', baldur))
    if side == 'orig':
        # exe reads [baldur+0x1C54] inline, twice
        m.uc.mem_write(baldur + EXE_CH_GAME, struct.pack('<I', game))
        m.uc.mem_write(game + EXE_TIME, struct.pack('<I', TIME))
    else:
        # ours: g_pBaldurChitin->GetObjectGame() is a real out-of-line call
        # (stubbed, c42dcf0 precedent); the time dword lives at
        # m_worldTime.m_gameTime inside CInfGame -- both offsets LIVE
        import layout
        ig = layout.our_offsets(ctx['pdb'], 'CInfGame')
        off_wt = ig['m_worldTime'][0]
        off_gt = layout.our_offsets(ctx['pdb'], 'CTimerWorld')['m_gameTime'][0]
        m.uc.mem_write(game + off_wt + off_gt, struct.pack('<I', TIME))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # recorded on both sides -- these ARE the semantic observables
    stub('CInfGame::GetCurrentChapter', addrs['getchap_' + o], 'thiscall',
         0, 0, default={'ret': 0}, rets=[inp['chapter']])
    stub('CGameJournal::AddEntry(full)', addrs['addfull_' + o], 'thiscall',
         4, 16, default={'ret': inp['fullret']})

    if side == 'ours':
        stub('CBaldurChitin::GetObjectGame', addrs['getobj_ours'], 'thiscall',
             0, 0, inline_ok=True, default={'ret': game})
        # ours' real GetWorldTimer() runs for real: `return &m_worldTime;`
    return m
