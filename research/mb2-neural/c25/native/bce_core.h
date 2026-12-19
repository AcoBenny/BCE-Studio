/* BCE Studio installer core: portable ZIP/manifest/SHA-256 logic.
 * No Win32 calls here; the platform layer supplies filesystem primitives so the
 * exact same code runs on Windows (release) and POSIX (local test harness).
 */
#ifndef BCE_CORE_H
#define BCE_CORE_H

#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

#define BCE_ERR 512
#define BCE_MAX_ENTRIES 8192
#define BCE_MAX_PATH 512
#define BCE_MAX_NAME 200

typedef struct bce_dir_handle bce_dir_handle;

typedef struct {
    int (*mkdir)(const char *path);                       /* 0 created, 1 exists, -1 error */
    int (*stat)(const char *path, int *is_dir, unsigned long long *size); /* 0 ok, -1 missing */
    FILE *(*fopen_read)(const char *path);                /* NULL on error */
    FILE *(*fopen_write)(const char *path);               /* NULL on error */
    int (*unlink_file)(const char *path);                 /* 0 ok */
    int (*rmdir)(const char *path);                       /* 0 ok */
    bce_dir_handle *(*dir_open)(const char *path);        /* NULL on error */
    int (*dir_next)(bce_dir_handle *h, char *name, size_t cap, int *is_dir); /* 1 entry, 0 end, -1 error */
    void (*dir_close)(bce_dir_handle *h);
    int (*rename_path)(const char *from, const char *to); /* 0 ok */
} bce_platform;

extern const bce_platform BCE_PLATFORM;

typedef struct {
    char name[BCE_MAX_NAME];
    uint32_t crc;
    uint32_t method;
    uint64_t usize;
    uint64_t offset; /* offset of the entry data inside the archive buffer */
} bce_zip_entry;

typedef struct {
    const unsigned char *data;
    size_t len;
    bce_zip_entry *entries;
    int count;
} bce_zip;

void bce_sha256(const unsigned char *data, size_t len, unsigned char out[32]);
int bce_sha256_file(const char *path, unsigned char out[32]);
void bce_sha256_hex(const unsigned char in[32], char out[65]);
uint32_t bce_crc32(const unsigned char *data, size_t len);

int bce_zip_parse(const unsigned char *data, size_t len, bce_zip *out, char *err, size_t errcap);
void bce_zip_free(bce_zip *zip);
int bce_zip_extract(const bce_zip *zip, const char *dest, char *err, size_t errcap);

int bce_join(char *out, size_t cap, const char *base, const char *rel);
int bce_mkdirs(const char *path);
int bce_rmtree(const char *path);
int bce_file_count(const char *dir, int *files, int *dirs);
int bce_dir_size(const char *dir, unsigned long long *bytes);

/* Verifies every file in dir against dir/manifest.bce.
 * strict=1 rejects files that are not listed in the manifest.
 * Returns 0 on success, -1 on failure (message in err). */
int bce_manifest_verify(const char *dir, int strict, char *version, size_t versioncap,
                        int *files_checked, char *err, size_t errcap);

int bce_owned_subset_verify(const char *dir, const char *receipt,
                            const unsigned char expected[32], char *err, size_t errcap);

int bce_manifest_read_version(const char *dir, char *version, size_t cap);

/* Reads a [payload][64-byte footer] container, verifies its digest and returns
 * the payload bytes. Caller frees *zip_data. */
int bce_package_read(const char *path, unsigned char **zip_data, size_t *zip_len,
                     char *err, size_t errcap);

#endif /* BCE_CORE_H */
