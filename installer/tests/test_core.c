/* Known-answer tests for the portable installer core (SHA-256, CRC-32, paths,
 * ZIP safety). Compiled with the POSIX platform layer and run on the build host
 * and in CI; the same core object is linked into the Windows setup executable. */
#include "../src/bce_core.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int failures = 0;

static void check(int ok, const char *what) {
    printf("%s %s\n", ok ? "PASS" : "FAIL", what);
    if (!ok) failures++;
}

static void hex_of(const char *text, char out[65]) {
    unsigned char digest[32];
    bce_sha256((const unsigned char *)text, strlen(text), digest);
    bce_sha256_hex(digest, out);
}

static void test_sha256(void) {
    char hex[65];
    hex_of("", hex);
    check(strcmp(hex, "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855") == 0,
          "sha256 empty string");
    hex_of("abc", hex);
    check(strcmp(hex, "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad") == 0,
          "sha256 abc");
    hex_of("abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq", hex);
    check(strcmp(hex, "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1") == 0,
          "sha256 two-block message");
    {
        /* 1,000,000 'a' bytes: exercises multi-block streaming. */
        size_t size = 1000000;
        unsigned char *buffer = (unsigned char *)malloc(size);
        unsigned char digest[32];
        size_t i;
        for (i = 0; i < size; i++) buffer[i] = 'a';
        bce_sha256(buffer, size, digest);
        bce_sha256_hex(digest, hex);
        check(strcmp(hex, "cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0") == 0,
              "sha256 one million a");
        free(buffer);
    }
}

static void test_crc32(void) {
    check(bce_crc32((const unsigned char *)"123456789", 9) == 0xCBF43926u, "crc32 standard vector");
    check(bce_crc32((const unsigned char *)"", 0) == 0u, "crc32 empty");
}

static void test_path_safety(void) {
    bce_zip zip;
    unsigned char fake[64];
    char err[BCE_ERR];
    memset(fake, 0, sizeof(fake));
    memset(&zip, 0, sizeof(zip));
    check(bce_zip_parse(fake, sizeof(fake), &zip, err, sizeof(err)) != 0, "reject non-zip data");
    {
        char out[64];
        check(bce_join(out, sizeof(out), "/base", "a/b.txt") == 0 && strcmp(out, "/base/a/b.txt") == 0,
              "join relative path");
        check(bce_join(out, 8, "/base", "toolongname.txt") != 0, "join rejects overflow");
    }
}

static void test_manifest_rejects_missing(void) {
    char err[BCE_ERR];
    char version[32];
    check(bce_manifest_verify("/nonexistent-bce-path", 1, version, sizeof(version), NULL, err,
                              sizeof(err)) != 0,
          "manifest verify fails closed when missing");
}

int main(void) {
    test_sha256();
    test_crc32();
    test_path_safety();
    test_manifest_rejects_missing();
    if (failures != 0) {
        printf("core tests failed: %d\n", failures);
        return 1;
    }
    printf("core tests passed\n");
    return 0;
}
