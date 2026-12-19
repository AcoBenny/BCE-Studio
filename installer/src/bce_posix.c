/* POSIX platform layer: used only by the local test harness, never shipped. */
#define _DEFAULT_SOURCE 1
#include "bce_core.h"

#include <dirent.h>
#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <unistd.h>

struct bce_dir_handle {
    DIR *dir;
};

static int posix_mkdir(const char *path) {
    if (mkdir(path, 0777) == 0) return 0;
    if (errno == EEXIST) {
        struct stat st;
        if (stat(path, &st) == 0 && S_ISDIR(st.st_mode)) return 1;
    }
    return -1;
}

static int posix_stat(const char *path, int *is_dir, unsigned long long *size) {
    struct stat st;
    if (stat(path, &st) != 0) return -1;
    if (is_dir != NULL) *is_dir = S_ISDIR(st.st_mode) ? 1 : 0;
    if (size != NULL) *size = (unsigned long long)st.st_size;
    return 0;
}

static FILE *posix_fopen_write(const char *path) { return fopen(path, "wb"); }
static int posix_unlink(const char *path) { return unlink(path); }
static int posix_rmdir(const char *path) { return rmdir(path); }
static int posix_rename(const char *from, const char *to) { return rename(from, to); }

static bce_dir_handle *posix_dir_open(const char *path) {
    DIR *dir = opendir(path);
    bce_dir_handle *handle;
    if (dir == NULL) return NULL;
    handle = (bce_dir_handle *)calloc(1, sizeof(*handle));
    if (handle == NULL) {
        closedir(dir);
        return NULL;
    }
    handle->dir = dir;
    return handle;
}

static int posix_dir_next(bce_dir_handle *handle, char *name, size_t cap, int *is_dir) {
    struct dirent *entry;
    if (handle == NULL) return -1;
    entry = readdir(handle->dir);
    if (entry == NULL) return 0;
    if (strlen(entry->d_name) + 1 > cap) return -1;
    strcpy(name, entry->d_name);
    if (entry->d_type == DT_DIR) *is_dir = 1;
    else if (entry->d_type == DT_UNKNOWN) {
        struct stat st;
        char full[BCE_MAX_PATH];
        *is_dir = 0;
        if (bce_join(full, sizeof(full), ".", entry->d_name) == 0 && stat(full, &st) == 0) {
            *is_dir = S_ISDIR(st.st_mode) ? 1 : 0;
        }
    } else *is_dir = 0;
    return 1;
}

static void posix_dir_close(bce_dir_handle *handle) {
    if (handle == NULL) return;
    closedir(handle->dir);
    free(handle);
}

const bce_platform BCE_PLATFORM = {
    posix_mkdir, posix_stat, posix_fopen_write, posix_unlink,
    posix_rmdir, posix_dir_open, posix_dir_next, posix_dir_close, posix_rename};
