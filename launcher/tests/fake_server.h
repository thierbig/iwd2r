// A web server on this computer for the download tests: it serves what a
// test gives it and misbehaves as asked. Nothing leaves the machine.
#pragma once

#include <atomic>
#include <cstdint>
#include <map>
#include <mutex>
#include <string>
#include <thread>
#include <vector>

namespace launcher_tests {

struct Served {
    std::string data;
    int status = 200;
    bool ranges = true; // answers "Range:"; the whole file comes otherwise
    bool sayLength = true; // Content-Length
    int64_t cutAfter = -1; // ends the connection after this many bytes
    int cuts = 1000; // how many times it does so
    int slowMs = 0; // waits this long between 16 KB blocks
    std::string redirect = {}; // another path, with status 302
    int64_t damageAt = -1; // changes this byte
    int damages = 0; // how many times it does so
};

class FakeServer {
public:
    FakeServer();
    ~FakeServer();
    FakeServer(const FakeServer&) = delete;
    FakeServer& operator=(const FakeServer&) = delete;

    void Serve(const std::string& path, const Served& served);
    std::string Url(const std::string& path) const { return "http://127.0.0.1:" + std::to_string(m_port) + path; }
    // What was asked for: "/file", "/file from 1000", "/file from 0 to 99",
    // "POST /file".
    std::vector<std::string> Asked();
    std::string LastHead(); // the last question as it came
    std::string LastBody(); // and what was sent with it

private:
    void Run();
    void Answer(intptr_t client);

    intptr_t m_socket = -1;
    int m_port = 0;
    std::atomic<bool> m_stop { false };
    std::thread m_thread;
    std::mutex m_mutex;
    std::map<std::string, Served> m_files;
    std::vector<std::string> m_asked;
    std::string m_head;
    std::string m_body;
};

}
