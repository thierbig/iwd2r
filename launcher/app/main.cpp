#include "launcher/core/system.h"
#include "launcher/core/unattended.h"

#include <cstring>

int main(int argc, char** argv)
{
    if (argc == 3 && std::strcmp(argv[1], "--unattended") == 0)
        return launcher::RunUnattended(argv[2], *launcher::RealSystem());
    return 2;
}
