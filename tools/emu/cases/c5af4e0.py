"""0x5AF4E0 CInfGame::GetCharacterPortraitNum: a character's place in marching order.

From the listing 0x5af4e0..0x5af506: the first of the six ids at +0x382e that
equals the asked one, -1 when none does or the id is -1.
"""
import accessor
import engine_rows
from engine_rows import ids

CASE = engine_rows.case('CInfGame::GetCharacterPortraitNum', 0x5AF4E0,
                        '?GetCharacterPortraitNum@CInfGame@@QAEFH@Z', ret='u16',
                        fields=engine_rows.portraits(), args=[('id', 'val')])
build = accessor.builder(CASE)
SETS = {'id%d' % i: {**ids('portrait', 100, 101, 102, 103, 104, 105), 'id': i} for i in (99, 100, 103, 105, -1)}
SETS['twice'] = {**ids('portrait', 7, 8, 7), 'id': 7}
SETS['empty-place'] = {**ids('portrait', 7), 'id': -1}
