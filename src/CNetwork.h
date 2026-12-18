#ifndef CNETWORK_H_
#define CNETWORK_H_

#include "mfc.h"

#include "BalDataTypes.h"

#define CNETWORK_MAX_SERVICE_PROVIDERS 5
#define CNETWORK_MAX_SESSIONS 64
#define CNETWORK_MAX_PLAYERS 6

// NOTE: Seen in `CNetwork::SendMessage` assertion.
#define STATIC_MESSAGE_SIZE 0x8000


typedef struct cnetworkwindow_queueentry_st {
    PLAYER_ID idFrom;
    PLAYER_ID idTo;
    BYTE* pData;
    DWORD dwSize;
} CNETWORKWINDOW_QUEUEENTRY;

// Both classes here are compiled pack(2) in the exe: CNetworkWindow spans
// 0x88 (the CNetwork ctor 0x7a3fd0 builds m_pSlidingWindow[6] at +0x79a with
// stride 0x88 and the next member lands at +0xb52), and CNetwork spans 0xf82
// (its ctor anchors the CString arrays and the CRITICAL_SECTIONs at
// +0xf52/+0xf6a; the tail rounds to the 2-mod-4 sizeof).
#pragma pack(push, 2)
class CNetworkWindow {
public:
    static const DWORD DEFAULT_PACKET_TIMEOUT;
    static const DWORD DEFAULT_SENDPACKET_TIMEOUT;
    static const DWORD DEFAULT_PLAYER_TIMEOUT;
    static const DWORD MAX_TIMEOUT_TICK_COUNT;

    CNetworkWindow();
    ~CNetworkWindow();
    void AddToIncomingQueue(PLAYER_ID idFrom, PLAYER_ID idTo, BYTE* pData, DWORD dwDataSize);
    BOOLEAN CheckIncomingQueue();
    BOOLEAN CheckIncomingQueueSpecific(BYTE nSpecMsgType, BYTE nSpecMsgSubType);
    BOOLEAN CheckOutgoingQueueForAppendableMsgs(DWORD dwSize);
    void FrameSend(BYTE nFrameKind, WORD nFrameNumber);
    void Initialize(INT nIndex);
    void ShutDown();
    void RemoveFromAllQueues();
    BYTE* RemoveFromIncomingQueue(PLAYER_ID& idDPFrom, PLAYER_ID& idDPTo, DWORD& dwDataSize, BOOLEAN& bCompressed);
    BYTE* RemoveFromIncomingQueueSpecific(BYTE nSpecMsgType, BYTE nSpecMsgSubType, PLAYER_ID& idDPFrom, PLAYER_ID& idDPTo, DWORD& dwDataSize, BOOLEAN& bCompressed);
    void ReceiveCall(BYTE* pData, DWORD dwSize);
    void TimeoutCall();

    void SetPlayerTimeout();
    void SetNoMessageTimeout();

    /* 0000 */ BOOLEAN m_bInitialized;
    /* 0001 */ BOOLEAN m_bVSSent;
    /* 0002 */ BOOLEAN m_bVSReceived;
    /* 0003 */ BYTE m_nPlayerNumber;
    /* 0004 */ WORD m_nAckExpected;
    /* 0006 */ WORD m_nNextFrameToSend;
    /* 0008 */ WORD m_nFrameExpected;
    /* 000A */ WORD m_nTooFar;
    /* 000C */ WORD m_nOldestFrame;
    /* 000E */ CNETWORKWINDOW_QUEUEENTRY m_pOutgoingBuffers[1];
    /* 001E */ CNETWORKWINDOW_QUEUEENTRY m_pIncomingBuffers[1];
    /* 002E */ CTypedPtrList<CPtrList, CNETWORKWINDOW_QUEUEENTRY*> m_lQueueIncomingMessages;
    /* 004A */ CTypedPtrList<CPtrList, CNETWORKWINDOW_QUEUEENTRY*> m_lQueueOutgoingMessages;
    /* 0066 */ BOOLEAN m_pbTimeOutSet[1];
    /* 0068 */ DWORD m_pnTimeOut[1];
    /* 006C */ BOOLEAN m_pbArrived[1];
    /* 006E */ WORD m_nNumBuffered;
    /* 0070 */ BOOLEAN m_bNoNak;
    /* 0072 */ DWORD m_nPacketTimeout;
    /* 0076 */ DWORD m_nAckTimer;
    /* 007A */ BOOLEAN m_bAckTimerSet;
    /* 007B */ BOOLEAN m_bSomethingHappened;
    /* 007C */ DWORD m_nNextEvent;
    /* 0080 */ DWORD m_nPlayerTimeout;
    /* 0084 */ DWORD m_nNoMessageTimeout;
};
#pragma pack(pop)

// Layout pins (32-bit builds only), the same pattern as CChitin.h (which pins
// sizeof(CNetworkWindow) == 0x88, the `push 0x88` element size CNetwork's
// ctor hands the vector ctor at 0x7A410A). CNetworkWindow::CNetworkWindow
// (0x7A1E50) zeroes WORD +0xC (0x7A1EB8), builds the two lists at +0x2E and
// +0x4A (0x7A1E71, 0x7A1E81), and zeroes BYTE +0x66 (0x7A1EBC), DWORD +0x68
// (0x7A1EBF), DWORD +0x72 (0x7A1ECC) and DWORD +0x84 (0x7A1EE1);
// Initialize (0x7A2770) clears the first entry's dwSize/pData at +0x1A/+0x16
// (0x7A27F0, 0x7A27F3) and the second's dwSize at +0x2A (0x7A27F6), so the
// 0x10-byte entries (pData at +8, dwSize at +0xC) start at +0xE and +0x1E.
static_assert(sizeof(void*) != 4 || offsetof(CNetworkWindow, m_nOldestFrame) == 0xC,
    "m_nOldestFrame sits at CNetworkWindow+0xC in the exe (word store at 0x7A1EB8)");
static_assert(sizeof(void*) != 4 || offsetof(CNetworkWindow, m_pOutgoingBuffers) == 0xE,
    "m_pOutgoingBuffers sits at CNetworkWindow+0xE in the exe (entry pData/dwSize +0x16/+0x1A at 0x7A27F3/0x7A27F0)");
static_assert(sizeof(void*) != 4 || offsetof(CNetworkWindow, m_pIncomingBuffers) == 0x1E,
    "m_pIncomingBuffers sits at CNetworkWindow+0x1E in the exe (entry dwSize +0x2A at 0x7A27F6)");
static_assert(sizeof(void*) != 4 || offsetof(CNetworkWindow, m_lQueueIncomingMessages) == 0x2E,
    "m_lQueueIncomingMessages sits at CNetworkWindow+0x2E in the exe (lea at 0x7A1E71)");
static_assert(sizeof(void*) != 4 || offsetof(CNetworkWindow, m_lQueueOutgoingMessages) == 0x4A,
    "m_lQueueOutgoingMessages sits at CNetworkWindow+0x4A in the exe (lea at 0x7A1E81)");
static_assert(sizeof(void*) != 4 || offsetof(CNetworkWindow, m_pbTimeOutSet) == 0x66,
    "m_pbTimeOutSet sits at CNetworkWindow+0x66 in the exe (byte store at 0x7A1EBC)");
static_assert(sizeof(void*) != 4 || offsetof(CNetworkWindow, m_pnTimeOut) == 0x68,
    "m_pnTimeOut sits at CNetworkWindow+0x68 in the exe (store at 0x7A1EBF)");
static_assert(sizeof(void*) != 4 || offsetof(CNetworkWindow, m_nPacketTimeout) == 0x72,
    "m_nPacketTimeout sits at CNetworkWindow+0x72 in the exe (store at 0x7A1ECC)");
static_assert(sizeof(void*) != 4 || offsetof(CNetworkWindow, m_nNoMessageTimeout) == 0x84,
    "m_nNoMessageTimeout sits at CNetworkWindow+0x84 in the exe (store at 0x7A1EE1)");

#pragma pack(push, 2)
class CNetwork {
public:
    static const CString MG;
    static const CString JM;
    static const CString JB;

    static const INT MAX_PLAYERS;
    static const INT MAX_SESSIONS;
    static const INT MAX_SERVICE_PROVIDERS;
    static const INT MAX_STRING_LENGTH;
    static const DWORD MAX_TIMEOUT_TICK_COUNT;

    static const INT SERV_PROV_TCP_IP;
    static const INT SERV_PROV_MODEM;
    static const INT SERV_PROV_SERIAL;
    static const INT SERV_PROV_IPX;
    static const INT SERV_PROV_NULL;

    static const INT SEND_ALL_PLAYERS;
    static const INT SEND_GUARANTEED;
    static const INT SEND_RAW;
    static const INT SEND_JOINING_PLAYERS;

    static const INT SPEC_MSG_HEADER_LENGTH;
    static const INT SPEC_MSG_FLAG;
    static const INT SPEC_MSG_TYPE;
    static const INT SPEC_MSG_SUBTYPE;
    static const BYTE SPEC_MSG_FLAG_ENABLED;
    static const DWORD MINIMAL_PACKET_SIZE;
    static const DWORD MAXIMAL_PACKET_SIZE;
    static const DWORD dword_85E68C;
    static const DWORD dword_85E690;
    static const DWORD dword_85E694;
    static const DWORD dword_85E698;
    static const DWORD dword_85E69C;
    static const DWORD dword_85E6A0;
    static const DWORD dword_85E6A4;

    static const INT ERROR_NONE;
    static const INT ERROR_PLAYEREXISTS;
    static const INT ERROR_CANNOTCREATEPLAYER;
    static const INT ERROR_CANNOTCONNECT;
    static const INT ERROR_INVALIDPASSWORD;

    static BYTE STATIC_MESSAGE_BUFFER[STATIC_MESSAGE_SIZE];
    static DWORD DYNAMIC_MESSAGE_SIZE;

    CNetwork();
    ~CNetwork();
    void AddModemAddressToList(LPCTSTR lpAddress);
    void AddServiceProviderToList(const CString& sServiceProviderName, const GUID& sServiceProviderGuid, LPVOID lpConnection, size_t size);
    BOOLEAN EnumerateServiceProviders();
    INT FindModemAddress(const CString& sAddress);
    BOOLEAN GetModemAddress(INT nAddressNumber, CString& sAddress);
    BOOLEAN GetServiceProviderType(INT nServiceProviderNumber, INT& nServiceProviderType);
    BOOLEAN InitializeConnectionToServiceProvider(BOOLEAN bHostingGame);
    void RemoveInitializeConnection();
    BOOLEAN SelectModemAddress(INT nAddressNumber);
    BOOLEAN SelectServiceProvider(INT nServiceProviderNumber);
    void SetApplicationOptions(BOOLEAN bKeepAlive, BOOLEAN bMigrateHost);
    void SetJoinEnabled(BOOLEAN bJoinEnabled);
    BOOLEAN SetSerialBaudRate(UINT nBaudRate);
    BOOLEAN SetSerialPort(UINT nPort);
    void UnselectModemAddress();
    void CloseSession(BOOLEAN bAIResponsible);
    void OnCloseSession();
    BOOLEAN CheckSessionStatus(BOOLEAN bInThreadLoop);
    BOOLEAN EnumerateSessions(BOOLEAN a1, BOOLEAN a2);
    BOOLEAN sub_7A61D0();
    BOOLEAN GetPasswordRequiredForSelectedSession();
    BOOLEAN GetSessionName(INT nSession, CString& sSessionName);
    BOOLEAN GetSessionGUID(INT nSession, GUID& sessionGuid);
    BOOLEAN HostNewSession();
    BOOLEAN JoinSelectedSession(INT& nErrorCode);
    BOOLEAN SelectSession(INT nSession);
    BOOLEAN SetInSessionOptions();
    void SetMaxPlayers(INT nMaxPlayers);
    void UnselectSession();
    BOOLEAN CreatePlayer(INT& nErrorCode);
    BOOLEAN AddPlayerToList(PLAYER_ID dpID, const CString& sPlayerName, BOOLEAN bIsHost, BOOLEAN bMakeVisible);
    BOOLEAN KickPlayer(PLAYER_ID dpID, BOOLEAN bAIResponsible);
    BOOLEAN RemovePlayerFromList(PLAYER_ID dpID, BOOLEAN bAIResponsible);
    void EnumeratePlayers(BOOLEAN bProtectList);
    BOOLEAN MakePlayerVisible(PLAYER_ID playerID);
    BOOLEAN MakePlayersVisible();
    PLAYER_ID GetPlayerID(INT nPlayerNumber);
    void GetPlayerName(INT nPlayerNumber, CString& sPlayerName);
    PLAYER_ID GetRawPlayerID(INT nPlayerNumber);
    void GetRawPlayerName(INT nPlayerNumber, CString& sPlayerName);
    PLAYER_ID FindPlayerIDByName(const CString& sPlayerName, BOOLEAN bInvisible);
    INT FindPlayerLocationByID(PLAYER_ID playerID, BOOLEAN bInvisible);
    INT FindPlayerLocationByName(const CString& sPlayerName, BOOLEAN bInvisible);
    void sub_7A73D0(CString& a1);
    INT ThreadLoop();
    void SlidingWindowTimeouts();
    BYTE* FetchFrame(PLAYER_ID& dpIDFrom, DWORD& dwSize);
    BOOLEAN HandleSystemMessage(BYTE* pData, DWORD dwSize);
    void AddMessageToWindow(PLAYER_ID idTo, DWORD dwFlags, BYTE* pData, DWORD dwSize);
    BYTE* CreateCopyMessage(const void* lpData, DWORD dwDataSize, BOOLEAN bCompressed, unsigned char a4, INT nFrame);
    BYTE* FetchMessage(INT& nMsgFrom, INT& nMsgTo, DWORD& dwSize);
    BYTE* FetchSpecificMessage(const CString& sPlayerName, BYTE nSpecMsgType, BYTE nSpecMsgSubType, DWORD& dwSize);
    BOOLEAN PeekMessage_();
    BOOLEAN PeekSpecificMessage(const CString& sPlayerName, BYTE nSpecMsgType, BYTE nSpecMsgSubType);
    BOOLEAN SendMessage_(const CString& sPlayerName, DWORD dwFlags, BYTE* pData, DWORD dwSize);
    BOOLEAN SendSpecificMessage(const CString& sPlayerName, DWORD dwFlags, BYTE nSpecMsgType, BYTE nSpecMsgSubType, LPVOID lpData, DWORD nDataSize);
    BYTE* UncompressMessage(BYTE* pData, DWORD& dwSize);

    INT GetServiceProvider();
    BOOLEAN GetSessionOpen();
    BOOLEAN GetSessionHosting();

    PLAYER_ID GetHostPlayerID();
    void GetHostPlayerName(CString& sHostName);

    /* 0000 */ unsigned char field_0[8]; // spans +0x000..+0x008; exe ctor zeroes dwords here (0x7a415c/0x7a415e)
    /* 0008 */ GUID m_nApplicationGuid;
    /* 0018 */ BOOLEAN m_bApplicationGuidDefined;
    /* 0019 */ unsigned char field_19;
    /* 001A */ BOOLEAN m_bServiceProviderEnumerated;
    /* 001B */ BOOLEAN m_bServiceProviderSelected;
    /* 001C */ INT m_nServiceProvider;
    /* 0020 */ INT m_nTotalServiceProviders;
    /* 0024 */ LPVOID m_pServiceProviderConnections[CNETWORK_MAX_SERVICE_PROVIDERS];
    /* 0038 */ CString m_serviceProviderNames[CNETWORK_MAX_SERVICE_PROVIDERS];
    /* 004C */ GUID m_serviceProviderGuids[CNETWORK_MAX_SERVICE_PROVIDERS];
    /* 009C */ BOOLEAN m_bConnectionInitialized;
    /* 009D */ unsigned char field_9D;
    /* 009E */ unsigned char field_9E;
    /* 009F */ BOOLEAN m_bModemEnumerated;
    /* 00A0 */ BOOLEAN m_bModemAddressSelected;
    /* 00A2 */ INT m_nModemAddress;
    /* 00A6 */ INT m_nTotalModemAddresses;
    /* 00AA */ CString m_psModemAddress[20];
    /* 00FA */ CString m_sIPAddress;
    /* 00FE */ CString m_sPhoneNumber;
    /* 0102 */ UINT m_nSerialPort;
    /* 0106 */ UINT m_nSerialBaudRate;
    /* 010A */ unsigned char field_10A[0x16]; // spans +0x10a..+0x120; exe ctor 0x7a3fd0 writes +0x116=0 byte (0x7a4137), +0x10a=0/+0x10e=0/+0x112=4 dwords (0x7a423c/0x7a4236/0x7a422c), +0x118=0 dword (0x7a441c); +0x117/+0x11c..+0x120 untouched
    /* 0120 */ BOOLEAN m_bSessionEnumerated;
    /* 0121 */ BOOLEAN m_bSessionSelected;
    /* 0122 */ INT m_nSession;
    /* 0126 */ INT m_nTotalSessions;
    /* 012A */ CString m_psSessionName[CNETWORK_MAX_SESSIONS];
    /* 022A */ GUID m_pSessionGuid[CNETWORK_MAX_SESSIONS];
    /* 062A */ BOOLEAN m_pbSessionPasswordRequired[CNETWORK_MAX_SESSIONS];
    /* 066A */ GUID m_guidSession;
    /* 067A */ BOOLEAN m_bSessionNameToMake;
    /* 067C */ CString m_sSessionNameToMake;
    /* 0680 */ BOOLEAN m_bSessionPasswordEnabled;
    /* 0682 */ CString m_sSessionPassword;
    /* 0686 */ BOOLEAN m_bAllowNewConnections;
    /* 0687 */ unsigned char field_687[0x51]; // spans +0x687..+0x6d8, no known exe accesses
    /* 06D8 */ LPVOID m_pLastSessionBuffer;
    /* 06DC */ DWORD m_dwLastSessionBufferSize;
    /* 06E0 */ BOOLEAN m_bConnectionEstablished;
    /* 06E1 */ BOOLEAN m_bIsHost;
    /* 06E2 */ int m_nMaxPlayers;
    /* 06E6 */ DWORD m_dwSessionFlags;
    /* 06EA */ unsigned char field_6EA;
    /* 06EB */ BOOLEAN m_bSessionOptionsDefined;
    /* 06EC */ CString m_sJoinedGame;
    /* 06F0 */ CString m_sDroppedGame;
    /* 06F4 */ CString m_sLeftGame;
    /* 06F8 */ BOOLEAN m_bPlayerNameToMake;
    /* 06F9 */ BOOLEAN m_bPlayerCreated;
    /* 06FA */ PLAYER_ID m_idLocalPlayer;
    /* 06FE */ CString m_sLocalPlayerName;
    /* 0702 */ CString field_702[CNETWORK_MAX_PLAYERS];
    /* 071A */ BOOL field_71A[CNETWORK_MAX_PLAYERS];
    /* 0732 */ INT m_nTotalPlayers;
    /* 0736 */ CString m_psPlayerName[CNETWORK_MAX_PLAYERS];
    /* 074E */ PLAYER_ID m_pPlayerID[CNETWORK_MAX_PLAYERS];
    /* 0766 */ BOOLEAN m_pbPlayerVisible[CNETWORK_MAX_PLAYERS];
    /* 076C */ BOOLEAN m_pbPlayerEnumerateFlag[CNETWORK_MAX_PLAYERS];
    /* 0772 */ PLAYER_ID field_772[CNETWORK_MAX_PLAYERS];
    /* 078A */ int m_nLocalPlayer;
    /* 078E */ int m_nHostPlayer;
    /* 0792 */ CString field_792;
    /* 0796 */ int field_796;
    /* 079A */ CNetworkWindow m_pSlidingWindow[CNETWORK_MAX_PLAYERS];
    /* 0ACA */ CNetworkWindow m_SystemWindow;
    /* 0B52 */ DWORD m_dwCRC32[256];
    /* 0F52 */ CRITICAL_SECTION field_F52;
    /* 0F6A */ CRITICAL_SECTION field_F6A;
};
#pragma pack(pop)

// Layout pins (32-bit builds only), the same pattern as CChitin.h (which pins
// sizeof(CNetwork) == 0xF82: CChitin builds it at +0x952, 0x78E3F0, and the
// next member at +0x18D4, 0x78E403). CNetwork::CNetwork (0x7A3FD0) stores
// DWORD +0xA2 (0x7A41F5), the DWORD at +0x118 inside field_10A (0x7A441C),
// BYTE +0x120 (0x7A4242), DWORD +0x122 (0x7A42A9), builds the CStrings at
// +0x67C/+0x682 (0x7A42E0, 0x7A42F9) and +0x6FE (0x7A430F), stores
// +0x6E2 = 6 (0x7A4340) and +0x6FA (0x7A435C), builds the window array
// `lea eax,[esi+0x79a]` (0x7A4102), the system window `lea ecx,[esi+0xaca]`
// (0x7A4115), takes the CRC table at `lea edx,[esi+0xb52]` (0x7A43DC) and
// initializes the raw critical sections at +0xF52/+0xF6A (0x7A412B, 0x7A414F).
static_assert(sizeof(void*) != 4 || offsetof(CNetwork, m_nModemAddress) == 0xA2,
    "m_nModemAddress sits at CNetwork+0xA2 in the exe (store at 0x7A41F5)");
static_assert(sizeof(void*) != 4 || offsetof(CNetwork, m_bSessionEnumerated) == 0x120,
    "m_bSessionEnumerated sits at CNetwork+0x120 in the exe (byte store at 0x7A4242)");
static_assert(sizeof(void*) != 4 || offsetof(CNetwork, m_nSession) == 0x122,
    "m_nSession sits at CNetwork+0x122 in the exe (store at 0x7A42A9)");
static_assert(sizeof(void*) != 4 || offsetof(CNetwork, m_sSessionNameToMake) == 0x67C,
    "m_sSessionNameToMake sits at CNetwork+0x67C in the exe (lea at 0x7A42E0)");
static_assert(sizeof(void*) != 4 || offsetof(CNetwork, m_sSessionPassword) == 0x682,
    "m_sSessionPassword sits at CNetwork+0x682 in the exe (lea at 0x7A42F9)");
static_assert(sizeof(void*) != 4 || offsetof(CNetwork, m_nMaxPlayers) == 0x6E2,
    "m_nMaxPlayers sits at CNetwork+0x6E2 in the exe (store of 6 at 0x7A4340)");
static_assert(sizeof(void*) != 4 || offsetof(CNetwork, m_idLocalPlayer) == 0x6FA,
    "m_idLocalPlayer sits at CNetwork+0x6FA in the exe (store at 0x7A435C)");
static_assert(sizeof(void*) != 4 || offsetof(CNetwork, m_sLocalPlayerName) == 0x6FE,
    "m_sLocalPlayerName sits at CNetwork+0x6FE in the exe (lea at 0x7A430F)");
static_assert(sizeof(void*) != 4 || offsetof(CNetwork, m_pSlidingWindow) == 0x79A,
    "m_pSlidingWindow sits at CNetwork+0x79A in the exe (lea at 0x7A4102)");
static_assert(sizeof(void*) != 4 || offsetof(CNetwork, m_SystemWindow) == 0xACA,
    "m_SystemWindow sits at CNetwork+0xACA in the exe (lea at 0x7A4115)");
static_assert(sizeof(void*) != 4 || offsetof(CNetwork, m_dwCRC32) == 0xB52,
    "m_dwCRC32 sits at CNetwork+0xB52 in the exe (lea at 0x7A43DC)");
static_assert(sizeof(void*) != 4 || offsetof(CNetwork, field_F52) == 0xF52,
    "the queue critical section sits at CNetwork+0xF52 in the exe (lea at 0x7A412B)");
static_assert(sizeof(void*) != 4 || offsetof(CNetwork, field_F6A) == 0xF6A,
    "the second critical section sits at CNetwork+0xF6A in the exe (lea at 0x7A414F)");

// The prefix of DirectPlay's DPSESSIONDESC2A that the session-enumeration
// callback reads (the tree carries no DirectPlay headers): dwFlags at +4,
// the instance GUID at +8, the ANSI session name pointer at +0x30.
typedef struct dpenumsession_desc_st {
    DWORD dwSize;
    DWORD dwFlags;
    GUID guidInstance;
    GUID guidApplication;
    DWORD dwMaxPlayers;
    DWORD dwCurrentPlayers;
    LPCSTR lpszSessionName;
} DPENUMSESSION_DESC;

// The DirectPlay session-enumeration callback (0x7A6895, defined in
// CNetwork.cpp).
BOOL CALLBACK EnumSessionsCallback(const DPENUMSESSION_DESC* lpSessionDesc, DWORD dwTimeout, LPVOID lpContext, BOOL* lpbDone);

#endif /* CNETWORK_H_ */
