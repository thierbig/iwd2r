// Work on several cores at once, for what the drawing thread waits for.
#pragma once

#include <functional>

namespace platform::parallel {

// How many pieces are worth making: the threads For works with.
int Width();

// work(0) to work(count - 1), each once, in any order and at the same time;
// back when all are done. work must not throw. While another For runs, and
// inside one, the caller does them all itself.
void For(int count, const std::function<void(int)>& work);

}
