// The object-control message family (rows 3-10 of #121) and the
// CGameRemoteObjectArray helpers it drives. The array helpers are tested
// directly here because the receive handlers reach them through
// ChangeControl/MarshalControlChanges, and those paths are what the handlers'
// tests below lean on.
#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "CBaldurChitin.h"
#include "CChitin.h"
#include "CGameObject.h"
#include "CGameRemoteObjectArray.h"
#include "CInfGame.h"
#include "CMessage.h"
#include "CNetwork.h"

#include <cstddef>
#include <cstring>
#include <memory>

extern CChitin* g_pChitin;

namespace {

// CNetwork::SPEC_MSG_HEADER_LENGTH is a runtime constant; mirror its verified
// value (src/CNetwork.cpp) so the packet arrays have a real bound.
constexpr DWORD HEADER_LENGTH = 3;
constexpr DWORD PAIR_SIZE = sizeof(PLAYER_ID) + sizeof(LONG);

class TestChitin : public CChitin {
public:
    void MessageThreadMain(void*) override { }
    void RSThreadMain(void*) override { }
    void MainAIThread(void*) override { }
    void MusicThreadMain(void*) override { }
};

class ChitinScope {
public:
    ChitinScope()
        : m_previous(g_pChitin)
    {
        g_pChitin = &m_chitin;
    }
    ~ChitinScope() { g_pChitin = m_previous; }

    ChitinScope(const ChitinScope&) = delete;
    ChitinScope& operator=(const ChitinScope&) = delete;

private:
    CChitin* m_previous;
    TestChitin m_chitin;
};

// A zeroed CBaldurChitin/CInfGame with only the two arrays the messages touch
// constructed (tests/test_network.cpp's ObjectControlSuggestion fixture).
class GameScope {
public:
    GameScope()
        : m_previous(g_pBaldurChitin)
    {
        m_baldur.reset(new unsigned char[sizeof(CBaldurChitin)]());
        m_game.reset(new unsigned char[sizeof(CInfGame)]());
        g_pBaldurChitin = reinterpret_cast<CBaldurChitin*>(m_baldur.get());
        g_pBaldurChitin->m_pObjectGame = reinterpret_cast<CInfGame*>(m_game.get());
        new (&Game()->m_cObjectArray) CGameObjectArray(10, 10);
        new (&Game()->m_cRemoteObjectArray) CGameRemoteObjectArray(10);
    }

    ~GameScope()
    {
        Game()->m_cObjectArray.~CGameObjectArray();
        Game()->m_cRemoteObjectArray.~CGameRemoteObjectArray();
        g_pBaldurChitin = m_previous;
    }

    GameScope(const GameScope&) = delete;
    GameScope& operator=(const GameScope&) = delete;

    CInfGame* Game() const { return g_pBaldurChitin->GetObjectGame(); }

private:
    CBaldurChitin* m_previous;
    std::unique_ptr<unsigned char[]> m_baldur;
    std::unique_ptr<unsigned char[]> m_game;
};

// Places an object at array index 1. GetShare/GetDeny only check
// m_nMaxArrayIndex, m_nNextObjectId and the entry's m_objectId, so no
// CGameObjectArray::Add (which would touch the remote array and the sprite AI
// type) is needed. The array's destructor owns the object.
constexpr LONG OBJECT_ID = 0x00010001;

LONG PutObject(CInfGame* pGame, CGameObject* pObject)
{
    CGameObjectArray* pArray = pGame->GetObjectArray();
    const SHORT arrayIndex = static_cast<SHORT>((OBJECT_ID >> 16) & 0x7FFF);
    pArray->m_pArray[arrayIndex].m_objectId = static_cast<SHORT>(OBJECT_ID);
    pArray->m_pArray[arrayIndex].m_objectPtr = pObject;
    pArray->m_nMaxArrayIndex = arrayIndex;
    pArray->m_nNextObjectId = static_cast<SHORT>(OBJECT_ID) + 1;
    return OBJECT_ID;
}

// CGameRemoteObjectArray::Add leaves an empty bucket null (its else branch
// stores NULL), so insert the entry ourselves into the array's public bucket.
// The array's destructor owns and deletes it.
void AddRemote(CInfGame* pGame, PLAYER_ID remotePlayerID, LONG remoteObjectID, LONG localObjectID)
{
    const SHORT arrayIndex = static_cast<SHORT>((remoteObjectID >> 16) & 0x7FFF);
    CGameRemoteObjectListEntry* pEntry = new CGameRemoteObjectListEntry();
    pEntry->remotePlayerID = remotePlayerID;
    pEntry->remoteObjectID = remoteObjectID;
    pEntry->localObjectID = localObjectID;
    pEntry->pNext = pGame->m_cRemoteObjectArray.m_pArray[arrayIndex];
    pGame->m_cRemoteObjectArray.m_pArray[arrayIndex] = pEntry;
}

// tests/test_network.cpp's connected-provider setup: player location 0 is the
// session host, so OnObjectControl accepts nMsgFrom 0, and a send lands in
// CNetwork::STATIC_MESSAGE_BUFFER.
class SessionScope {
public:
    explicit SessionScope(BOOLEAN bHost)
        : m_network(g_pChitin->cNetwork)
    {
        m_network.m_nServiceProvider = CNetwork::SERV_PROV_TCP_IP;
        m_network.m_bConnectionEstablished = TRUE;
        m_network.m_bIsHost = bHost;
        m_network.m_idLocalPlayer = 1;
        m_network.m_nHostPlayer = 0;
        m_network.m_psPlayerName[0] = "remote";
        m_network.m_pPlayerID[0] = 2;
        m_network.m_pbPlayerVisible[0] = TRUE;
        std::memset(CNetwork::STATIC_MESSAGE_BUFFER, 0xCD, STATIC_MESSAGE_SIZE);
    }

    ~SessionScope()
    {
        m_network.m_bConnectionEstablished = FALSE;
        m_network.m_bIsHost = FALSE;
        m_network.m_nHostPlayer = -1;
        m_network.m_nServiceProvider = CNetwork::SERV_PROV_NULL;
    }

    SessionScope(const SessionScope&) = delete;
    SessionScope& operator=(const SessionScope&) = delete;

    CNetwork& Network() { return m_network; }

private:
    CNetwork& m_network;
};

void WritePair(BYTE* at, PLAYER_ID remotePlayerID, LONG remoteObjectID)
{
    std::memcpy(at, &remotePlayerID, sizeof(remotePlayerID));
    std::memcpy(at + sizeof(remotePlayerID), &remoteObjectID, sizeof(remoteObjectID));
}

} // namespace

TEST_CASE("remote object array: Add stores an entry in an empty bucket", "[msg][network]")
{
    ChitinScope chitin;
    GameScope game;
    CGameRemoteObjectArray* pRemote = game.Game()->GetRemoteObjectArray();

    const LONG nObject = 0x00010001;

    // Two pairs in different buckets: 4 lands at index 0 and 0x10002 at
    // index 1, both empty buckets whose first entry the NULL store dropped.
    LONG nLocal = 0;
    CHECK(pRemote->Add(3, 4, nObject, FALSE) == TRUE);
    CHECK(pRemote->Find(3, 4, nLocal) == TRUE);
    CHECK(nLocal == nObject);

    CHECK(pRemote->Add(3, 0x00010002, nObject, FALSE) == TRUE);
    CHECK(pRemote->Find(3, 0x00010002, nLocal) == TRUE);
    CHECK(nLocal == nObject);

    // A third pair chains in front of the first at index 0, covering the
    // non-empty branch.
    CHECK(pRemote->Add(3, 5, nObject, FALSE) == TRUE);
    CHECK(pRemote->Find(3, 5, nLocal) == TRUE);
    CHECK(nLocal == nObject);
    CHECK(pRemote->Find(3, 4, nLocal) == TRUE);

    // The original's duplicate check buckets by remotePlayerID but compares
    // CROSSWISE (0x59AFB5 walk; 0x59AFD5/0x59AFD9 compare entry.rpid with
    // the new roid and entry.roid with the new rpid), so a swapped-arg Add
    // is refused while an exact re-add slips through and appends a second
    // node (prepend at 0x59B07D).
    CHECK(pRemote->Add(4, 3, nObject, FALSE) == FALSE);
    CHECK(pRemote->Add(3, 4, nObject, FALSE) == TRUE);
}

TEST_CASE("remote object array: UnmarshalControlChanges starts after the spec header", "[msg][network]")
{
    ChitinScope chitin;
    GameScope game;
    SessionScope session(FALSE);
    CGameRemoteObjectArray* pRemote = game.Game()->GetRemoteObjectArray();

    CGameObject* pObject = new CGameObject();
    pObject->m_remotePlayerID = 3;
    pObject->m_remoteObjectID = 4;
    const LONG nObject = PutObject(game.Game(), pObject);
    AddRemote(game.Game(), 3, 4, nObject);

    // {header[3] poison; SHORT 0 areas changed; SHORT 1 change;
    //  {PLAYER_ID oldPlayer 3; LONG oldObject 4; PLAYER_ID newPlayer 9;
    //   LONG newObject 10; BOOLEAN localControl 0}}
    const DWORD payloadSize = sizeof(SHORT) + sizeof(SHORT)
        + sizeof(PLAYER_ID) + sizeof(LONG) + sizeof(PLAYER_ID) + sizeof(LONG)
        + sizeof(BOOLEAN);
    BYTE packet[HEADER_LENGTH + payloadSize];
    std::memset(packet, 0xCD, sizeof(packet));
    DWORD cnt = HEADER_LENGTH;
    const SHORT nAreas = 0;
    std::memcpy(packet + cnt, &nAreas, sizeof(nAreas));
    cnt += sizeof(nAreas);
    const SHORT nChanges = 1;
    std::memcpy(packet + cnt, &nChanges, sizeof(nChanges));
    cnt += sizeof(nChanges);
    WritePair(packet + cnt, 3, 4);
    cnt += PAIR_SIZE;
    WritePair(packet + cnt, 9, 10);
    cnt += PAIR_SIZE;
    packet[cnt++] = FALSE;
    REQUIRE(cnt == sizeof(packet));

    // Reading from offset 0 would take the 0xCDCD header as the area count
    // and then trip the trailing `dwSize == cnt`; the payload starts at +3.
    CHECK(pRemote->UnmarshalControlChanges(packet, sizeof(packet)) == TRUE);
    LONG nLocal = 0;
    CHECK(pRemote->Find(9, 10, nLocal) == TRUE);
    CHECK(nLocal == nObject);
}

TEST_CASE("object control: OnObjectControlSuggest asks for the mapped object", "[msg][network]")
{
    ChitinScope chitin;
    GameScope game;
    SessionScope session(TRUE);

    // The suggestion carries the object's own remote ids; the local copy
    // mirrors them in m_remotePlayerID/m_remoteObjectID.
    CGameObject* pObject = new CGameObject();
    pObject->m_remotePlayerID = 7;
    pObject->m_remoteObjectID = 8;
    const LONG nObject = PutObject(game.Game(), pObject);
    AddRemote(game.Game(), 7, 8, nObject);

    CBaldurMessage message;

    BYTE packet[HEADER_LENGTH + PAIR_SIZE] = {};
    WritePair(packet + HEADER_LENGTH, 7, 8);

    // A closed session refuses before the lookup.
    session.Network().m_bConnectionEstablished = FALSE;
    CHECK(message.OnObjectControlSuggest(0, packet, sizeof(packet)) == FALSE);
    session.Network().m_bConnectionEstablished = TRUE;

    // An unknown {player; object} pair is refused.
    BYTE unknown[HEADER_LENGTH + PAIR_SIZE] = {};
    WritePair(unknown + HEADER_LENGTH, 9, 9);
    CHECK(message.OnObjectControlSuggest(0, unknown, sizeof(unknown)) == FALSE);

    // A known pair is handed to ObjectControlRequest (0x430980): this host
    // moves the control to itself and queues the change for the next
    // OBJECT/67 broadcast.
    CHECK(message.OnObjectControlSuggest(0, packet, sizeof(packet)) == TRUE);
    CGameRemoteObjectArray* pRemote = game.Game()->GetRemoteObjectArray();
    LONG nLocal = 0;
    CHECK(pRemote->Find(1, nObject, nLocal) == TRUE);
    CHECK(nLocal == nObject);
    CHECK(pRemote->m_nControlsChanged == 1);
    REQUIRE(pRemote->m_pControlsChanged != NULL);
    CHECK(pRemote->m_pControlsChanged->oldPlayerID == 7);
    CHECK(pRemote->m_pControlsChanged->oldObjectID == 8);
    CHECK(pRemote->m_pControlsChanged->newPlayerID == 1);
    CHECK(pRemote->m_pControlsChanged->newObjectID == nObject);
    CHECK(pRemote->m_pControlsChanged->localControl == FALSE);
}

TEST_CASE("object control: OnObjectControlRequest applies the host's control change", "[msg][network]")
{
    ChitinScope chitin;
    GameScope game;
    SessionScope session(TRUE);

    CGameObject* pObject = new CGameObject();
    pObject->m_remotePlayerID = 3;
    pObject->m_remoteObjectID = 4;
    const LONG nObject = PutObject(game.Game(), pObject);
    AddRemote(game.Game(), 3, 4, nObject);

    CBaldurMessage message;

    BYTE packet[HEADER_LENGTH + 4 * sizeof(DWORD)] = {};
    WritePair(packet + HEADER_LENGTH, 3, 4);
    WritePair(packet + HEADER_LENGTH + PAIR_SIZE, 9, 10);

    // Only the host applies a request.
    session.Network().m_bIsHost = FALSE;
    CHECK(message.OnObjectControlRequest(0, packet, sizeof(packet)) == FALSE);
    session.Network().m_bIsHost = TRUE;

    CHECK(message.OnObjectControlRequest(0, packet, sizeof(packet)) == TRUE);
    CGameRemoteObjectArray* pRemote = game.Game()->GetRemoteObjectArray();
    LONG nLocal = 0;
    CHECK(pRemote->Find(9, 10, nLocal) == TRUE);
    CHECK(nLocal == nObject);
    CHECK(pRemote->m_nControlsChanged == 1);
    REQUIRE(pRemote->m_pControlsChanged != NULL);
    CHECK(pRemote->m_pControlsChanged->oldPlayerID == 3);
    CHECK(pRemote->m_pControlsChanged->oldObjectID == 4);
    CHECK(pRemote->m_pControlsChanged->newPlayerID == 9);
    CHECK(pRemote->m_pControlsChanged->newObjectID == 10);
    CHECK(pRemote->m_pControlsChanged->localControl == FALSE);
}

TEST_CASE("object control: OnObjectControl unmarshals the host's broadcast", "[msg][network]")
{
    ChitinScope chitin;
    GameScope game;
    SessionScope session(FALSE);

    CGameObject* pObject = new CGameObject();
    pObject->m_remotePlayerID = 3;
    pObject->m_remoteObjectID = 4;
    const LONG nObject = PutObject(game.Game(), pObject);
    AddRemote(game.Game(), 3, 4, nObject);

    CBaldurMessage message;

    // {header; SHORT 0 areas changed; SHORT 1 control change;
    //  {PLAYER_ID oldPlayer 3; LONG oldObject 4; PLAYER_ID newPlayer 9;
    //   LONG newObject 10; BOOLEAN localControl 0}}
    const DWORD payloadSize = sizeof(SHORT) + sizeof(SHORT)
        + sizeof(PLAYER_ID) + sizeof(LONG) + sizeof(PLAYER_ID) + sizeof(LONG)
        + sizeof(BOOLEAN);
    BYTE packet[HEADER_LENGTH + payloadSize] = {};
    DWORD cnt = HEADER_LENGTH;
    const SHORT nAreas = 0;
    std::memcpy(packet + cnt, &nAreas, sizeof(nAreas));
    cnt += sizeof(nAreas);
    const SHORT nChanges = 1;
    std::memcpy(packet + cnt, &nChanges, sizeof(nChanges));
    cnt += sizeof(nChanges);
    WritePair(packet + cnt, 3, 4);
    cnt += PAIR_SIZE;
    WritePair(packet + cnt, 9, 10);
    cnt += PAIR_SIZE;
    packet[cnt++] = FALSE;
    REQUIRE(cnt == sizeof(packet));

    // A client applies exactly one broadcast: the host's.
    session.Network().m_bIsHost = TRUE;
    CHECK(message.OnObjectControl(0, packet, sizeof(packet)) == FALSE);
    session.Network().m_bIsHost = FALSE;

    // Player location 1 is not the host's id.
    CHECK(message.OnObjectControl(1, packet, sizeof(packet)) == FALSE);

    // A closed session refuses.
    session.Network().m_bConnectionEstablished = FALSE;
    CHECK(message.OnObjectControl(0, packet, sizeof(packet)) == FALSE);
    session.Network().m_bConnectionEstablished = TRUE;

    CHECK(message.OnObjectControl(0, packet, sizeof(packet)) == TRUE);
    CGameRemoteObjectArray* pRemote = game.Game()->GetRemoteObjectArray();
    LONG nLocal = 0;
    CHECK(pRemote->Find(9, 10, nLocal) == TRUE);
    CHECK(nLocal == nObject);
}

namespace {

DWORD ReadPairPlayer(const BYTE* at)
{
    DWORD value;
    std::memcpy(&value, at, sizeof(value));
    return value;
}

LONG ReadPairObject(const BYTE* at)
{
    LONG value;
    std::memcpy(&value, at + sizeof(DWORD), sizeof(value));
    return value;
}

} // namespace

TEST_CASE("object control: SendObjectDelete tells the host about the client's own object", "[msg][network]")
{
    ChitinScope chitin;
    GameScope game;
    SessionScope session(FALSE);

    CGameObject* pObject = new CGameObject();
    pObject->m_remotePlayerID = 1;
    pObject->m_remoteObjectID = 6;
    const LONG nObject = PutObject(game.Game(), pObject);

    CBaldurMessage message;

    // No host name: there is nobody to tell.
    session.Network().m_nHostPlayer = -1;
    CHECK(message.SendObjectDelete(nObject) == FALSE);
    session.Network().m_nHostPlayer = 0;

    // Somebody else's object is not announced by us.
    pObject->m_remotePlayerID = 5;
    CHECK(message.SendObjectDelete(nObject) == FALSE);
    pObject->m_remotePlayerID = 1;

    // The notice is refused from inside a deletion.
    message.m_bInOnObjectDelete = TRUE;
    CHECK(message.SendObjectDelete(nObject) == FALSE);
    message.m_bInOnObjectDelete = FALSE;

    // A client tells the host as OBJECT/100 and keeps its copy.
    std::memset(CNetwork::STATIC_MESSAGE_BUFFER, 0xCD, STATIC_MESSAGE_SIZE);
    CHECK(message.SendObjectDelete(nObject) == TRUE);
    CHECK(CNetwork::STATIC_MESSAGE_BUFFER[0] == CNetwork::SPEC_MSG_FLAG_ENABLED);
    CHECK(CNetwork::STATIC_MESSAGE_BUFFER[1] == CBaldurMessage::MSG_TYPE_OBJECT);
    CHECK(CNetwork::STATIC_MESSAGE_BUFFER[2] == CBaldurMessage::MSG_SUBTYPE_OBJECT_CONTROL_STATUS);
    CHECK(ReadPairPlayer(CNetwork::STATIC_MESSAGE_BUFFER + HEADER_LENGTH) == 1);
    CHECK(ReadPairObject(CNetwork::STATIC_MESSAGE_BUFFER + HEADER_LENGTH) == 6);
    CHECK(CNetwork::STATIC_MESSAGE_BUFFER[HEADER_LENGTH + PAIR_SIZE] == 0xCD);

    CGameObject* pShared = NULL;
    CHECK(game.Game()->GetObjectArray()->GetShare(nObject, CGameObjectArray::THREAD_ASYNCH, &pShared, INFINITE) == CGameObjectArray::SUCCESS);
    game.Game()->GetObjectArray()->ReleaseShare(nObject, CGameObjectArray::THREAD_ASYNCH, INFINITE);

    // On the host the deletion is broadcast directly as OBJECT/68.
    session.Network().m_bIsHost = TRUE;
    std::memset(CNetwork::STATIC_MESSAGE_BUFFER, 0xCD, STATIC_MESSAGE_SIZE);
    CHECK(message.SendObjectDelete(nObject) == TRUE);
    CHECK(CNetwork::STATIC_MESSAGE_BUFFER[1] == CBaldurMessage::MSG_TYPE_OBJECT);
    CHECK(CNetwork::STATIC_MESSAGE_BUFFER[2] == CBaldurMessage::MSG_SUBTYPE_OBJECT_DELETE);
    CHECK(ReadPairPlayer(CNetwork::STATIC_MESSAGE_BUFFER + HEADER_LENGTH) == 1);
    CHECK(ReadPairObject(CNetwork::STATIC_MESSAGE_BUFFER + HEADER_LENGTH) == 6);
}

TEST_CASE("object control: SendObjectControlStatus broadcasts the deletion and drops the remote copy", "[msg][network]")
{
    ChitinScope chitin;
    GameScope game;
    SessionScope session(TRUE);

    CGameObject* pObject = new CGameObject();
    pObject->m_remotePlayerID = 2;
    pObject->m_remoteObjectID = 4;
    const LONG nObject = PutObject(game.Game(), pObject);

    CBaldurMessage message;

    // Only the host broadcasts.
    session.Network().m_bIsHost = FALSE;
    CHECK(message.SendObjectControlStatus(nObject) == FALSE);
    session.Network().m_bIsHost = TRUE;

    // A game that is being destroyed does not.
    game.Game()->m_bInDestroyGame = TRUE;
    CHECK(message.SendObjectControlStatus(nObject) == FALSE);
    game.Game()->m_bInDestroyGame = FALSE;

    std::memset(CNetwork::STATIC_MESSAGE_BUFFER, 0xCD, STATIC_MESSAGE_SIZE);
    CHECK(message.SendObjectControlStatus(nObject) == TRUE);
    CHECK(CNetwork::STATIC_MESSAGE_BUFFER[0] == CNetwork::SPEC_MSG_FLAG_ENABLED);
    CHECK(CNetwork::STATIC_MESSAGE_BUFFER[1] == CBaldurMessage::MSG_TYPE_OBJECT);
    CHECK(CNetwork::STATIC_MESSAGE_BUFFER[2] == CBaldurMessage::MSG_SUBTYPE_OBJECT_DELETE);
    CHECK(ReadPairPlayer(CNetwork::STATIC_MESSAGE_BUFFER + HEADER_LENGTH) == 2);
    CHECK(ReadPairObject(CNetwork::STATIC_MESSAGE_BUFFER + HEADER_LENGTH) == 4);

    // The remote-owned copy is gone: another player's object cannot be
    // shared any more and every deny is released.
    CGameObject* pDenied = NULL;
    CHECK(game.Game()->GetObjectArray()->GetDeny(nObject, CGameObjectArray::THREAD_ASYNCH, &pDenied, INFINITE) != CGameObjectArray::SUCCESS);
}

TEST_CASE("object control: CGameObjectArray::Delete announces a session object first", "[msg][network]")
{
    ChitinScope chitin;
    GameScope game;
    SessionScope session(FALSE);

    CGameObject* pObject = new CGameObject();
    pObject->m_remotePlayerID = 1;
    pObject->m_remoteObjectID = 6;
    const LONG nObject = PutObject(game.Game(), pObject);

    // The owner's deletion goes out through SendObjectDelete as OBJECT/100
    // before the entry is dropped.
    std::memset(CNetwork::STATIC_MESSAGE_BUFFER, 0xCD, STATIC_MESSAGE_SIZE);
    CHECK(game.Game()->GetObjectArray()->Delete(nObject, CGameObjectArray::THREAD_ASYNCH, NULL, INFINITE) == CGameObjectArray::SUCCESS);
    CHECK(CNetwork::STATIC_MESSAGE_BUFFER[1] == CBaldurMessage::MSG_TYPE_OBJECT);
    CHECK(CNetwork::STATIC_MESSAGE_BUFFER[2] == CBaldurMessage::MSG_SUBTYPE_OBJECT_CONTROL_STATUS);
    CHECK(ReadPairPlayer(CNetwork::STATIC_MESSAGE_BUFFER + HEADER_LENGTH) == 1);
    CHECK(ReadPairObject(CNetwork::STATIC_MESSAGE_BUFFER + HEADER_LENGTH) == 6);

    // A closed session sends nothing.
    CGameObject* pSecond = new CGameObject();
    pSecond->m_remotePlayerID = 1;
    pSecond->m_remoteObjectID = 7;
    const SHORT arrayIndex = 2;
    game.Game()->GetObjectArray()->m_pArray[arrayIndex].m_objectId = 2;
    game.Game()->GetObjectArray()->m_pArray[arrayIndex].m_objectPtr = pSecond;
    game.Game()->GetObjectArray()->m_nMaxArrayIndex = arrayIndex;
    game.Game()->GetObjectArray()->m_nNextObjectId = 3;
    const LONG nSecond = 0x00020002;

    session.Network().m_bConnectionEstablished = FALSE;
    std::memset(CNetwork::STATIC_MESSAGE_BUFFER, 0xCD, STATIC_MESSAGE_SIZE);
    CHECK(game.Game()->GetObjectArray()->Delete(nSecond, CGameObjectArray::THREAD_ASYNCH, NULL, INFINITE) == CGameObjectArray::SUCCESS);
    CHECK(CNetwork::STATIC_MESSAGE_BUFFER[1] == 0xCD);
}

TEST_CASE("object control: OnObjectControlStatus answers the sender's own object", "[msg][network]")
{
    ChitinScope chitin;
    GameScope game;
    SessionScope session(TRUE);

    CGameObject* pObject = new CGameObject();
    pObject->m_remotePlayerID = 2;
    pObject->m_remoteObjectID = 4;
    const LONG nObject = PutObject(game.Game(), pObject);
    AddRemote(game.Game(), 2, 4, nObject);

    CBaldurMessage message;

    BYTE packet[HEADER_LENGTH + PAIR_SIZE] = {};
    WritePair(packet + HEADER_LENGTH, 2, 4);

    // A client ignores it.
    session.Network().m_bIsHost = FALSE;
    CHECK(message.OnObjectControlStatus(0, packet, sizeof(packet)) == FALSE);
    session.Network().m_bIsHost = TRUE;

    // An unknown pair is refused.
    BYTE unknown[HEADER_LENGTH + PAIR_SIZE] = {};
    WritePair(unknown + HEADER_LENGTH, 9, 9);
    CHECK(message.OnObjectControlStatus(0, unknown, sizeof(unknown)) == FALSE);

    // The sender's own object: the host broadcasts OBJECT/68 and drops the
    // remote copy.
    std::memset(CNetwork::STATIC_MESSAGE_BUFFER, 0xCD, STATIC_MESSAGE_SIZE);
    CHECK(message.OnObjectControlStatus(0, packet, sizeof(packet)) == TRUE);
    CHECK(CNetwork::STATIC_MESSAGE_BUFFER[1] == CBaldurMessage::MSG_TYPE_OBJECT);
    CHECK(CNetwork::STATIC_MESSAGE_BUFFER[2] == CBaldurMessage::MSG_SUBTYPE_OBJECT_DELETE);
    CHECK(ReadPairPlayer(CNetwork::STATIC_MESSAGE_BUFFER + HEADER_LENGTH) == 2);
    CHECK(ReadPairObject(CNetwork::STATIC_MESSAGE_BUFFER + HEADER_LENGTH) == 4);
    CGameObject* pDenied = NULL;
    CHECK(game.Game()->GetObjectArray()->GetDeny(nObject, CGameObjectArray::THREAD_ASYNCH, &pDenied, INFINITE) != CGameObjectArray::SUCCESS);

    // Somebody else's object is accepted but not answered.
    CGameObject* pOther = new CGameObject();
    pOther->m_remotePlayerID = 3;
    pOther->m_remoteObjectID = 5;
    const SHORT arrayIndex = 2;
    game.Game()->GetObjectArray()->m_pArray[arrayIndex].m_objectId = 2;
    game.Game()->GetObjectArray()->m_pArray[arrayIndex].m_objectPtr = pOther;
    game.Game()->GetObjectArray()->m_nMaxArrayIndex = arrayIndex;
    game.Game()->GetObjectArray()->m_nNextObjectId = 3;
    AddRemote(game.Game(), 3, 5, 0x00020002);
    BYTE other[HEADER_LENGTH + PAIR_SIZE] = {};
    WritePair(other + HEADER_LENGTH, 3, 5);
    std::memset(CNetwork::STATIC_MESSAGE_BUFFER, 0xCD, STATIC_MESSAGE_SIZE);
    CHECK(message.OnObjectControlStatus(0, other, sizeof(other)) == TRUE);
    CHECK(CNetwork::STATIC_MESSAGE_BUFFER[1] == 0xCD);
}

TEST_CASE("object control: OnObjectDelete drops the host-deleted local copy", "[msg][network]")
{
    ChitinScope chitin;
    GameScope game;
    SessionScope session(FALSE);

    CGameObject* pObject = new CGameObject();
    pObject->m_remotePlayerID = 3;
    pObject->m_remoteObjectID = 4;
    const LONG nObject = PutObject(game.Game(), pObject);
    AddRemote(game.Game(), 3, 4, nObject);

    CBaldurMessage message;

    BYTE packet[HEADER_LENGTH + PAIR_SIZE] = {};
    WritePair(packet + HEADER_LENGTH, 3, 4);

    // The host machine ignores its own broadcast.
    session.Network().m_bIsHost = TRUE;
    CHECK(message.OnObjectDelete(0, packet, sizeof(packet)) == FALSE);
    session.Network().m_bIsHost = FALSE;

    // A non-host sender is refused.
    CHECK(message.OnObjectDelete(1, packet, sizeof(packet)) == FALSE);

    // An unknown pair is refused.
    BYTE unknown[HEADER_LENGTH + PAIR_SIZE] = {};
    WritePair(unknown + HEADER_LENGTH, 9, 9);
    CHECK(message.OnObjectDelete(0, unknown, sizeof(unknown)) == FALSE);

    CHECK(message.OnObjectDelete(0, packet, sizeof(packet)) == TRUE);
    CGameObject* pDenied = NULL;
    CHECK(game.Game()->GetObjectArray()->GetDeny(nObject, CGameObjectArray::THREAD_ASYNCH, &pDenied, INFINITE) != CGameObjectArray::SUCCESS);
    CHECK(message.m_bInOnObjectDelete == FALSE);
}

namespace {

// {header[3]; PLAYER_ID remotePlayer; LONG remoteObject; BYTE objectType;
//  DWORD objectDataSize; objectData[]}
DWORD BuildObjectAddPacket(BYTE* packet, PLAYER_ID remotePlayerID, LONG remoteObjectID, BYTE nObjectType,
    const BYTE* pObjectData, DWORD dwObjectDataSize)
{
    std::memset(packet, 0xCD, HEADER_LENGTH + PAIR_SIZE + sizeof(BYTE) + sizeof(DWORD) + dwObjectDataSize);
    WritePair(packet + HEADER_LENGTH, remotePlayerID, remoteObjectID);
    DWORD cnt = HEADER_LENGTH + PAIR_SIZE;
    packet[cnt++] = nObjectType;
    std::memcpy(packet + cnt, &dwObjectDataSize, sizeof(dwObjectDataSize));
    cnt += sizeof(dwObjectDataSize);
    if (dwObjectDataSize != 0) {
        std::memcpy(packet + cnt, pObjectData, dwObjectDataSize);
        cnt += dwObjectDataSize;
    }
    return cnt;
}

} // namespace

TEST_CASE("object add: OnObjectAdd refuses a closed session and its own message", "[msg][network]")
{
    ChitinScope chitin;
    GameScope game;
    SessionScope session(FALSE);

    CBaldurMessage message;

    BYTE data[4] = { 0, 0, 0, 0 };
    BYTE packet[HEADER_LENGTH + PAIR_SIZE + sizeof(BYTE) + sizeof(DWORD) + sizeof(data)];
    const DWORD dwSize = BuildObjectAddPacket(packet, 7, 8, CGameObject::TYPE_CONTAINER, data, sizeof(data));

    session.Network().m_bConnectionEstablished = FALSE;
    CHECK(message.OnObjectAdd(0, packet, dwSize) == FALSE);
    session.Network().m_bConnectionEstablished = TRUE;

    // The local player's own OBJECT/65 is not applied.
    session.Network().m_nLocalPlayer = 1;
    CHECK(message.OnObjectAdd(1, packet, dwSize) == FALSE);
    CHECK(message.m_bInOnObjectAdd == FALSE);
}

TEST_CASE("object add: OnObjectAdd accepts an unknown pair with an empty block", "[msg][network]")
{
    ChitinScope chitin;
    GameScope game;
    SessionScope session(FALSE);

    CBaldurMessage message;

    BYTE packet[HEADER_LENGTH + PAIR_SIZE + sizeof(BYTE) + sizeof(DWORD)];
    const DWORD dwSize = BuildObjectAddPacket(packet, 7, 8, CGameObject::TYPE_CONTAINER, NULL, 0);

    CHECK(message.OnObjectAdd(0, packet, dwSize) == TRUE);
    CHECK(message.m_bInOnObjectAdd == FALSE);
}

TEST_CASE("object add: OnObjectAdd ignores a pair it already maps", "[msg][network]")
{
    ChitinScope chitin;
    GameScope game;
    SessionScope session(FALSE);

    CGameObject* pObject = new CGameObject();
    const LONG nObject = PutObject(game.Game(), pObject);
    AddRemote(game.Game(), 7, 8, nObject);

    CBaldurMessage message;

    BYTE data[4] = { 0, 0, 0, 0 };
    BYTE packet[HEADER_LENGTH + PAIR_SIZE + sizeof(BYTE) + sizeof(DWORD) + sizeof(data)];
    const DWORD dwSize = BuildObjectAddPacket(packet, 7, 8, CGameObject::TYPE_CONTAINER, data, sizeof(data));

    CHECK(message.OnObjectAdd(0, packet, dwSize) == FALSE);
    CHECK(message.m_bInOnObjectAdd == FALSE);
}

TEST_CASE("object add: OnObjectAdd refuses an unknown object type", "[msg][network]")
{
    ChitinScope chitin;
    GameScope game;
    SessionScope session(FALSE);

    CBaldurMessage message;

    BYTE data[4] = { 0, 0, 0, 0 };
    BYTE packet[HEADER_LENGTH + PAIR_SIZE + sizeof(BYTE) + sizeof(DWORD) + sizeof(data)];
    const DWORD dwSize = BuildObjectAddPacket(packet, 7, 8, CGameObject::TYPE_TEXT, data, sizeof(data));

    CHECK(message.OnObjectAdd(0, packet, dwSize) == FALSE);
    CHECK(message.m_bInOnObjectAdd == FALSE);
}

TEST_CASE("object add: OnObjectAdd leaves the guard set when a container's area is unknown", "[msg][network]")
{
    ChitinScope chitin;
    GameScope game;
    SessionScope session(FALSE);

    CBaldurMessage message;

    // {BYTE areaNameLength; char areaName[]; WORD polygonCount; WORD itemCount}
    // The zeroed game has no areas, so GetArea misses before the container is
    // built. The exe returns past the m_bInOnObjectAdd clear here
    // (0x430150 -> 0x430700), so the guard stays set.
    BYTE data[1 + 6 + sizeof(WORD) + sizeof(WORD)] = {};
    data[0] = 6;
    std::memcpy(data + 1, "AR1000", 6);
    const WORD nPolygonCount = 0;
    std::memcpy(data + 7, &nPolygonCount, sizeof(nPolygonCount));
    const WORD nItems = 0;
    std::memcpy(data + 9, &nItems, sizeof(nItems));

    BYTE packet[HEADER_LENGTH + PAIR_SIZE + sizeof(BYTE) + sizeof(DWORD) + sizeof(data)];
    const DWORD dwSize = BuildObjectAddPacket(packet, 7, 8, CGameObject::TYPE_CONTAINER, data, sizeof(data));

    CHECK(message.OnObjectAdd(0, packet, dwSize) == FALSE);
    CHECK(message.m_bInOnObjectAdd == TRUE);
}

// An object that deletes itself in its own AI update is still denied when its
// slot is freed. Another thread's new object can take the slot before the AI
// update releases it, and used to stay denied for good: the drawing waited for
// it forever.
TEST_CASE("object array: a reused slot does not keep the last object's deny", "[msg][objectarray]")
{
    ChitinScope chitin;
    GameScope game;
    CGameObjectArray* pArray = game.Game()->GetObjectArray();

    CGameObject* pOld = new CGameObject();
    LONG nOld;
    REQUIRE(pArray->Add(&nOld, pOld, INFINITE) == CGameObjectArray::SUCCESS);

    CGameObject* pObject;
    REQUIRE(pArray->GetDeny(nOld, CGameObjectArray::THREAD_ASYNCH, &pObject, INFINITE) == CGameObjectArray::SUCCESS);
    REQUIRE(pArray->Delete(nOld, CGameObjectArray::THREAD_ASYNCH, NULL, INFINITE) == CGameObjectArray::SUCCESS);
    delete pOld;

    CGameObject* pNew = new CGameObject();
    LONG nNew;
    REQUIRE(pArray->Add(&nNew, pNew, INFINITE) == CGameObjectArray::SUCCESS);
    REQUIRE((nNew >> 16) == (nOld >> 16));

    CHECK(pArray->ReleaseDeny(nOld, CGameObjectArray::THREAD_ASYNCH, INFINITE) == CGameObjectArray::DELETED);
    REQUIRE(pArray->GetShare(nNew, CGameObjectArray::THREAD_1, &pObject, INFINITE) == CGameObjectArray::SUCCESS);
    CHECK(pObject == pNew);
    CHECK(pArray->ReleaseShare(nNew, CGameObjectArray::THREAD_1, INFINITE) == CGameObjectArray::SUCCESS);
}
