#include "launcher/tests/fake_server.h"

#include <algorithm>
#include <chrono>
#include <cstdlib>
#include <stdexcept>

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <winsock2.h>
#include <ws2tcpip.h>
#else
#include <netinet/in.h>
#include <poll.h>
#include <sys/socket.h>
#include <unistd.h>
#endif

namespace launcher_tests {

namespace {

#ifdef _WIN32
    using Socket = SOCKET;
    void CloseSocket(intptr_t socket) { closesocket(static_cast<Socket>(socket)); }
    int Poll(intptr_t socket, int ms)
    {
        WSAPOLLFD wait = { static_cast<Socket>(socket), POLLRDNORM, 0 };
        return WSAPoll(&wait, 1, ms);
    }
    constexpr int kSendFlags = 0;
    using Size = int;
#else
    using Socket = int;
    void CloseSocket(intptr_t socket) { ::close(static_cast<Socket>(socket)); }
    int Poll(intptr_t socket, int ms)
    {
        pollfd wait = { static_cast<Socket>(socket), POLLIN, 0 };
        return ::poll(&wait, 1, ms);
    }
    constexpr int kSendFlags = MSG_NOSIGNAL;
    using Size = size_t;
#endif

    bool Send(intptr_t socket, const char* data, size_t size)
    {
        while (size > 0) {
            const auto sent = ::send(static_cast<Socket>(socket), data, static_cast<Size>(size), kSendFlags);
            if (sent <= 0)
                return false;
            data += sent;
            size -= static_cast<size_t>(sent);
        }
        return true;
    }

}

FakeServer::FakeServer()
{
#ifdef _WIN32
    static const int started = [] {
        WSADATA data;
        return WSAStartup(MAKEWORD(2, 2), &data);
    }();
    (void)started;
#endif
    m_socket = static_cast<intptr_t>(::socket(AF_INET, SOCK_STREAM, 0));
    sockaddr_in address = {};
    address.sin_family = AF_INET;
    address.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    socklen_t size = sizeof(address);
    if (::bind(static_cast<Socket>(m_socket), reinterpret_cast<sockaddr*>(&address), size) != 0 || ::listen(static_cast<Socket>(m_socket), 8) != 0
        || ::getsockname(static_cast<Socket>(m_socket), reinterpret_cast<sockaddr*>(&address), &size) != 0)
        throw std::runtime_error("no local server");
    m_port = ntohs(address.sin_port);
    m_thread = std::thread([this] { Run(); });
}

FakeServer::~FakeServer()
{
    m_stop = true;
    m_thread.join();
    CloseSocket(m_socket);
}

void FakeServer::Serve(const std::string& path, const Served& served)
{
    const std::lock_guard<std::mutex> guard(m_mutex);
    m_files[path] = served;
}

std::vector<std::string> FakeServer::Asked()
{
    const std::lock_guard<std::mutex> guard(m_mutex);
    return m_asked;
}

std::string FakeServer::LastHead()
{
    const std::lock_guard<std::mutex> guard(m_mutex);
    return m_head;
}

std::string FakeServer::LastBody()
{
    const std::lock_guard<std::mutex> guard(m_mutex);
    return m_body;
}

void FakeServer::Run()
{
    while (!m_stop) {
        if (Poll(m_socket, 50) <= 0)
            continue;
        const intptr_t client = static_cast<intptr_t>(::accept(static_cast<Socket>(m_socket), nullptr, nullptr));
        if (client < 0)
            continue;
        Answer(client);
        CloseSocket(client);
    }
}

void FakeServer::Answer(intptr_t client)
{
    std::string head;
    char block[2048];
    while (head.find("\r\n\r\n") == std::string::npos) {
        if (Poll(client, 5000) <= 0)
            return;
        const auto got = ::recv(static_cast<Socket>(client), block, sizeof(block), 0);
        if (got <= 0)
            return;
        head.append(block, static_cast<size_t>(got));
    }
    const bool post = head.compare(0, 5, "POST ") == 0;
    std::string body = head.substr(head.find("\r\n\r\n") + 4);
    head.resize(head.size() - body.size());
    const size_t length = head.find("Content-Length: ");
    const size_t whole = length == std::string::npos ? 0 : std::strtoul(head.c_str() + length + 16, nullptr, 10);
    while (body.size() < whole) {
        if (Poll(client, 5000) <= 0)
            return;
        const auto got = ::recv(static_cast<Socket>(client), block, sizeof(block), 0);
        if (got <= 0)
            return;
        body.append(block, static_cast<size_t>(got));
    }
    const size_t space = post ? 5 : 4;
    const std::string path = head.substr(space, head.find(' ', space) - space);
    const size_t range = head.find("Range: bytes=");
    char* dash = nullptr;
    const uint64_t from = range == std::string::npos ? 0 : std::strtoull(head.c_str() + range + 13, &dash, 10);
    const uint64_t to = dash != nullptr && *dash == '-' ? std::strtoull(dash + 1, nullptr, 10) : 0; // 0: to the end

    Served served;
    bool cut = false;
    {
        const std::lock_guard<std::mutex> guard(m_mutex);
        m_head = head;
        m_body = body;
        m_asked.push_back((post ? "POST " : "") + path + (from > 0 || to > 0 ? " from " + std::to_string(from) : std::string()) + (to > 0 ? " to " + std::to_string(to) : std::string()));
        const auto it = m_files.find(path);
        if (it == m_files.end())
            served.status = 404;
        else
            served = it->second;
        cut = served.cutAfter >= 0 && served.cuts > 0;
        if (cut)
            --it->second.cuts;
        if (served.damages > 0 && served.damageAt >= 0) {
            --it->second.damages;
            served.data[static_cast<size_t>(served.damageAt)] ^= 1;
        }
    }
    if (!served.redirect.empty())
        served.status = 302;
    std::string data = std::move(served.data);
    std::string answer = "HTTP/1.1 " + std::to_string(served.status) + " x\r\nConnection: close\r\n";
    if (served.status == 302)
        answer += "Location: " + served.redirect + "\r\n";
    if (served.status == 200 && served.ranges && (from > 0 || to > 0)) {
        if (from >= data.size()) {
            answer = "HTTP/1.1 416 x\r\nConnection: close\r\n";
            data.clear();
        } else {
            answer = "HTTP/1.1 206 x\r\nConnection: close\r\nContent-Range: bytes " + std::to_string(from) + "-" + std::to_string(to > 0 ? to : data.size() - 1) + "/" + std::to_string(data.size()) + "\r\n";
            data = data.substr(from, to > 0 ? to - from + 1 : std::string::npos);
        }
    }
    if (served.sayLength)
        answer += "Content-Length: " + std::to_string(data.size()) + "\r\n";
    answer += "\r\n";
    if (cut)
        data = data.substr(0, static_cast<size_t>(served.cutAfter));
    if (!Send(client, answer.data(), answer.size()))
        return;
    for (size_t at = 0; at < data.size() && !m_stop; at += 16384) {
        if (!Send(client, data.data() + at, std::min<size_t>(16384, data.size() - at)))
            return;
        if (served.slowMs > 0)
            std::this_thread::sleep_for(std::chrono::milliseconds(served.slowMs));
    }
}

}
