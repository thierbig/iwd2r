"""0x5AF510 CInfGame::GetFixedOrderCharacterPortraitNum: a character's place in slot order.

From the listing 0x5af510..0x5af536: the first of the six ids at +0x3816 that
equals the asked one, -1 when none does or the id is -1.
"""
import accessor
import engine_rows
from engine_rows import ids

CASE = engine_rows.case('CInfGame::GetFixedOrderCharacterPortraitNum', 0x5AF510,
                        '?GetFixedOrderCharacterPortraitNum@CInfGame@@QAEFH@Z', ret='u16',
                        fields=engine_rows.portraits(**engine_rows.FIXED), args=[('id', 'val')])
build = accessor.builder(CASE)
SETS = {'id%d' % i: {**ids('slot', 100, 101, 102, 103, 104, 105), 'id': i} for i in (99, 100, 103, 105, -1)}
SETS['twice'] = {**ids('slot', 7, 8, 7), 'id': 7}
SETS['empty-place'] = {**ids('slot', 7), 'id': -1}
