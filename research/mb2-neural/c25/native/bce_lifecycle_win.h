#ifndef BCE_LIFECYCLE_WIN_H
#define BCE_LIFECYCLE_WIN_H
#include <windows.h>
#include <stdio.h>
HANDLE bce_native_lease(const wchar_t *path);
HANDLE bce_native_pin_directory(const wchar_t *path);
FILE *bce_native_checked_read(const wchar_t *path);
HANDLE bce_native_new_stage(const wchar_t *root, const char *digest, wchar_t *out, size_t cap);
#endif
