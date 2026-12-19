/* Local lifecycle harness for the installer core.
 *
 * It exercises the exact install/verify/uninstall semantics that the Windows
 * setup implements, but with POSIX file primitives. Not shipped to users.
 *
 * usage: bce_harness <package> install|verify|uninstall <root> [--force]
 */
#include "../src/bce_core.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int usage(void) {
    fprintf(stderr, "usage: bce_harness <package> install|verify|uninstall <root> [--force]\n");
    return 2;
}

static int dir_exists(const char *path) {
    int is_dir = 0;
    return BCE_PLATFORM.stat(path, &is_dir, NULL) == 0 && is_dir;
}

int main(int argc, char **argv) {
    char err[BCE_ERR];
    char app_dir[BCE_MAX_PATH];
    char version[64];
    unsigned char *zip_data = NULL;
    size_t zip_len = 0;
    bce_zip zip;
    const char *action;
    int rc = 1;

    if (argc < 4) return usage();
    action = argv[2];
    err[0] = '\0';

    if (strcmp(action, "verify") != 0) {
        if (bce_package_read(argv[1], &zip_data, &zip_len, err, sizeof(err)) != 0) {
            fprintf(stderr, "HOLD: %s\n", err);
            return 3;
        }
        if (bce_zip_parse(zip_data, zip_len, &zip, err, sizeof(err)) != 0) {
            fprintf(stderr, "HOLD: %s\n", err);
            free(zip_data);
            return 3;
        }
    } else {
        memset(&zip, 0, sizeof(zip));
    }

    if (strcmp(action, "install") == 0) {
        if (bce_manifest_read_version(".", version, sizeof(version)) != 0) {
            /* version comes from the payload manifest after extraction */
            strcpy(version, "1.0.0");
        }
        if (bce_join(app_dir, sizeof(app_dir), argv[3], "app-1.0.0") != 0) {
            fprintf(stderr, "HOLD: path too long\n");
            goto done;
        }
        if (dir_exists(app_dir)) {
            if (bce_manifest_verify(app_dir, 1, version, sizeof(version), NULL, err, sizeof(err)) == 0) {
                printf("ALREADY_INSTALLED %s\n", app_dir);
                rc = 0;
            } else {
                fprintf(stderr, "HOLD: existing installation differs: %s\n", err);
                rc = 4;
            }
            goto done;
        }
        if (bce_mkdirs(argv[3]) != 0) {
            fprintf(stderr, "HOLD: cannot create install root\n");
            goto done;
        }
        {
            char staging[BCE_MAX_PATH];
            if (bce_join(staging, sizeof(staging), argv[3], "staging") != 0) {
                fprintf(stderr, "HOLD: path too long\n");
                goto done;
            }
            bce_rmtree(staging);
            if (bce_mkdirs(staging) != 0) {
                fprintf(stderr, "HOLD: cannot create staging directory\n");
                goto done;
            }
            if (bce_zip_extract(&zip, staging, err, sizeof(err)) != 0) {
                fprintf(stderr, "HOLD: %s\n", err);
                bce_rmtree(staging);
                goto done;
            }
            if (bce_manifest_verify(staging, 1, version, sizeof(version), NULL, err, sizeof(err)) != 0) {
                fprintf(stderr, "HOLD: payload integrity: %s\n", err);
                bce_rmtree(staging);
                goto done;
            }
            if (dir_exists(app_dir)) {
                fprintf(stderr, "HOLD: destination appeared\n");
                bce_rmtree(staging);
                goto done;
            }
            if (BCE_PLATFORM.rename_path(staging, app_dir) != 0) {
                fprintf(stderr, "HOLD: cannot publish installation\n");
                bce_rmtree(staging);
                goto done;
            }
        }
        printf("INSTALLED %s version %s\n", app_dir, version);
        rc = 0;
    } else if (strcmp(action, "verify") == 0) {
        int files = 0;
        if (bce_join(app_dir, sizeof(app_dir), argv[3], "app-1.0.0") != 0) return 3;
        if (bce_manifest_verify(app_dir, 1, version, sizeof(version), &files, err, sizeof(err)) != 0) {
            fprintf(stderr, "HOLD: %s\n", err);
            return 3;
        }
        printf("VERIFIED %d files version %s\n", files, version);
        rc = 0;
    } else if (strcmp(action, "uninstall") == 0) {
        int force = argc > 4 && strcmp(argv[4], "--force") == 0;
        if (bce_join(app_dir, sizeof(app_dir), argv[3], "app-1.0.0") != 0) return 3;
        if (!dir_exists(app_dir)) {
            printf("NOT_INSTALLED\n");
            return 0;
        }
        if (!force && bce_manifest_verify(app_dir, 1, version, sizeof(version), NULL, err, sizeof(err)) != 0) {
            fprintf(stderr, "HOLD: installed files changed (%s); use --force only after review\n", err);
            return 3;
        }
        if (bce_rmtree(app_dir) != 0) {
            fprintf(stderr, "HOLD: cannot remove installation\n");
            return 3;
        }
        printf("UNINSTALLED workspace preserved\n");
        rc = 0;
    } else {
        rc = usage();
    }

done:
    free(zip_data);
    bce_zip_free(&zip);
    return rc;
}
