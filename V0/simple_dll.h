#pragma once

#ifdef SIMPLEDLL_EXPORTS
#define SIMPLEDLL_API __declspec(dllexport)
#else
#define SIMPLEDLL_API __declspec(dllimport)
#endif

// Function to add two integers
extern "C" SIMPLEDLL_API int add(int a, int b);
