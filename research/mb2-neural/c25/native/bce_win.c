/* Win32 platform layer for the BCE Studio setup executable. */
#include "bce_core.h"
#include "bce_lifecycle_win.h"

#include <windows.h>

#include <stdlib.h>
#include <string.h>

struct bce_dir_handle {
    HANDLE handle;
    WIN32_FIND_DATAW data;
    int first;
    int finished;
};

static int to_wide(const char *utf8, wchar_t *out, size_t cap) {
    int n;
    if (utf8 == NULL || cap == 0) return -1;
    n = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, utf8, -1, out, (int)cap);
    return n > 0 ? 0 : -1;
}

static int from_wide(const wchar_t *wide, char *out, size_t cap) {
    int n;
    if (wide == NULL || cap == 0) return -1;
    n = WideCharToMultiByte(CP_UTF8, 0, wide, -1, out, (int)cap, NULL, NULL);
    return n > 0 ? 0 : -1;
}

int bce_utf8_to_wide(const char *utf8, wchar_t *out, size_t cap) { return to_wide(utf8, out, cap); }
int bce_wide_to_utf8(const wchar_t *wide, char *out, size_t cap) { return from_wide(wide, out, cap); }

/* Cooperative containment preflight. Only canonical local drive paths.
 * Not a defense against hostile concurrent path replacement. */
static int safe_path(wchar_t *path, int missing_leaf) {
    size_t i, n = wcslen(path);
    DWORD attr;
    if (n < 3 || !((path[0] >= L'A' && path[0] <= L'Z') ||
                   (path[0] >= L'a' && path[0] <= L'z')) ||
        path[1] != L':' || (path[2] != L'\\' && path[2] != L'/')) return 0;
    for (i = 2; i < n; ++i) if (path[i] == L'/') path[i] = L'\\';
    for (i = 3; i <= n; ++i) {
        if (path[i] == L'\\' || path[i] == 0) {
            wchar_t saved = path[i];
            size_t start = i;
            while (start > 3 && path[start-1] != L'\\') --start;
            if (i == start || path[i-1] == L'.' || path[i-1] == L' ') return 0;
            path[i] = 0;
            attr = GetFileAttributesW(path);
            DWORD error = attr == INVALID_FILE_ATTRIBUTES ? GetLastError() : 0;
            path[i] = saved;
            if (attr == INVALID_FILE_ATTRIBUTES)
                return i == n && missing_leaf && error == ERROR_FILE_NOT_FOUND;
            if (attr & FILE_ATTRIBUTE_REPARSE_POINT) return 0;
            if (i < n && !(attr & FILE_ATTRIBUTE_DIRECTORY)) return 0;
        } else if (path[i] == L':' || path[i] == L'*' || path[i] == L'?' ||
                   path[i] == L'"' || path[i] == L'<' || path[i] == L'>' ||
                   path[i] == L'|' || path[i] < 32) return 0;
    }
    return 1;
}

static int win_mkdir(const char *path) {
    wchar_t wide[BCE_MAX_PATH];
    if (to_wide(path, wide, BCE_MAX_PATH) != 0 || !safe_path(wide, 1)) return -1;
    if (CreateDirectoryW(wide, NULL)) return 0;
    if (GetLastError() == ERROR_ALREADY_EXISTS) {
        DWORD attributes = GetFileAttributesW(wide);
        if (attributes != INVALID_FILE_ATTRIBUTES && (attributes & FILE_ATTRIBUTE_DIRECTORY)) return 1;
    }
    return -1;
}

static int win_stat(const char *path, int *is_dir, unsigned long long *size) {
    wchar_t wide[BCE_MAX_PATH];
    WIN32_FILE_ATTRIBUTE_DATA data;
    if (to_wide(path, wide, BCE_MAX_PATH) != 0 || !safe_path(wide, 0)) return -1;
    if (!GetFileAttributesExW(wide, GetFileExInfoStandard, &data)) return -1;
    if (is_dir != NULL) *is_dir = (data.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) ? 1 : 0;
    if (size != NULL) {
        *size = ((unsigned long long)data.nFileSizeHigh << 32) | data.nFileSizeLow;
    }
    return 0;
}

static FILE *win_fopen_read(const char *path) {
    wchar_t wide[BCE_MAX_PATH];
    if (to_wide(path, wide, BCE_MAX_PATH) != 0 || !safe_path(wide, 0)) return NULL;
    return bce_native_checked_read(wide);
}

static FILE *win_fopen_write(const char *path) {
    wchar_t wide[BCE_MAX_PATH];
    if (to_wide(path, wide, BCE_MAX_PATH) != 0 || !safe_path(wide, 1)) return NULL;
    return _wfopen(wide, L"wbx");
}

static int win_unlink(const char *path) {
    wchar_t wide[BCE_MAX_PATH];
    if (to_wide(path, wide, BCE_MAX_PATH) != 0 || !safe_path(wide, 0)) return -1;
    return DeleteFileW(wide) ? 0 : -1;
}

static int win_rmdir(const char *path) {
    wchar_t wide[BCE_MAX_PATH];
    if (to_wide(path, wide, BCE_MAX_PATH) != 0 || !safe_path(wide, 0)) return -1;
    return RemoveDirectoryW(wide) ? 0 : -1;
}

static bce_dir_handle *win_dir_open(const char *path) {
    wchar_t wide[BCE_MAX_PATH];
    wchar_t pattern[BCE_MAX_PATH + 8];
    bce_dir_handle *handle;
    if (to_wide(path, wide, BCE_MAX_PATH) != 0 || !safe_path(wide, 0)) return NULL;
    if (wcslen(wide) + 3 >= BCE_MAX_PATH) return NULL;
    wcscpy(pattern, wide);
    if (pattern[wcslen(pattern) - 1] != L'\\' && pattern[wcslen(pattern) - 1] != L'/') {
        wcscat(pattern, L"\\");
    }
    wcscat(pattern, L"*");
    handle = (bce_dir_handle *)calloc(1, sizeof(*handle));
    if (handle == NULL) return NULL;
    handle->handle = FindFirstFileW(pattern, &handle->data);
    if (handle->handle == INVALID_HANDLE_VALUE) {
        free(handle);
        return NULL;
    }
    handle->first = 1;
    return handle;
}

static int win_dir_next(bce_dir_handle *handle, char *name, size_t cap, int *is_dir) {
    if (handle == NULL || handle->finished) return 0;
    if (!handle->first) {
        if (!FindNextFileW(handle->handle, &handle->data)) {
            DWORD error = GetLastError();
            handle->finished = 1;
            return error == ERROR_NO_MORE_FILES ? 0 : -1;
        }
    }
    handle->first = 0;
    if (handle->data.dwFileAttributes & FILE_ATTRIBUTE_REPARSE_POINT) return -1;
    if (from_wide(handle->data.cFileName, name, cap) != 0) return -1;
    *is_dir = (handle->data.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) ? 1 : 0;
    return 1;
}

static void win_dir_close(bce_dir_handle *handle) {
    if (handle == NULL) return;
    if (handle->handle != INVALID_HANDLE_VALUE) FindClose(handle->handle);
    free(handle);
}

static int win_rename(const char *from, const char *to) {
    wchar_t a[BCE_MAX_PATH], b[BCE_MAX_PATH];
    if (to_wide(from, a, BCE_MAX_PATH) != 0 || to_wide(to, b, BCE_MAX_PATH) != 0) return -1;
    if (!safe_path(a, 0) || !safe_path(b, 1)) return -1;
    return MoveFileExW(a, b, 0) ? 0 : -1;
}

const bce_platform BCE_PLATFORM = {
    win_mkdir, win_stat, win_fopen_read, win_fopen_write, win_unlink,
    win_rmdir, win_dir_open, win_dir_next, win_dir_close, win_rename};
