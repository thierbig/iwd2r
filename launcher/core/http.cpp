#include "launcher/core/http.h"

#include "launcher/core/files.h"

#include <cstdlib>
#include <mutex>

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <winhttp.h>

#include <algorithm>
#include <atomic>
#include <chrono>
#include <string>
#include <thread>
#else
#include <dlfcn.h>
#endif

namespace launcher {

namespace {

    // A server sees this name and nothing about the player.
    constexpr char kAgent[] = "game-launcher";
    constexpr int kConnectSeconds = 20;
    constexpr int kSilentSeconds = 30; // without a byte: the connection is dead
    constexpr int kPostSeconds = 10;

    // "1000-1999", "1000-" for everything from there, or nothing for the
    // whole file.
    std::string Range(uint64_t from, uint64_t count)
    {
        if (from == 0 && count == 0)
            return {};
        return std::to_string(from) + "-" + (count == 0 ? std::string() : std::to_string(from + count - 1));
    }

    // The start in "bytes 1000-1999/5000".
    uint64_t RangeStart(const std::string& range)
    {
        const size_t digits = range.find_first_of("0123456789");
        return digits == std::string::npos ? 0 : std::strtoull(range.c_str() + digits, nullptr, 10);
    }

}

#ifdef _WIN32

namespace {

    class Handle {
    public:
        explicit Handle(HINTERNET handle)
            : m_handle(handle)
        {
        }
        ~Handle() { Close(); }
        Handle(const Handle&) = delete;
        Handle& operator=(const Handle&) = delete;
        HINTERNET get() const { return m_handle; }
        // Also ends what another thread is waiting for on this handle.
        void Close()
        {
            if (const HINTERNET handle = m_handle.exchange(nullptr))
                WinHttpCloseHandle(handle);
        }

    private:
        std::atomic<HINTERNET> m_handle;
    };

    // Closes the request as soon as the player stops: its calls only come
    // back with an answer or after the long silence.
    class StopWatch {
    public:
        StopWatch(Handle& request, const Job& job)
            : m_thread([this, &request, &job] {
                while (!m_done) {
                    if (job.Stopping()) {
                        request.Close();
                        return;
                    }
                    std::this_thread::sleep_for(std::chrono::milliseconds(50));
                }
            })
        {
        }
        ~StopWatch()
        {
            m_done = true;
            m_thread.join();
        }
        StopWatch(const StopWatch&) = delete;
        StopWatch& operator=(const StopWatch&) = delete;

    private:
        std::atomic<bool> m_done { false };
        std::thread m_thread; // the last member: it uses the others
    };

    std::string ErrorText(DWORD error)
    {
        switch (error) {
        case ERROR_WINHTTP_NAME_NOT_RESOLVED:
            return "the address wasn't found";
        case ERROR_WINHTTP_CANNOT_CONNECT:
            return "no connection";
        case ERROR_WINHTTP_TIMEOUT:
            return "no answer";
        case ERROR_WINHTTP_CONNECTION_ERROR:
            return "the connection broke off";
        case ERROR_WINHTTP_SECURE_FAILURE:
            return "the secure connection failed";
        default:
            return "error " + std::to_string(error);
        }
    }

    std::wstring Header(HINTERNET request, DWORD which)
    {
        wchar_t text[256];
        DWORD size = sizeof(text);
        if (!WinHttpQueryHeaders(request, which, WINHTTP_HEADER_NAME_BY_INDEX, text, &size, WINHTTP_NO_HEADER_INDEX))
            return {};
        return std::wstring(text, size / sizeof(wchar_t));
    }

    class WinHttp : public Http {
    public:
        HttpEnd Get(const std::string& url, uint64_t from, HttpSink& sink, const Job& job, uint64_t count) override
        {
            HttpEnd end;
            const auto failed = [&end] {
                end.error = ErrorText(GetLastError());
                return end;
            };
            const std::wstring wide = FromUtf8(url).native();
            URL_COMPONENTS parts = {};
            parts.dwStructSize = sizeof(parts);
            parts.dwHostNameLength = parts.dwUrlPathLength = parts.dwExtraInfoLength = static_cast<DWORD>(-1);
            if (!WinHttpCrackUrl(wide.c_str(), 0, 0, &parts))
                return failed();
            const std::wstring host(parts.lpszHostName, parts.dwHostNameLength);
            const std::wstring path = std::wstring(parts.lpszUrlPath, parts.dwUrlPathLength) + std::wstring(parts.lpszExtraInfo, parts.dwExtraInfoLength);

            const Handle session(WinHttpOpen(FromUtf8(kAgent).c_str(), WINHTTP_ACCESS_TYPE_AUTOMATIC_PROXY, WINHTTP_NO_PROXY_NAME, WINHTTP_NO_PROXY_BYPASS, 0));
            if (session.get() == nullptr)
                return failed();
            WinHttpSetTimeouts(session.get(), kConnectSeconds * 1000, kConnectSeconds * 1000, kSilentSeconds * 1000, kSilentSeconds * 1000);
            const Handle connection(WinHttpConnect(session.get(), host.c_str(), parts.nPort, 0));
            if (connection.get() == nullptr)
                return failed();
            // Redirections are followed, but never from https to http.
            Handle request(WinHttpOpenRequest(connection.get(), L"GET", path.c_str(), nullptr, WINHTTP_NO_REFERER, WINHTTP_DEFAULT_ACCEPT_TYPES, parts.nScheme == INTERNET_SCHEME_HTTPS ? WINHTTP_FLAG_SECURE : 0));
            if (request.get() == nullptr)
                return failed();
            const StopWatch watch(request, job);
            if (const std::string part = Range(from, count); !part.empty()) {
                const std::wstring range = FromUtf8("Range: bytes=" + part).native();
                WinHttpAddRequestHeaders(request.get(), range.c_str(), static_cast<DWORD>(-1), WINHTTP_ADDREQ_FLAG_ADD);
            }
            if (!WinHttpSendRequest(request.get(), WINHTTP_NO_ADDITIONAL_HEADERS, 0, WINHTTP_NO_REQUEST_DATA, 0, 0, 0) || !WinHttpReceiveResponse(request.get(), nullptr))
                return failed();
            end.status = std::atoi(ToUtf8(stdfs::path(Header(request.get(), WINHTTP_QUERY_STATUS_CODE))).c_str());
            const uint64_t start = end.status == 206 ? RangeStart(ToUtf8(stdfs::path(Header(request.get(), WINHTTP_QUERY_CONTENT_RANGE)))) : 0;
            if (!sink.Begin(end.status, start))
                return end;
            // A server that goes away in the middle looks like the end.
            const std::string length = ToUtf8(stdfs::path(Header(request.get(), WINHTTP_QUERY_CONTENT_LENGTH)));
            const uint64_t announced = std::strtoull(length.c_str(), nullptr, 10);
            uint64_t received = 0;
            std::string block(64 * 1024, '\0');
            while (!job.Stopping()) {
                // Only what is there: a read waits until its block is full.
                DWORD there = 0;
                DWORD got = 0;
                if (!WinHttpQueryDataAvailable(request.get(), &there)
                    || (there > 0 && !WinHttpReadData(request.get(), block.data(), std::min(there, static_cast<DWORD>(block.size())), &got)))
                    return failed();
                if (got == 0) {
                    end.whole = length.empty() || received == announced;
                    if (!end.whole)
                        end.error = ErrorText(ERROR_WINHTTP_CONNECTION_ERROR);
                    break;
                }
                received += got;
                if (!sink.Write(block.data(), got))
                    break;
            }
            return end;
        }

        HttpEnd Post(const std::string& url, const std::string& json, const Job& job) override
        {
            HttpEnd end;
            const auto failed = [&end] {
                end.error = ErrorText(GetLastError());
                return end;
            };
            const std::wstring wide = FromUtf8(url).native();
            URL_COMPONENTS parts = {};
            parts.dwStructSize = sizeof(parts);
            parts.dwHostNameLength = parts.dwUrlPathLength = parts.dwExtraInfoLength = static_cast<DWORD>(-1);
            if (!WinHttpCrackUrl(wide.c_str(), 0, 0, &parts))
                return failed();
            const std::wstring host(parts.lpszHostName, parts.dwHostNameLength);
            const std::wstring path(parts.lpszUrlPath, parts.dwUrlPathLength);
            const Handle session(WinHttpOpen(FromUtf8(kAgent).c_str(), WINHTTP_ACCESS_TYPE_AUTOMATIC_PROXY, WINHTTP_NO_PROXY_NAME, WINHTTP_NO_PROXY_BYPASS, 0));
            if (session.get() == nullptr)
                return failed();
            constexpr int wait = kPostSeconds * 1000 / 2;
            WinHttpSetTimeouts(session.get(), wait, wait, wait, wait);
            const Handle connection(WinHttpConnect(session.get(), host.c_str(), parts.nPort, 0));
            if (connection.get() == nullptr)
                return failed();
            Handle request(WinHttpOpenRequest(connection.get(), L"POST", path.c_str(), nullptr, WINHTTP_NO_REFERER, WINHTTP_DEFAULT_ACCEPT_TYPES, parts.nScheme == INTERNET_SCHEME_HTTPS ? WINHTTP_FLAG_SECURE : 0));
            if (request.get() == nullptr)
                return failed();
            DWORD without = WINHTTP_DISABLE_COOKIES | WINHTTP_DISABLE_REDIRECTS | WINHTTP_DISABLE_AUTHENTICATION;
            if (!WinHttpSetOption(request.get(), WINHTTP_OPTION_DISABLE_FEATURE, &without, sizeof(without)))
                return failed();
            const StopWatch watch(request, job);
            const DWORD size = static_cast<DWORD>(json.size());
            std::string body = json; // the call takes no const
            if (!WinHttpSendRequest(request.get(), L"Content-Type: application/json", static_cast<DWORD>(-1), body.data(), size, size, 0) || !WinHttpReceiveResponse(request.get(), nullptr))
                return failed();
            end.status = std::atoi(ToUtf8(stdfs::path(Header(request.get(), WINHTTP_QUERY_STATUS_CODE))).c_str());
            end.whole = true;
            return end;
        }
    };

}

std::unique_ptr<Http> RealHttp()
{
    return std::make_unique<WinHttp>();
}

#else

namespace {

    // The few pieces of libcurl's interface used here. The numbers are part
    // of its binary interface and never change.
    struct Curl {
        using Handle = void*;
        enum Option { kNoSignal = 99,
            kFollow = 52,
            kMaxRedirs = 68,
            kConnectTimeout = 78,
            kLowSpeedLimit = 19,
            kLowSpeedTime = 20,
            kNoProgress = 43,
            kPost = 47,
            kPostSize = 60,
            kTimeout = 13,
            kPostFields = 10015,
            kHttpHeader = 10023,
            kWriteData = 10001,
            kUrl = 10002,
            kErrorBuffer = 10010,
            kUserAgent = 10018,
            kHeaderData = 10029,
            kXferInfoData = 10057,
            kProtocolsText = 10318,
            kRedirProtocolsText = 10319,
            kProtocols = 181,
            kRedirProtocols = 182,
            kRange = 10007,
            kWriteFunction = 20011,
            kHeaderFunction = 20079,
            kXferInfoFunction = 20219 };

        int (*globalInit)(long) = nullptr;
        Handle (*easyInit)() = nullptr;
        int (*setopt)(Handle, int, ...) = nullptr;
        int (*perform)(Handle) = nullptr;
        void (*cleanup)(Handle) = nullptr;
        const char* (*strerror)(int) = nullptr;
        void* (*append)(void*, const char*) = nullptr;
        void (*freeList)(void*) = nullptr;
        bool loaded = false;

        template <typename Function>
        bool Load(void* library, Function& function, const char* name)
        {
            function = reinterpret_cast<Function>(::dlsym(library, name));
            return function != nullptr;
        }

        Curl()
        {
            for (const char* name : { "libcurl.so.4", "libcurl-gnutls.so.4", "/usr/lib/libcurl.4.dylib", "libcurl.4.dylib" }) {
                void* const library = ::dlopen(name, RTLD_NOW | RTLD_LOCAL);
                if (library == nullptr)
                    continue;
                loaded = Load(library, globalInit, "curl_global_init") && Load(library, easyInit, "curl_easy_init") && Load(library, setopt, "curl_easy_setopt")
                    && Load(library, perform, "curl_easy_perform") && Load(library, cleanup, "curl_easy_cleanup") && Load(library, strerror, "curl_easy_strerror")
                    && Load(library, append, "curl_slist_append") && Load(library, freeList, "curl_slist_free_all")
                    && globalInit(3) == 0;
                if (loaded)
                    return;
            }
        }
    };

    struct Transfer {
        HttpSink& sink;
        const Job& job;
        int status = 0;
        uint64_t start = 0;
        bool begun = false;
        bool refused = false; // by the sink
    };

    size_t OnHeader(char* data, size_t one, size_t size, void* user)
    {
        Transfer& transfer = *static_cast<Transfer*>(user);
        const std::string line(data, one * size);
        // Every answer on the way starts with this line, redirections too.
        if (StartsWithNoCase(line, "HTTP/")) {
            const size_t space = line.find(' ');
            transfer.status = space == std::string::npos ? 0 : std::atoi(line.c_str() + space);
            transfer.start = 0;
        } else if (StartsWithNoCase(line, "Content-Range:")) {
            transfer.start = RangeStart(line);
        }
        return one * size;
    }

    bool Begin(Transfer& transfer)
    {
        if (!transfer.begun) {
            transfer.begun = true;
            transfer.refused = !transfer.sink.Begin(transfer.status, transfer.start);
        }
        return !transfer.refused;
    }

    size_t OnData(char* data, size_t one, size_t size, void* user)
    {
        Transfer& transfer = *static_cast<Transfer*>(user);
        if (!Begin(transfer))
            return 0;
        if (!transfer.sink.Write(data, one * size)) {
            transfer.refused = true;
            return 0;
        }
        return one * size;
    }

    // Called at least once a second, so that a stop works while nothing
    // comes in.
    int OnProgress(void* user, long long, long long, long long, long long)
    {
        return static_cast<Transfer*>(user)->job.Stopping() ? 1 : 0;
    }

    // What comes back is of no use, so the first byte of it ends the transfer.
    class NoSink : public HttpSink {
    public:
        bool Begin(int, uint64_t) override { return true; }
        bool Write(const char*, size_t) override { return false; }
    };

    const Curl& Library()
    {
        static const Curl curl;
        return curl;
    }

    // Never from https to http, and never to anything else. The two ways to
    // say it: since libcurl 7.85, and before it.
    void OnlyWeb(const Curl& curl, Curl::Handle handle, const std::string& url)
    {
        const bool secure = StartsWithNoCase(url, "https:");
        const char* const protocols = secure ? "https" : "http,https";
        if (curl.setopt(handle, Curl::kProtocolsText, protocols) != 0 || curl.setopt(handle, Curl::kRedirProtocolsText, protocols) != 0) {
            curl.setopt(handle, Curl::kProtocols, secure ? 2L : 3L);
            curl.setopt(handle, Curl::kRedirProtocols, secure ? 2L : 3L);
        }
    }

    class CurlHttp : public Http {
    public:
        HttpEnd Get(const std::string& url, uint64_t from, HttpSink& sink, const Job& job, uint64_t count) override
        {
            const Curl& curl = Library();
            HttpEnd end;
            if (!curl.loaded) {
                end.error = "the library libcurl is missing on this system";
                return end;
            }
            const Curl::Handle handle = curl.easyInit();
            if (handle == nullptr) {
                end.error = "libcurl doesn't start";
                return end;
            }
            Transfer transfer { sink, job };
            char error[256] = "";
            const std::string range = Range(from, count);
            curl.setopt(handle, Curl::kUrl, url.c_str());
            curl.setopt(handle, Curl::kUserAgent, kAgent);
            curl.setopt(handle, Curl::kNoSignal, 1L);
            curl.setopt(handle, Curl::kFollow, 1L);
            curl.setopt(handle, Curl::kMaxRedirs, 10L);
            OnlyWeb(curl, handle, url);
            curl.setopt(handle, Curl::kConnectTimeout, static_cast<long>(kConnectSeconds));
            curl.setopt(handle, Curl::kLowSpeedLimit, 1L);
            curl.setopt(handle, Curl::kLowSpeedTime, static_cast<long>(kSilentSeconds));
            curl.setopt(handle, Curl::kErrorBuffer, error);
            curl.setopt(handle, Curl::kHeaderFunction, &OnHeader);
            curl.setopt(handle, Curl::kHeaderData, &transfer);
            curl.setopt(handle, Curl::kWriteFunction, &OnData);
            curl.setopt(handle, Curl::kWriteData, &transfer);
            curl.setopt(handle, Curl::kNoProgress, 0L);
            curl.setopt(handle, Curl::kXferInfoFunction, &OnProgress);
            curl.setopt(handle, Curl::kXferInfoData, &transfer);
            if (!range.empty())
                curl.setopt(handle, Curl::kRange, range.c_str());
            const int code = curl.perform(handle);
            end.status = transfer.status;
            if (code == 0) {
                // An answer without a body has not begun yet.
                end.whole = Begin(transfer);
            } else if (!transfer.refused && !job.Stopping()) {
                end.error = *error != '\0' ? error : curl.strerror(code);
            }
            curl.cleanup(handle);
            return end;
        }

        HttpEnd Post(const std::string& url, const std::string& json, const Job& job) override
        {
            const Curl& curl = Library();
            HttpEnd end;
            const Curl::Handle handle = curl.loaded ? curl.easyInit() : nullptr;
            if (handle == nullptr) {
                end.error = "libcurl doesn't start";
                return end;
            }
            NoSink nothing;
            Transfer transfer { nothing, job };
            // Without the second line libcurl first asks whether it may send.
            void* const headers = curl.append(curl.append(nullptr, "Content-Type: application/json"), "Expect:");
            curl.setopt(handle, Curl::kUrl, url.c_str());
            curl.setopt(handle, Curl::kUserAgent, kAgent);
            curl.setopt(handle, Curl::kNoSignal, 1L);
            curl.setopt(handle, Curl::kFollow, 0L);
            OnlyWeb(curl, handle, url);
            curl.setopt(handle, Curl::kPost, 1L);
            curl.setopt(handle, Curl::kPostFields, json.c_str());
            curl.setopt(handle, Curl::kPostSize, static_cast<long>(json.size()));
            curl.setopt(handle, Curl::kHttpHeader, headers);
            curl.setopt(handle, Curl::kTimeout, static_cast<long>(kPostSeconds));
            curl.setopt(handle, Curl::kHeaderFunction, &OnHeader);
            curl.setopt(handle, Curl::kHeaderData, &transfer);
            curl.setopt(handle, Curl::kWriteFunction, &OnData);
            curl.setopt(handle, Curl::kWriteData, &transfer);
            curl.setopt(handle, Curl::kNoProgress, 0L);
            curl.setopt(handle, Curl::kXferInfoFunction, &OnProgress);
            curl.setopt(handle, Curl::kXferInfoData, &transfer);
            const int code = curl.perform(handle);
            end.status = transfer.status;
            end.whole = code == 0 || transfer.refused;
            if (!end.whole)
                end.error = curl.strerror(code);
            curl.cleanup(handle);
            curl.freeList(headers);
            return end;
        }
    };

}

std::unique_ptr<Http> RealHttp()
{
    return std::make_unique<CurlHttp>();
}

#endif

}
