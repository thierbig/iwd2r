"""0x500440 CMessageFamiliarRemoveResRef::Run -- differential emu case.

exe (disasm 0x500440, docs/evidence/500440.md): zero-extends
m_nAlignment [this+0x14] and m_nLevel [this+0x15] (xor before the byte
loads), pushes level, alignment, &m_resRef (this+0xC, pushed last =
first stack arg), inlines GetObjectGame as [baldur+0x1C54] (global
0x8CF6DC) and thiscalls CInfGame::RemoveFamiliarResRef 0x5AF700
(receiver = game, 3 stack args, ret 0x500460).  Ours
(src/CMessage.cpp:25398) same call through real accessors
(g_pBaldurChitin -> GetObjectGame -> RemoveFamiliarResRef
('map','?RemoveFamiliarResRef@CInfGame@@QAEXABVCResRef@@EE@Z')).

Fixture (clone of c500170's baldur chain, reduced to one checked call):
- fake baldur blob; g_pBaldurChitin cell planted per side (exe literal
  0x8CF6DC / ours map global); game pointer at baldur+0x1C54 both
  sides; ours GetObjectGame accessor stubbed inline_ok -> same blob
  (exe inlines the chain).
- CInfGame::RemoveFamiliarResRef stubbed BOTH sides as the only
  checked observable: receiver + (CResRef& this+0xC, alignment BYTE,
  level BYTE); BYTE params masked 0xFF (declared width -- exe
  zero-extends via xor, ours may push wider).
- this message fields planted (m_resRef bytes, alignment, level) with
  the rest 0x5A garbage; ours layout asserts 0xC / 0x14 / 0x15.
- sets cover value extremes on the two BYTE fields and the resref.
"""
import struct
from pathlib import Path

EXE_RUN = 0x500440
EXE_G_BALDUR = 0x8CF6DC
EXE_CH_GAME = 0x1C54          # CBaldurChitin::m_pObjectGame (inlined)
EXE_REMFAMRESREF = 0x5AF700

CASE = {
    'name': 'CMessageFamiliarRemoveResRef::Run',
    'short': 'msg famremresref run',
    'exe': EXE_RUN,
    'ours': ('map', '?Run@CMessageFamiliarRemoveResRef@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageFamiliarRemoveResRef',
    'this_size': 0x18,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'baldur_orig': EXE_G_BALDUR,
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getobj_ours': ('map',
                        '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'remfam_orig': EXE_REMFAMRESREF,
        'remfam_ours': ('map',
                        '?RemoveFamiliarResRef@CInfGame@@QAEXABVCResRef@@EE@Z'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
}

SETS = {
    'ok':  dict(resref=b'ARMS001\x00', al=7, lvl=2),
    'ff':  dict(resref=b'\xff' * 8, al=0xFF, lvl=0xFF),
    'zero': dict(resref=b'\x00' * 8, al=0, lvl=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    o = side == 'orig'
    this = blk_alloc(0x18)      # CMessageFamiliarRemoveResRef
    baldur = blk_alloc(0x1C90)
    game = blk_alloc(0x40)      # fake CInfGame (only an argument here)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])             # Run() takes no stack args

    m.uc.mem_write(this + 0, b'\xde\xad\xde\xad' * 6)
    m.uc.mem_write(this + 0xC, inp['resref'])
    m.uc.mem_write(this + 0x14, bytes([inp['al'], inp['lvl']]))
    m.uc.mem_write(addrs['baldur_' + ('orig' if o else 'ours')],
                   struct.pack('<I', baldur))
    m.uc.mem_write(baldur + EXE_CH_GAME, struct.pack('<I', game))

    if not o:
        # ours-side only: the vanilla exe has no .pdb to read
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        rr = layout.our_offsets(pdb, 'CMessageFamiliarRemoveResRef')
        assert rr['m_resRef'][0] == 0xC, ('m_resRef moved', rr['m_resRef'][0])
        assert rr['m_nAlignment'][0] == 0x14, 'm_nAlignment moved'
        assert rr['m_nLevel'][0] == 0x15, 'm_nLevel moved'

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    w = 'orig' if o else 'ours'
    # the one semantic observable: receiver + (resref ptr, alignment,
    # level) -- BYTE params masked at declared width
    stub('CInfGame::RemoveFamiliarResRef', addrs['remfam_' + w],
         'thiscall', 3, 12, arg_masks=[None, None, 0xFF, 0xFF],
         default={'ret': 0})
    if not o:
        # exe inlines [baldur+0x1C54]; ours uses the real accessor
        stub('CBaldurChitin::GetObjectGame', addrs['getobj_ours'],
             'thiscall', 0, 0, arg_masks=[None], inline_ok=True,
             default={'ret': game})
        stub('@__security_check_cookie@4', addrs['secchk_ours'],
             'cdecl', 0, 0, default={'ret': this}, inline_ok=True)
    return m
