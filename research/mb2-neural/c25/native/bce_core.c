/* BCE Studio installer core: ZIP (stored) reader, SHA-256, CRC-32, manifest.
 * Portable C11; all filesystem access goes through BCE_PLATFORM.
 */
#include "bce_core.h"

#include <stdarg.h>
#include <stdlib.h>
#include <string.h>

/* ---------- helpers ---------- */

static void fail(char *err, size_t cap, const char *fmt, ...) {
    if (err == NULL || cap == 0) return;
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(err, cap, fmt, ap);
    va_end(ap);
}

/* ---------- SHA-256 (FIPS 180-4, small portable implementation) ---------- */

typedef struct {
    uint32_t h[8];
    uint64_t bits;
    unsigned char block[64];
    size_t used;
} sha256_ctx;

static const uint32_t K256[64] = {
    0x428a2f98u, 0x71374491u, 0xb5c0fbcfu, 0xe9b5dba5u, 0x3956c25bu, 0x59f111f1u,
    0x923f82a4u, 0xab1c5ed5u, 0xd807aa98u, 0x12835b01u, 0x243185beu, 0x550c7dc3u,
    0x72be5d74u, 0x80deb1feu, 0x9bdc06a7u, 0xc19bf174u, 0xe49b69c1u, 0xefbe4786u,
    0x0fc19dc6u, 0x240ca1ccu, 0x2de92c6fu, 0x4a7484aau, 0x5cb0a9dcu, 0x76f988dau,
    0x983e5152u, 0xa831c66du, 0xb00327c8u, 0xbf597fc7u, 0xc6e00bf3u, 0xd5a79147u,
    0x06ca6351u, 0x14292967u, 0x27b70a85u, 0x2e1b2138u, 0x4d2c6dfcu, 0x53380d13u,
    0x650a7354u, 0x766a0abbu, 0x81c2c92eu, 0x92722c85u, 0xa2bfe8a1u, 0xa81a664bu,
    0xc24b8b70u, 0xc76c51a3u, 0xd192e819u, 0xd6990624u, 0xf40e3585u, 0x106aa070u,
    0x19a4c116u, 0x1e376c08u, 0x2748774cu, 0x34b0bcb5u, 0x391c0cb3u, 0x4ed8aa4au,
    0x5b9cca4fu, 0x682e6ff3u, 0x748f82eeu, 0x78a5636fu, 0x84c87814u, 0x8cc70208u,
    0x90befffau, 0xa4506cebu, 0xbef9a3f7u, 0xc67178f2u};

static uint32_t ror(uint32_t x, unsigned n) { return (x >> n) | (x << (32 - n)); }

static void sha256_block(sha256_ctx *ctx, const unsigned char *p) {
    uint32_t w[64];
    int i;
    for (i = 0; i < 16; i++) {
        w[i] = ((uint32_t)p[i * 4] << 24) | ((uint32_t)p[i * 4 + 1] << 16) |
               ((uint32_t)p[i * 4 + 2] << 8) | (uint32_t)p[i * 4 + 3];
    }
    for (i = 16; i < 64; i++) {
        uint32_t s0 = ror(w[i - 15], 7) ^ ror(w[i - 15], 18) ^ (w[i - 15] >> 3);
        uint32_t s1 = ror(w[i - 2], 17) ^ ror(w[i - 2], 19) ^ (w[i - 2] >> 10);
        w[i] = w[i - 16] + s0 + w[i - 7] + s1;
    }
    uint32_t a = ctx->h[0], b = ctx->h[1], c = ctx->h[2], d = ctx->h[3];
    uint32_t e = ctx->h[4], f = ctx->h[5], g = ctx->h[6], h = ctx->h[7];
    for (i = 0; i < 64; i++) {
        uint32_t s1 = ror(e, 6) ^ ror(e, 11) ^ ror(e, 25);
        uint32_t ch = (e & f) ^ ((~e) & g);
        uint32_t t1 = h + s1 + ch + K256[i] + w[i];
        uint32_t s0 = ror(a, 2) ^ ror(a, 13) ^ ror(a, 22);
        uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
        uint32_t t2 = s0 + maj;
        h = g; g = f; f = e; e = d + t1; d = c; c = b; b = a; a = t1 + t2;
    }
    ctx->h[0] += a; ctx->h[1] += b; ctx->h[2] += c; ctx->h[3] += d;
    ctx->h[4] += e; ctx->h[5] += f; ctx->h[6] += g; ctx->h[7] += h;
}

static void sha256_init(sha256_ctx *ctx) {
    static const uint32_t init[8] = {0x6a09e667u, 0xbb67ae85u, 0x3c6ef372u, 0xa54ff53au,
                                     0x510e527fu, 0x9b05688cu, 0x1f83d9abu, 0x5be0cd19u};
    memcpy(ctx->h, init, sizeof(init));
    ctx->bits = 0;
    ctx->used = 0;
}

static void sha256_update(sha256_ctx *ctx, const unsigned char *data, size_t len) {
    ctx->bits += (uint64_t)len * 8u;
    while (len > 0) {
        size_t take = 64 - ctx->used;
        if (take > len) take = len;
        memcpy(ctx->block + ctx->used, data, take);
        ctx->used += take;
        data += take;
        len -= take;
        if (ctx->used == 64) {
            sha256_block(ctx, ctx->block);
            ctx->used = 0;
        }
    }
}

static void sha256_final(sha256_ctx *ctx, unsigned char out[32]) {
    uint64_t bits = ctx->bits;
    unsigned char pad = 0x80;
    int i;
    sha256_update(ctx, &pad, 1);
    pad = 0x00;
    while (ctx->used != 56) sha256_update(ctx, &pad, 1);
    /* length is appended without going through update() to keep bits stable */
    for (i = 7; i >= 0; i--) {
        unsigned char byte = (unsigned char)((bits >> (i * 8)) & 0xFF);
        ctx->block[56 + (7 - i)] = byte;
    }
    sha256_block(ctx, ctx->block);
    for (i = 0; i < 8; i++) {
        out[i * 4] = (unsigned char)(ctx->h[i] >> 24);
        out[i * 4 + 1] = (unsigned char)(ctx->h[i] >> 16);
        out[i * 4 + 2] = (unsigned char)(ctx->h[i] >> 8);
        out[i * 4 + 3] = (unsigned char)(ctx->h[i]);
    }
}

void bce_sha256(const unsigned char *data, size_t len, unsigned char out[32]) {
    sha256_ctx ctx;
    sha256_init(&ctx);
    sha256_update(&ctx, data, len);
    sha256_final(&ctx, out);
}

void bce_sha256_hex(const unsigned char in[32], char out[65]) {
    static const char *hex = "0123456789abcdef";
    int i;
    for (i = 0; i < 32; i++) {
        out[i * 2] = hex[in[i] >> 4];
        out[i * 2 + 1] = hex[in[i] & 0xF];
    }
    out[64] = '\0';
}

int bce_sha256_file(const char *path, unsigned char out[32]) {
    FILE *handle = BCE_PLATFORM.fopen_read(path);
    sha256_ctx ctx;
    unsigned char buffer[65536];
    size_t got;
    if (handle == NULL) return -1;
    sha256_init(&ctx);
    while ((got = fread(buffer, 1, sizeof(buffer), handle)) > 0) sha256_update(&ctx, buffer, got);
    if (ferror(handle)) {
        fclose(handle);
        return -1;
    }
    fclose(handle);
    sha256_final(&ctx, out);
    return 0;
}

/* ---------- CRC-32 (IEEE) ---------- */

static uint32_t crc_table[256];
static int crc_ready = 0;

static void crc_init(void) {
    uint32_t i, j, c;
    for (i = 0; i < 256; i++) {
        c = i;
        for (j = 0; j < 8; j++) c = (c & 1) ? (0xEDB88320u ^ (c >> 1)) : (c >> 1);
        crc_table[i] = c;
    }
    crc_ready = 1;
}

uint32_t bce_crc32(const unsigned char *data, size_t len) {
    uint32_t crc = 0xFFFFFFFFu;
    size_t i;
    if (!crc_ready) crc_init();
    for (i = 0; i < len; i++) crc = crc_table[(crc ^ data[i]) & 0xFF] ^ (crc >> 8);
    return crc ^ 0xFFFFFFFFu;
}

/* ---------- little endian readers ---------- */

static uint16_t rd16(const unsigned char *p) { return (uint16_t)(p[0] | (p[1] << 8)); }

static uint32_t rd32(const unsigned char *p) {
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

/* Local character scans: avoids linking strchr/strrchr, which some mingw
 * configurations resolve through the non-shipped "crt-private" API set. */
static const char *find_char(const char *text, char needle) {
    while (text != NULL && *text != '\0') {
        if (*text == needle) return text;
        text++;
    }
    return NULL;
}

static char *find_last_char(char *text, char needle) {
    char *found = NULL;
    while (text != NULL && *text != '\0') {
        if (*text == needle) found = text;
        text++;
    }
    return found;
}

/* ---------- path safety ---------- */

static int safe_rel_name(const char *name) {
    const char *p = name;
    size_t len = strlen(name);
    if (len == 0 || len >= BCE_MAX_NAME) return 0;
    if (name[0] == '/') return 0;
    if (find_char(name, '\\') != NULL || find_char(name, ':') != NULL) return 0;
    if (name[len - 1] == '/') return 0;
    while (*p) {
        const char *slash = find_char(p, '/');
        size_t part = slash ? (size_t)(slash - p) : strlen(p);
        if (part == 0) return 0;
        if (part == 2 && p[0] == '.' && p[1] == '.') return 0;
        if (part == 1 && p[0] == '.') return 0;
        if (!slash) break;
        p = slash + 1;
    }
    return 1;
}

/* ---------- ZIP reading (stored entries only) ---------- */

void bce_zip_free(bce_zip *zip) {
    if (zip->entries != NULL) free(zip->entries);
    zip->entries = NULL;
    zip->count = 0;
}

int bce_zip_parse(const unsigned char *data, size_t len, bce_zip *out, char *err, size_t errcap) {
    const unsigned char *eocd = NULL;
    size_t scan, i;
    uint64_t cd_offset, cd_size;
    unsigned int total;
    memset(out, 0, sizeof(*out));
    out->data = data;
    out->len = len;
    if (len < 22) {
        fail(err, errcap, "archive too small");
        return -1;
    }
    scan = len < 66000 ? len : 66000;
    for (i = scan; i >= 22; i--) {
        const unsigned char *p = data + (len - i);
        if (rd32(p) == 0x06054b50u) {
            eocd = p;
            break;
        }
    }
    if (eocd == NULL) {
        fail(err, errcap, "ZIP end-of-directory not found");
        return -1;
    }
    total = rd16(eocd + 10);
    cd_size = rd32(eocd + 12);
    cd_offset = rd32(eocd + 16);
    if (total == 0xFFFF || cd_size == 0xFFFFFFFFu || cd_offset == 0xFFFFFFFFu) {
        fail(err, errcap, "ZIP64 archives are not supported");
        return -1;
    }
    if (total == 0 || (int)total > BCE_MAX_ENTRIES) {
        fail(err, errcap, "unexpected entry count %u", total);
        return -1;
    }
    if (cd_offset + cd_size > len) {
        fail(err, errcap, "central directory outside archive");
        return -1;
    }
    out->entries = (bce_zip_entry *)calloc(total, sizeof(bce_zip_entry));
    if (out->entries == NULL) {
        fail(err, errcap, "out of memory");
        return -1;
    }
    {
        uint64_t pos = cd_offset;
        unsigned int index;
        for (index = 0; index < total; index++) {
            const unsigned char *p;
            unsigned int method, name_len, extra_len, comment_len;
            uint32_t crc, usize, csize, local_off;
            if (pos + 46 > cd_offset + cd_size) {
                fail(err, errcap, "truncated central directory");
                goto bad;
            }
            p = data + pos;
            if (rd32(p) != 0x02014b50u) {
                fail(err, errcap, "bad central directory signature");
                goto bad;
            }
            method = rd16(p + 10);
            crc = rd32(p + 16);
            csize = rd32(p + 20);
            usize = rd32(p + 24);
            name_len = rd16(p + 28);
            extra_len = rd16(p + 30);
            comment_len = rd16(p + 32);
            local_off = rd32(p + 42);
            if (name_len == 0 || name_len >= BCE_MAX_NAME) {
                fail(err, errcap, "entry name length");
                goto bad;
            }
            if (pos + 46 + name_len > cd_offset + cd_size) {
                fail(err, errcap, "entry name outside directory");
                goto bad;
            }
            memcpy(out->entries[index].name, p + 46, name_len);
            out->entries[index].name[name_len] = '\0';
            out->entries[index].crc = crc;
            out->entries[index].method = method;
            out->entries[index].usize = usize;
            if (method != 0) {
                fail(err, errcap, "compressed entry not supported: %s", out->entries[index].name);
                goto bad;
            }
            if (!safe_rel_name(out->entries[index].name)) {
                fail(err, errcap, "unsafe entry name: %s", out->entries[index].name);
                goto bad;
            }
            if (csize != usize) {
                fail(err, errcap, "stored entry size mismatch: %s", out->entries[index].name);
                goto bad;
            }
            if ((uint64_t)local_off + 30 > cd_offset) {
                fail(err, errcap, "entry offset outside archive: %s", out->entries[index].name);
                goto bad;
            }
            {
                const unsigned char *local = data + local_off;
                unsigned int lname, lextra;
                if (rd32(local) != 0x04034b50u) {
                    fail(err, errcap, "bad local header: %s", out->entries[index].name);
                    goto bad;
                }
                lname = rd16(local + 26);
                lextra = rd16(local + 28);
                if (lname != name_len || memcmp(local + 30, p + 46, name_len) != 0) {
                    fail(err, errcap, "local name mismatch: %s", out->entries[index].name);
                    goto bad;
                }
                out->entries[index].offset = (uint64_t)local_off + 30 + lname + lextra;
            }
            if (out->entries[index].offset + usize > cd_offset) {
                fail(err, errcap, "entry data outside archive: %s", out->entries[index].name);
                goto bad;
            }
            pos += 46 + name_len + extra_len + comment_len;
        }
    }
    out->count = (int)total;
    return 0;
bad:
    bce_zip_free(out);
    return -1;
}

int bce_join(char *out, size_t cap, const char *base, const char *rel) {
    size_t a = strlen(base);
    size_t b = rel ? strlen(rel) : 0;
    int slash = (a > 0 && base[a - 1] != '/' && base[a - 1] != '\\');
    if (a + b + (size_t)slash + 1 > cap) return -1;
    memcpy(out, base, a);
    if (slash) out[a++] = '/';
    if (b) memcpy(out + a, rel, b);
    out[a + b] = '\0';
    return 0;
}

int bce_mkdirs(const char *path) {
    char buffer[BCE_MAX_PATH];
    size_t i, len = strlen(path);
    int rc;
    if (len == 0 || len >= sizeof(buffer)) return -1;
    memcpy(buffer, path, len + 1);
    for (i = 1; i < len; i++) {
        if (buffer[i] == '/' || buffer[i] == '\\') {
            char saved = buffer[i];
            buffer[i] = '\0';
            /* Skip drive roots and UNC prefixes: they cannot be created. */
            if (!(i == 2 && buffer[1] == ':') && strcmp(buffer, "//") != 0 &&
                strcmp(buffer, "\\\\") != 0) {
                rc = BCE_PLATFORM.mkdir(buffer);
                if (rc < 0) {
                    buffer[i] = saved;
                    return -1;
                }
            }
            buffer[i] = saved;
        }
    }
    rc = BCE_PLATFORM.mkdir(buffer);
    return rc < 0 ? -1 : 0;
}

static int extract_entry(const bce_zip *zip, const bce_zip_entry *entry, const char *dest,
                         char *err, size_t errcap) {
    char target[BCE_MAX_PATH];
    FILE *handle;
    const unsigned char *payload = zip->data + entry->offset;
    if (bce_join(target, sizeof(target), dest, entry->name) != 0) {
        fail(err, errcap, "path too long: %s", entry->name);
        return -1;
    }
    {
        char parent[BCE_MAX_PATH];
        char *slash = find_last_char(target, '/');
        if (slash == NULL) slash = find_last_char(target, '\\');
        if (slash != NULL) {
            size_t n = (size_t)(slash - target);
            if (n >= sizeof(parent)) {
                fail(err, errcap, "path too long: %s", entry->name);
                return -1;
            }
            memcpy(parent, target, n);
            parent[n] = '\0';
            if (bce_mkdirs(parent) != 0) {
                fail(err, errcap, "cannot create directory for %s", entry->name);
                return -1;
            }
        }
    }
    if (bce_crc32(payload, (size_t)entry->usize) != entry->crc) {
        fail(err, errcap, "CRC mismatch: %s", entry->name);
        return -1;
    }
    handle = BCE_PLATFORM.fopen_write(target);
    if (handle == NULL) {
        fail(err, errcap, "cannot create file: %s", entry->name);
        return -1;
    }
    if (entry->usize > 0 && fwrite(payload, 1, (size_t)entry->usize, handle) != (size_t)entry->usize) {
        fclose(handle);
        fail(err, errcap, "short write: %s", entry->name);
        return -1;
    }
    if (fclose(handle) != 0) {
        fail(err, errcap, "cannot flush file: %s", entry->name);
        return -1;
    }
    return 0;
}

int bce_zip_extract(const bce_zip *zip, const char *dest, char *err, size_t errcap) {
    int i;
    for (i = 0; i < zip->count; i++) {
        int duplicate = 0, j;
        for (j = 0; j < i; j++) {
            if (strcmp(zip->entries[i].name, zip->entries[j].name) == 0) duplicate = 1;
        }
        if (duplicate) {
            fail(err, errcap, "duplicate entry: %s", zip->entries[i].name);
            return -1;
        }
        if (extract_entry(zip, &zip->entries[i], dest, err, errcap) != 0) return -1;
    }
    return 0;
}

/* ---------- recursive walk / delete ---------- */

typedef struct {
    char **items;
    int count;
    int capacity;
} name_list;

static int list_push(name_list *list, const char *name) {
    if (list->count == list->capacity) {
        int next = list->capacity ? list->capacity * 2 : 64;
        char **grown = (char **)realloc(list->items, (size_t)next * sizeof(char *));
        if (grown == NULL) return -1;
        list->items = grown;
        list->capacity = next;
    }
    list->items[list->count] = (char *)malloc(strlen(name) + 1);
    if (list->items[list->count] == NULL) return -1;
    strcpy(list->items[list->count], name);
    list->count++;
    return 0;
}

static void list_free(name_list *list) {
    int i;
    for (i = 0; i < list->count; i++) free(list->items[i]);
    free(list->items);
    list->items = NULL;
    list->count = list->capacity = 0;
}

/* Disabled until digest-bound owned-subset removal is implemented. */
int bce_rmtree(const char *path) {
    (void)path;
    return -1;
}

int bce_file_count(const char *dir, int *files, int *dirs) {
    bce_dir_handle *handle;
    name_list names = {NULL, 0, 0};
    char name[BCE_MAX_NAME];
    int is_dir, i;
    *files = 0;
    *dirs = 0;
    handle = BCE_PLATFORM.dir_open(dir);
    if (handle == NULL) return -1;
    int next;
    while ((next = BCE_PLATFORM.dir_next(handle, name, sizeof(name), &is_dir)) == 1) {
        if (strcmp(name, ".") == 0 || strcmp(name, "..") == 0) continue;
        if (list_push(&names, name) != 0) {
            BCE_PLATFORM.dir_close(handle);
            list_free(&names);
            return -1;
        }
    }
    BCE_PLATFORM.dir_close(handle);
    if (next < 0) { list_free(&names); return -1; }
    for (i = 0; i < names.count; i++) {
        char child[BCE_MAX_PATH];
        int child_is_dir = 0;
        unsigned long long size = 0;
        if (bce_join(child, sizeof(child), dir, names.items[i]) != 0) { list_free(&names); return -1; }
        if (BCE_PLATFORM.stat(child, &child_is_dir, &size) != 0) continue;
        if (child_is_dir) {
            int sub_files = 0, sub_dirs = 0;
            (*dirs)++;
            if (bce_file_count(child, &sub_files, &sub_dirs) != 0) { list_free(&names); return -1; }
            *files += sub_files;
            *dirs += sub_dirs;
        } else {
            (*files)++;
        }
    }
    list_free(&names);
    return 0;
}

/* ---------- manifest ---------- */

typedef struct {
    char **paths;
    int count;
    int capacity;
} path_list;

static int path_list_push(path_list *list, const char *rel) {
    if (list->count == list->capacity) {
        int next = list->capacity ? list->capacity * 2 : 128;
        char **grown = (char **)realloc(list->paths, (size_t)next * sizeof(char *));
        if (grown == NULL) return -1;
        list->paths = grown;
        list->capacity = next;
    }
    list->paths[list->count] = (char *)malloc(strlen(rel) + 1);
    if (list->paths[list->count] == NULL) return -1;
    strcpy(list->paths[list->count], rel);
    list->count++;
    return 0;
}

static void path_list_free(path_list *list) {
    int i;
    for (i = 0; i < list->count; i++) free(list->paths[i]);
    free(list->paths);
    list->paths = NULL;
    list->count = list->capacity = 0;
}

static int walk_dir_ex(const char *root, const char *rel, path_list *out, path_list *dirs, char *err, size_t errcap) {
    char current[BCE_MAX_PATH];
    bce_dir_handle *handle;
    char name[BCE_MAX_NAME];
    int is_dir, ok = 0;
    if (rel[0] == '\0') {
        if (strlen(root) >= sizeof(current)) {
            fail(err, errcap, "path too long");
            return -1;
        }
        strcpy(current, root);
    } else if (bce_join(current, sizeof(current), root, rel) != 0) {
        fail(err, errcap, "path too long");
        return -1;
    }
    handle = BCE_PLATFORM.dir_open(current);
    if (handle == NULL) {
        fail(err, errcap, "cannot open directory %s", rel[0] ? rel : ".");
        return -1;
    }
    int next;
    while ((next = BCE_PLATFORM.dir_next(handle, name, sizeof(name), &is_dir)) == 1) {
        char child_rel[BCE_MAX_PATH];
        if (strcmp(name, ".") == 0 || strcmp(name, "..") == 0) continue;
        if (rel[0] == '\0') {
            if (strlen(name) >= sizeof(child_rel)) {
                ok = -1;
                fail(err, errcap, "path too long");
                break;
            }
            strcpy(child_rel, name);
        } else if (bce_join(child_rel, sizeof(child_rel), rel, name) != 0) {
            ok = -1;
            fail(err, errcap, "path too long");
            break;
        }
        if (is_dir) {
            if ((dirs && path_list_push(dirs, child_rel) != 0) ||
                walk_dir_ex(root, child_rel, out, dirs, err, errcap) != 0) {
                ok = -1;
                break;
            }
        } else if (path_list_push(out, child_rel) != 0) {
            ok = -1;
            fail(err, errcap, "out of memory");
            break;
        }
    }
    BCE_PLATFORM.dir_close(handle);
    if (next < 0) { fail(err, errcap, "directory enumeration failed"); return -1; }
    return ok;
}

static int walk_dir(const char *root, const char *rel, path_list *out, char *err, size_t errcap) {
    return walk_dir_ex(root, rel, out, NULL, err, errcap);
}

int bce_dir_size(const char *dir, unsigned long long *bytes) {
    path_list files = {NULL, 0, 0};
    char err[BCE_ERR];
    unsigned long long total = 0;
    int i;
    if (walk_dir(dir, "", &files, err, sizeof(err)) != 0) {
        path_list_free(&files);
        return -1;
    }
    for (i = 0; i < files.count; i++) {
        char full[BCE_MAX_PATH];
        int is_dir = 0;
        unsigned long long size = 0;
        if (bce_join(full, sizeof(full), dir, files.paths[i]) != 0) continue;
        if (BCE_PLATFORM.stat(full, &is_dir, &size) == 0 && !is_dir) total += size;
    }
    path_list_free(&files);
    *bytes = total;
    return 0;
}

static int read_line(FILE *handle, char *out, size_t cap) {
    size_t used = 0;
    int c;
    while ((c = fgetc(handle)) != EOF) {
        if (c == '\n') {
            out[used] = '\0';
            return 1;
        }
        if (c == 0) return -1;
        if (c == '\r') continue;
        if (used + 1 >= cap) return -1;
        out[used++] = (char)c;
    }
    out[used] = '\0';
    if (ferror(handle)) return -1;
    return used > 0 ? 1 : 0;
}

int bce_manifest_read_version(const char *dir, char *version, size_t cap) {
    (void)cap;
    char path[BCE_MAX_PATH], line[256], magic[32];
    unsigned count;
    FILE *handle;
    if (bce_join(path, sizeof(path), dir, "manifest.bce") != 0) return -1;
    handle = BCE_PLATFORM.fopen_read(path);
    if (handle == NULL) return -1;
    if (read_line(handle, line, sizeof(line)) != 1) {
        fclose(handle);
        return -1;
    }
    fclose(handle);
    if (sscanf(line, "%31s %63s %u", magic, version, &count) != 3) return -1;
    return strcmp(magic, "BCEPKG1") == 0 ? 0 : -1;
}

typedef struct {
    char path[BCE_MAX_NAME];
    unsigned char digest[32];
    unsigned long long size;
} manifest_row;

static int parse_hex32(const char *hex, unsigned char out[32]) {
    int k;
    for (k = 0; k < 64; k++) {
        char c = hex[k];
        unsigned value;
        if (c >= '0' && c <= '9') value = (unsigned)(c - '0');
        else if (c >= 'a' && c <= 'f') value = (unsigned)(c - 'a' + 10);
        else return -1;
        if (k % 2 == 0) out[k / 2] = (unsigned char)(value << 4);
        else out[k / 2] |= (unsigned char)value;
    }
    return 0;
}

static int load_manifest_checked(const char *path, const unsigned char *expected, char *version, size_t versioncap,
                         manifest_row **rows_out, unsigned *count_out,
                         char *err, size_t errcap) {
    FILE *handle = BCE_PLATFORM.fopen_read(path);
    char line[1024], magic[32], parsed_version[64];
    unsigned declared = 0, i;
    manifest_row *rows;
    if (handle == NULL) {
        fail(err, errcap, "manifest.bce missing");
        return -1;
    }
    if (expected) {
        sha256_ctx ctx;
        unsigned char buf[8192], digest[32];
        size_t got, total = 0;
        sha256_init(&ctx);
        while ((got = fread(buf, 1, sizeof(buf), handle)) != 0) {
            total += got;
            if (total > 16u * 1024u * 1024u) { fclose(handle); return -1; }
            sha256_update(&ctx, buf, got);
        }
        sha256_final(&ctx, digest);
        if (ferror(handle) || memcmp(digest, expected, 32) != 0 ||
            fseek(handle, 0, SEEK_SET) != 0) {
            fclose(handle);
            fail(err, errcap, "trusted manifest mismatch");
            return -1;
        }
    }
    if (read_line(handle, line, sizeof(line)) != 1 ||
        sscanf(line, "%31s %63s %u", magic, parsed_version, &declared) != 3 ||
        strcmp(magic, "BCEPKG1") != 0) {
        fail(err, errcap, "invalid manifest header");
        fclose(handle);
        return -1;
    }
    if (!version || strlen(parsed_version) >= versioncap) { fclose(handle); return -1; }
    strcpy(version, parsed_version);
    if (declared == 0 || declared > 10000) {
        fail(err, errcap, "invalid manifest file count");
        fclose(handle);
        return -1;
    }
    rows = (manifest_row *)calloc(declared, sizeof(manifest_row));
    if (rows == NULL) {
        fail(err, errcap, "out of memory");
        fclose(handle);
        return -1;
    }
    for (i = 0; i < declared; i++) {
        char hex[65], rel[BCE_MAX_NAME];
        unsigned long long size = 0;
        if (read_line(handle, line, sizeof(line)) != 1) {
            fail(err, errcap, "manifest is truncated (%u of %u rows)", i, declared);
            free(rows);
            fclose(handle);
            return -1;
        }
        if (sscanf(line, "%64s %llu %199s", hex, &size, rel) != 3 || strlen(hex) != 64 ||
            parse_hex32(hex, rows[i].digest) != 0) {
            fail(err, errcap, "invalid manifest row %u", i + 1);
            free(rows);
            fclose(handle);
            return -1;
        }
        if (!safe_rel_name(rel)) {
            fail(err, errcap, "unsafe manifest path: %s", rel);
            free(rows);
            fclose(handle);
            return -1;
        }
        for (unsigned j = 0; j < i; ++j) {
            if (strcmp(rows[j].path, rel) == 0) {
                free(rows); fclose(handle); return -1;
            }
        }
        strcpy(rows[i].path, rel);
        rows[i].size = size;
    }
    if (read_line(handle, line, sizeof(line)) != 0 || ferror(handle)) {
        free(rows); fclose(handle); return -1;
    }
    fclose(handle);
    *rows_out = rows;
    *count_out = declared;
    return 0;
}

int bce_manifest_verify(const char *dir, int strict, char *version, size_t versioncap,
                        int *files_checked, char *err, size_t errcap) {
    char path[BCE_MAX_PATH];
    char version_local[64];
    manifest_row *rows = NULL;
    unsigned count = 0, i;
    int rc = -1;
    path_list actual = {NULL, 0, 0};

    if (version == NULL) version = version_local;
    if (versioncap == 0) versioncap = sizeof(version_local);
    if (version != version_local) version[0] = '\0';
    if (bce_join(path, sizeof(path), dir, "manifest.bce") != 0) {
        fail(err, errcap, "path too long");
        return -1;
    }
    if (load_manifest_checked(path, NULL, version, versioncap, &rows, &count, err, errcap) != 0) return -1;
    for (i = 0; i < count; i++) {
        char full[BCE_MAX_PATH];
        unsigned char digest[32];
        int is_dir = 0;
        unsigned long long size = 0;
        if (bce_join(full, sizeof(full), dir, rows[i].path) != 0) {
            fail(err, errcap, "path too long: %s", rows[i].path);
            goto done;
        }
        if (BCE_PLATFORM.stat(full, &is_dir, &size) != 0 || is_dir) {
            fail(err, errcap, "missing file: %s", rows[i].path);
            goto done;
        }
        if (size != rows[i].size) {
            fail(err, errcap, "size mismatch: %s", rows[i].path);
            goto done;
        }
        if (bce_sha256_file(full, digest) != 0) {
            fail(err, errcap, "cannot read: %s", rows[i].path);
            goto done;
        }
        if (memcmp(digest, rows[i].digest, 32) != 0) {
            fail(err, errcap, "digest mismatch: %s", rows[i].path);
            goto done;
        }
    }
    if (strict) {
        if (walk_dir(dir, "", &actual, err, errcap) != 0) goto done;
        for (i = 0; i < (unsigned)actual.count; i++) {
            unsigned j;
            int listed = strcmp(actual.paths[i], "manifest.bce") == 0;
            for (j = 0; j < count && !listed; j++) {
                if (strcmp(actual.paths[i], rows[j].path) == 0) listed = 1;
            }
            if (!listed) {
                fail(err, errcap, "unexpected file: %s", actual.paths[i]);
                goto done;
            }
        }
    }
    if (files_checked != NULL) *files_checked = (int)count;
    rc = 0;
done:
    path_list_free(&actual);
    free(rows);
    return rc;
}

/* Cooperative preflight for interrupted removal. The receipt is external
 * to the payload and must remain under the caller's owned, leased root.
 * No deletion here: a successful preflight is not a deletion authorization. */
int bce_owned_subset_verify(const char *dir, const char *receipt,
                            const unsigned char expected[32],
                            char *err, size_t errcap) {
    unsigned char hash[32];
    char version[64];
    manifest_row *rows = NULL;
    unsigned count = 0, i;
    path_list actual = {NULL, 0, 0}, dirs = {NULL, 0, 0};
    int rc = -1;
    if (!expected || bce_sha256_file(receipt, hash) != 0 ||
        memcmp(hash, expected, 32) != 0) {
        fail(err, errcap, "trusted removal receipt mismatch");
        return -1;
    }
    if (load_manifest_checked(receipt, expected, version, sizeof(version), &rows, &count, err, errcap) != 0)
        return -1;
    if (walk_dir_ex(dir, "", &actual, &dirs, err, errcap) != 0) goto done;
    for (i = 0; i < (unsigned)dirs.count; ++i) {
        unsigned j;
        size_t n = strlen(dirs.paths[i]);
        for (j = 0; j < count; ++j)
            if (strncmp(rows[j].path, dirs.paths[i], n) == 0 &&
                rows[j].path[n] == '/') break;
        if (j == count) {
            fail(err, errcap, "unknown directory: %s", dirs.paths[i]);
            goto done;
        }
    }
    for (i = 0; i < (unsigned)actual.count; ++i) {
        unsigned j;
        char full[BCE_MAX_PATH];
        int is_dir;
        unsigned long long size;
        for (j = 0; j < count; ++j)
            if (strcmp(actual.paths[i], rows[j].path) == 0) break;
        if (j == count || bce_join(full, sizeof(full), dir, actual.paths[i]) != 0 ||
            BCE_PLATFORM.stat(full, &is_dir, &size) != 0 || is_dir ||
            size != rows[j].size || bce_sha256_file(full, hash) != 0 ||
            memcmp(hash, rows[j].digest, 32) != 0) {
            fail(err, errcap, "unknown or modified survivor: %s", actual.paths[i]);
            goto done;
        }
    }
    if (bce_sha256_file(receipt, hash) != 0 || memcmp(hash, expected, 32) != 0) {
        fail(err, errcap, "removal receipt changed");
        goto done;
    }
    rc = 0;
done:
    path_list_free(&actual);
    path_list_free(&dirs);
    free(rows);
    return rc;
}

/* ---------- package container: [payload bytes][64-byte footer] ---------- */

int bce_package_read(const char *path, unsigned char **zip_data, size_t *zip_len,
                     char *err, size_t errcap) {
    FILE *handle = BCE_PLATFORM.fopen_read(path);
    unsigned char footer[64];
    unsigned char *buffer = NULL;
    long file_size;
    unsigned char digest[32];
    uint64_t offset, length;
    if (handle == NULL) {
        fail(err, errcap, "cannot open package");
        return -1;
    }
    if (fseek(handle, 0, SEEK_END) != 0 || (file_size = ftell(handle)) < 64 + 22) {
        fclose(handle);
        fail(err, errcap, "package too small");
        return -1;
    }
    if (fseek(handle, file_size - 64, SEEK_SET) != 0 ||
        fread(footer, 1, sizeof(footer), handle) != sizeof(footer)) {
        fclose(handle);
        fail(err, errcap, "cannot read package footer");
        return -1;
    }
    if (memcmp(footer, "BCEPKG01", 8) != 0) {
        fclose(handle);
        fail(err, errcap, "package footer magic mismatch");
        return -1;
    }
    if (rd32(footer + 8) != 1u) {
        fclose(handle);
        fail(err, errcap, "unsupported package container version");
        return -1;
    }
    memcpy(&offset, footer + 16, 8);
    memcpy(&length, footer + 24, 8);
    if (offset + length != (uint64_t)(file_size - 64) || length == 0 || length > (64u << 20)) {
        fclose(handle);
        fail(err, errcap, "package length is inconsistent");
        return -1;
    }
    buffer = (unsigned char *)malloc((size_t)length);
    if (buffer == NULL) {
        fclose(handle);
        fail(err, errcap, "out of memory");
        return -1;
    }
    if (fseek(handle, (long)offset, SEEK_SET) != 0 ||
        fread(buffer, 1, (size_t)length, handle) != (size_t)length) {
        free(buffer);
        fclose(handle);
        fail(err, errcap, "cannot read package payload");
        return -1;
    }
    fclose(handle);
    bce_sha256(buffer, (size_t)length, digest);
    if (memcmp(digest, footer + 32, 32) != 0) {
        free(buffer);
        fail(err, errcap, "package payload digest mismatch");
        return -1;
    }
    *zip_data = buffer;
    *zip_len = (size_t)length;
    return 0;
}
