"""0x4536E0 CMessageStoreMarkup::GetCommType(this) -- BROADCAST_FORCED_OTHERS.

Evidence docs/evidence/4536E0.md: the exe folds every BROADCAST_FORCED_
OTHERS GetCommType into one body (`mov ax,ds:0x848210; ret`, objdump
0x4536e0: 66 a1 10 82 84 00 / c3); the SHORT table at 0x848208 reads
[1, 2, 3, 4, 5, 0xFFFF], so 0x848210 holds 5 = CMessage::
BROADCAST_FORCED_OTHERS.  CMessageStoreMarkup (Task 83f's broadcast,
0x5C9C90) points its vtable slot there like the other 15 // 0x4536E0
copies in src/CMessage.cpp.  Fixed this batch: the StoreMarkup copy
returned BROADCAST_FORCED (4) -- every sibling returned 5 and the exe
byte at 0x848210 is 5.  returns 'u16' pins the SHORT; one set.

One set per message class whose vtable holds this body (slot 1), run through
both vtables (world.overrider): how a message is delivered is a property of the
class, and the delivery constant is all this body says.
"""
import world

CASE = world.case(0x4536E0, 7, 'CMessageStoreMarkup', 'CMessageStoreMarkup::GetCommType', slot=0x4)

CLASSES = """
    CMessageSetAreaType CMessageSetAreaRestEncounter CMessageChangeStat
    CMessage112 CMessageSetDrawPoly CMessageStoreRemoveItem CMessagePlaySoundRef
    CMessageEnterStoreMode CMessageEscapeArea CMessageStopEscapeArea CMessageExitDialogMode
    CMessageExitStoreMode CMessageFamiliarRemoveResRef CMessageReputationChange
    CMessageStoreAddItem CMessageChapterDone CMessage117
""".split()

SETS = {cls: {'seed': 0, 'cls': cls} for cls in CLASSES}
SETS['CMessageStoreMarkup'] = {'seed': 0}      # its constructor is inlined, so its vtable has no label


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
