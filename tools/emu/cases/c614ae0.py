"""0x614AE0 CScreenCreateChar::ExportCharacter, in a made-up world (tools/emu/world.py).

11 sets: 6 found by the search in that module, 5 steered by the
disassembly (GetName#0.ret pins the CString the sprite's name
reference points at).  They reach 58 of the 64 basic blocks of the
original.
The 6 still missed are all dead in the original too:
- 0x614B28/0x614B48/0x614B71/0x614D99: the `add esp,0x10` after each
  UtilAssert call, unreachable because UtilAssert is modeled noreturn;
- 0x614D79: `jge` for esi >= 100, which the inner guard at 0x614D2E
  caps at 99, so the jump target is never taken;
- 0x614D83: the tail assert on m_pCharacters, which the 0x204E assert
  at 0x614B5C has already forced nonzero.
"""
import world

CASE = world.case(0x614AE0, 797, 'CScreenCreateChar', 'CScreenCreateChar::ExportCharacter')

SETS = {
    'draw-0': {'seed': 177, 'set': {'this.m_pCharacters': 0}},
    'draw-1': {'seed': 267, 'set': {'this.m_pCharacters': 0}},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 267, 'set': {'this.m_pCharacters': 0, 'GetImportCharacters#0.ret': 0}},
    'draw-4': {'seed': 0, 'set': {'this.m_pCharacters': 0, 'IsNameOnExportList#3.ret': 1}},
    'draw-5': {'seed': 0, 'set': {
        'this.m_pCharacters': 0,
        'IsNameOnExportList#3.ret': 1,
        'GetImportCharacters#0.ret.0x0': 3,
    }},
    # steered: game NULL fires the 0x2046 assert at 0x614B13
    'gamenull': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0}},
    # steered: m_pCharacters nonzero at entry fires the 0x204C assert at 0x614B33
    'charsset': {'seed': 0, 'set': {'this.m_pCharacters': 1}},
    # steered: '.' in the name hits CString::Find >= 0 -> SetAt '_' at 0x614BD2
    'dot-name': {'seed': 0, 'set': {'this.m_pCharacters': 0, 'GetName#0.ret': b'A.B'}},
    # steered: a reserved device name gets '_' appended at 0x614C28
    'con-name': {'seed': 0, 'set': {'this.m_pCharacters': 0, 'GetName#0.ret': b'con'}},
    # steered: a name longer than 8 chars is truncated with Left(8) at 0x614C42..0x614C6F
    'long-name': {'seed': 0, 'set': {'this.m_pCharacters': 0, 'GetName#0.ret': b'ABCDEFGHIJKLMNOP'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
