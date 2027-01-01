// Stands in for innoextract: what an installer "holds" lies in the folder
// "<installer>.holds" beside it. Without that folder the .bin is missing.
#include <chrono>
#include <cstdio>
#include <filesystem>
#include <string>
#include <thread>

namespace fs = std::filesystem;

int main(int argc, char** argv)
{
    std::string to;
    for (int i = 1; i + 1 < argc; ++i) {
        if (std::string(argv[i]) == "--output-dir")
            to = argv[i + 1];
    }
    if (to.empty())
        return 9;
    const fs::path installer = fs::path(argv[argc - 1]);
    fs::path holds = installer;
    holds += ".holds";
    std::error_code ec;
    if (!fs::is_directory(holds)) {
        std::printf("Could not open slice\n");
        return 1;
    }
    fs::copy(holds, fs::path(to), fs::copy_options::recursive, ec);
    if (fs::exists(holds / "slow"))
        std::this_thread::sleep_for(std::chrono::seconds(60));
    return ec ? 2 : 0;
}
