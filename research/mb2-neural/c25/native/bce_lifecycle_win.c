/* Native lifecycle primitives. Draft: caller must validate root ownership
 * and retain lease and directory handles throughout the transaction. */
#include "bce_core.h"
#include <windows.h>
#include <wchar.h>
#include <stdio.h>
#include <io.h>
#include <fcntl.h>
#include <stdint.h>

static int ordinary(HANDLE h, int directory) {
    BY_HANDLE_FILE_INFORMATION info;
    if (h == INVALID_HANDLE_VALUE || !GetFileInformationByHandle(h, &info)) return 0;
    if (info.dwFileAttributes & FILE_ATTRIBUTE_REPARSE_POINT) return 0;
    if (!!(info.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) != !!directory) return 0;
    return directory || info.nNumberOfLinks == 1;
}

/* Deny write/delete sharing while the lease is held. Persistent file;
 * process termination releases the kernel handle. Never delete the lease. */
HANDLE bce_native_lease(const wchar_t *path) {
    HANDLE h = CreateFileW(path, GENERIC_READ | GENERIC_WRITE, 0, NULL,
        OPEN_ALWAYS, FILE_FLAG_OPEN_REPARSE_POINT, NULL);
    if (!ordinary(h, 0)) {
        if (h != INVALID_HANDLE_VALUE) CloseHandle(h);
        return INVALID_HANDLE_VALUE;
    }
    return h;
}

/* Pin a directory against cooperative rename/deletion. Caller must pin
 * every ancestor separately; this does not authenticate the root. */
HANDLE bce_native_pin_directory(const wchar_t *path) {
    HANDLE h = CreateFileW(path, FILE_READ_ATTRIBUTES,
        FILE_SHARE_READ | FILE_SHARE_WRITE, NULL, OPEN_EXISTING,
        FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OPEN_REPARSE_POINT, NULL);
    if (!ordinary(h, 1)) {
        if (h != INVALID_HANDLE_VALUE) CloseHandle(h);
        return INVALID_HANDLE_VALUE;
    }
    return h;
}

/* Read through the checked handle, not a second path open. */
FILE *bce_native_checked_read(const wchar_t *path) {
    HANDLE h = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ, NULL,
        OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT, NULL);
    int fd;
    FILE *f;
    if (!ordinary(h, 0)) {
        if (h != INVALID_HANDLE_VALUE) CloseHandle(h);
        return NULL;
    }
    fd = _open_osfhandle((intptr_t)h, _O_RDONLY | _O_BINARY);
    if (fd < 0) { CloseHandle(h); return NULL; }
    f = _fdopen(fd, "rb");
    if (!f) _close(fd);
    return f;
}

/* Create only; an existing stage is never adopted or deleted.
 * Digest must come from independently trusted package metadata.
 * A failed pin leaves the directory for explicit recovery. */
HANDLE bce_native_new_stage(const wchar_t *root, const char *digest,
                            wchar_t *out, size_t cap) {
    size_t i, n;
    if (!root || !digest || !out || !cap) return INVALID_HANDLE_VALUE;
    for (i = 0; i < 64; ++i) {
        char c = digest[i];
        if (!((c >= '0' && c <= '9') || (c >= 'a' && c <= 'f')))
            return INVALID_HANDLE_VALUE;
    }
    if (digest[64]) return INVALID_HANDLE_VALUE;
    n = wcslen(root);
    if (!n || n >= cap || cap - n < 73) return INVALID_HANDLE_VALUE;
    wcscpy(out, root);
    wcscat(out, L"\\.stage-");
    n = wcslen(out);
    for (i = 0; i < 64; ++i) out[n+i] = (wchar_t)digest[i];
    out[n+64] = 0;
    if (!CreateDirectoryW(out, NULL)) return INVALID_HANDLE_VALUE;
    return bce_native_pin_directory(out);
}
