/* BCE Studio 1.0.0 setup executable.
 *
 * Per-user, offline Windows x64 installer:
 *   - verifies the embedded payload digest and every file digest
 *   - installs to %LOCALAPPDATA%\BCEStudio\app-<version> (atomic rename)
 *   - keeps user data in %LOCALAPPDATA%\BCEStudio\workspace
 *   - adds Start Menu and Desktop shortcuts, per-user uninstall entry
 *   - uninstall refuses to delete a modified installation
 *
 * No elevation, no PATH or machine-wide registry changes, no network access.
 */
#include "bce_core.h"

#include <windows.h>
#include <shlobj.h>
#include <shellapi.h>
#include <objbase.h>

#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define PRODUCT "BCE Studio"
#define VERSION "1.0.0"
#define APP_DIR_NAME "app-" VERSION
#define UNINSTALL_KEY L"Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\BCEStudio"
#define SHORTCUT_NAME L"BCE Studio.lnk"

static char g_root_utf8[BCE_MAX_PATH];
static wchar_t g_root[BCE_MAX_PATH];
static wchar_t g_app_dir[BCE_MAX_PATH];
static wchar_t g_setup_path[BCE_MAX_PATH];

static void line(void) { printf("--------------------------------------------------------------\n"); }

static void say(const char *message) { printf("%s\n", message); fflush(stdout); }

static int ask_continue(void) {
    char buffer[8];
    say("Press ENTER to close this window.");
    if (fgets(buffer, sizeof(buffer), stdin) == NULL) return 0;
    return 0;
}

static void wide_to_utf8(const wchar_t *wide, char *out, size_t cap) {
    if (WideCharToMultiByte(CP_UTF8, 0, wide, -1, out, (int)cap, NULL, NULL) <= 0) {
        if (cap > 0) out[0] = '\0';
    }
}

static int utf8_to_wide(const char *utf8, wchar_t *out, size_t cap) {
    return MultiByteToWideChar(CP_UTF8, 0, utf8, -1, out, (int)cap) > 0 ? 0 : -1;
}

static int path_join_wide(wchar_t *out, size_t cap, const wchar_t *base, const wchar_t *rel) {
    size_t a = wcslen(base), b = wcslen(rel);
    if (a + b + 2 > cap) return -1;
    wcscpy(out, base);
    if (a > 0 && out[a - 1] != L'\\' && out[a - 1] != L'/') wcscat(out, L"\\");
    wcscat(out, rel);
    return 0;
}

/* ---------------- environment ---------------- */

static int resolve_root(void) {
    const char *override_root = getenv("BCE_INSTALL_ROOT");
    wchar_t base[BCE_MAX_PATH];
    if (override_root != NULL && override_root[0] != '\0') {
        if (utf8_to_wide(override_root, g_root, BCE_MAX_PATH) != 0) return -1;
        wide_to_utf8(g_root, g_root_utf8, sizeof(g_root_utf8));
        return 0;
    }
    if (GetEnvironmentVariableW(L"LOCALAPPDATA", base, BCE_MAX_PATH) == 0) {
        wchar_t profile[BCE_MAX_PATH];
        if (GetEnvironmentVariableW(L"USERPROFILE", profile, BCE_MAX_PATH) == 0) return -1;
        if (path_join_wide(base, BCE_MAX_PATH, profile, L"AppData\\Local") != 0) return -1;
    }
    if (path_join_wide(g_root, BCE_MAX_PATH, base, L"BCEStudio") != 0) return -1;
    wide_to_utf8(g_root, g_root_utf8, sizeof(g_root_utf8));
    return 0;
}

static int registry_enabled(void) {
    const char *skip = getenv("BCE_SKIP_REGISTRY");
    return !(skip != NULL && strcmp(skip, "1") == 0);
}

/* ---------------- shortcuts ---------------- */

static int known_folder(int csidl, wchar_t *out, size_t cap) {
    if (SHGetFolderPathW(NULL, csidl | CSIDL_FLAG_CREATE, NULL, SHGFP_TYPE_CURRENT, out) != S_OK) {
        return -1;
    }
    (void)cap;
    return 0;
}

static int make_shortcut(const wchar_t *link_path, const wchar_t *target, const wchar_t *arguments,
                        const wchar_t *workdir, const wchar_t *description) {
    IShellLinkW *link = NULL;
    IPersistFile *persist = NULL;
    HRESULT hr;
    int ok = 0;
    hr = CoCreateInstance(&CLSID_ShellLink, NULL, CLSCTX_INPROC_SERVER, &IID_IShellLinkW,
                          (void **)&link);
    if (FAILED(hr) || link == NULL) return -1;
    link->lpVtbl->SetPath(link, target);
    link->lpVtbl->SetArguments(link, arguments);
    link->lpVtbl->SetWorkingDirectory(link, workdir);
    link->lpVtbl->SetDescription(link, description);
    link->lpVtbl->SetIconLocation(link, target, 0);
    hr = link->lpVtbl->QueryInterface(link, &IID_IPersistFile, (void **)&persist);
    if (SUCCEEDED(hr) && persist != NULL) {
        hr = persist->lpVtbl->Save(persist, link_path, TRUE);
        ok = SUCCEEDED(hr);
        persist->lpVtbl->Release(persist);
    }
    link->lpVtbl->Release(link);
    return ok ? 0 : -1;
}

static int write_fallback_cmd(const wchar_t *folder, const wchar_t *target, const wchar_t *arguments) {
    wchar_t path[BCE_MAX_PATH], command[BCE_MAX_PATH * 2];
    char ansi[BCE_MAX_PATH * 4];
    FILE *handle;
    if (path_join_wide(path, BCE_MAX_PATH, folder, L"BCE Studio.cmd") != 0) return -1;
    _snwprintf(command, BCE_MAX_PATH * 2, L"@echo off\r\nstart \"\" \"%ls\" %ls\r\n", target, arguments);
    if (WideCharToMultiByte(CP_ACP, 0, command, -1, ansi, (int)sizeof(ansi), NULL, NULL) <= 0) return -1;
    handle = _wfopen(path, L"wb");
    if (handle == NULL) return -1;
    fwrite(ansi, 1, strlen(ansi), handle);
    fclose(handle);
    return 0;
}

static int create_shortcuts(void) {
    wchar_t programs[BCE_MAX_PATH], desktop[BCE_MAX_PATH], folder[BCE_MAX_PATH];
    wchar_t python[BCE_MAX_PATH], launcher[BCE_MAX_PATH], arguments[BCE_MAX_PATH * 2];
    wchar_t link[BCE_MAX_PATH];
    int rc = 0;
    if (path_join_wide(python, BCE_MAX_PATH, g_app_dir, L"runtime\\python.exe") != 0 ||
        path_join_wide(launcher, BCE_MAX_PATH, g_app_dir, L"app\\launch.py") != 0) {
        return -1;
    }
    _snwprintf(arguments, BCE_MAX_PATH * 2, L"-B -I -S \"%ls\"", launcher);

    if (known_folder(CSIDL_PROGRAMS, programs, BCE_MAX_PATH) != 0) return -1;
    if (path_join_wide(folder, BCE_MAX_PATH, programs, L"BCE Studio") != 0) return -1;
    CreateDirectoryW(folder, NULL);
    if (path_join_wide(link, BCE_MAX_PATH, folder, SHORTCUT_NAME) == 0) {
        if (make_shortcut(link, python, arguments, g_app_dir, L"BCE Studio local workspace") != 0) {
            if (write_fallback_cmd(folder, python, arguments) != 0) rc = -1;
        }
    } else {
        rc = -1;
    }
    if (known_folder(CSIDL_DESKTOPDIRECTORY, desktop, BCE_MAX_PATH) == 0 &&
        path_join_wide(link, BCE_MAX_PATH, desktop, SHORTCUT_NAME) == 0) {
        if (make_shortcut(link, python, arguments, g_app_dir, L"BCE Studio local workspace") != 0) {
            write_fallback_cmd(desktop, python, arguments);
        }
    }
    return rc;
}

static void delete_shortcuts(void) {
    wchar_t programs[BCE_MAX_PATH], desktop[BCE_MAX_PATH], folder[BCE_MAX_PATH], path[BCE_MAX_PATH];
    if (known_folder(CSIDL_PROGRAMS, programs, BCE_MAX_PATH) == 0 &&
        path_join_wide(folder, BCE_MAX_PATH, programs, L"BCE Studio") == 0) {
        if (path_join_wide(path, BCE_MAX_PATH, folder, SHORTCUT_NAME) == 0) DeleteFileW(path);
        if (path_join_wide(path, BCE_MAX_PATH, folder, L"BCE Studio.cmd") == 0) DeleteFileW(path);
        RemoveDirectoryW(folder);
    }
    if (known_folder(CSIDL_DESKTOPDIRECTORY, desktop, BCE_MAX_PATH) == 0) {
        if (path_join_wide(path, BCE_MAX_PATH, desktop, SHORTCUT_NAME) == 0) DeleteFileW(path);
        if (path_join_wide(path, BCE_MAX_PATH, desktop, L"BCE Studio.cmd") == 0) DeleteFileW(path);
    }
}

/* ---------------- registry ---------------- */

static int registry_write(void) {
    HKEY key = NULL;
    wchar_t uninstaller[BCE_MAX_PATH], app_utf8_dummy[8];
    wchar_t value[BCE_MAX_PATH * 2];
    DWORD size_kb = 0;
    LSTATUS status;
    (void)app_utf8_dummy;
    if (!registry_enabled()) return 0;
    status = RegCreateKeyExW(HKEY_CURRENT_USER, UNINSTALL_KEY, 0, NULL, 0, KEY_WRITE, NULL, &key,
                             NULL);
    if (status != ERROR_SUCCESS) return -1;
    RegSetValueExW(key, L"DisplayName", 0, REG_SZ, (const BYTE *)L"BCE Studio",
                   (DWORD)((wcslen(L"BCE Studio") + 1) * sizeof(wchar_t)));
    RegSetValueExW(key, L"DisplayVersion", 0, REG_SZ, (const BYTE *)L"" VERSION,
                   (DWORD)((wcslen(L"" VERSION) + 1) * sizeof(wchar_t)));
    RegSetValueExW(key, L"InstallLocation", 0, REG_SZ, (const BYTE *)g_app_dir,
                   (DWORD)((wcslen(g_app_dir) + 1) * sizeof(wchar_t)));
    RegSetValueExW(key, L"NoModify", 0, REG_DWORD, (const BYTE *)&(DWORD){1}, sizeof(DWORD));
    RegSetValueExW(key, L"NoRepair", 0, REG_DWORD, (const BYTE *)&(DWORD){1}, sizeof(DWORD));
    if (path_join_wide(uninstaller, BCE_MAX_PATH, g_root, L"uninstall.exe") == 0) {
        _snwprintf(value, BCE_MAX_PATH * 2, L"\"%ls\" --uninstall", uninstaller);
        RegSetValueExW(key, L"UninstallString", 0, REG_SZ, (const BYTE *)value,
                       (DWORD)((wcslen(value) + 1) * sizeof(wchar_t)));
        _snwprintf(value, BCE_MAX_PATH * 2, L"\"%ls\" --uninstall --silent", uninstaller);
        RegSetValueExW(key, L"QuietUninstallString", 0, REG_SZ, (const BYTE *)value,
                       (DWORD)((wcslen(value) + 1) * sizeof(wchar_t)));
    }
    {
        wchar_t icon[BCE_MAX_PATH];
        if (path_join_wide(icon, BCE_MAX_PATH, g_app_dir, L"runtime\\python.exe") == 0) {
            RegSetValueExW(key, L"DisplayIcon", 0, REG_SZ, (const BYTE *)icon,
                           (DWORD)((wcslen(icon) + 1) * sizeof(wchar_t)));
        }
    }
    {
        unsigned long long bytes = 0;
        char app_utf8[BCE_MAX_PATH];
        wide_to_utf8(g_app_dir, app_utf8, sizeof(app_utf8));
        if (bce_dir_size(app_utf8, &bytes) == 0) size_kb = (DWORD)(bytes / 1024u);
        if (size_kb < 1024) size_kb = 1024;
    }
    RegSetValueExW(key, L"EstimatedSize", 0, REG_DWORD, (const BYTE *)&size_kb, sizeof(DWORD));
    RegCloseKey(key);
    return 0;
}

static void registry_delete(void) {
    if (!registry_enabled()) return;
    RegDeleteTreeW(HKEY_CURRENT_USER, UNINSTALL_KEY);
}

/* ---------------- actions ---------------- */

static int install_payload(void) {
    char err[BCE_ERR] = {0};
    char setup_utf8[BCE_MAX_PATH * 2];
    unsigned char *zip_data = NULL;
    size_t zip_len = 0;
    bce_zip zip;
    int rc = 1;
    char version[64] = "1.0.0";

    wide_to_utf8(g_setup_path, setup_utf8, sizeof(setup_utf8));
    if (bce_package_read(setup_utf8, &zip_data, &zip_len, err, sizeof(err)) != 0) {
        printf("HOLD: %s\n", err);
        return 3;
    }
    if (bce_zip_parse(zip_data, zip_len, &zip, err, sizeof(err)) != 0) {
        printf("HOLD: %s\n", err);
        free(zip_data);
        return 3;
    }
    say("Payload verified (container digest and ZIP structure).");

    {
        char app_utf8[BCE_MAX_PATH];
        int is_dir = 0;
        wide_to_utf8(g_app_dir, app_utf8, sizeof(app_utf8));
        if (BCE_PLATFORM.stat(app_utf8, &is_dir, NULL) == 0) {
            if (bce_manifest_verify(app_utf8, 1, version, sizeof(version), NULL, err, sizeof(err)) == 0) {
                say("Already installed with identical files; nothing to change.");
                rc = 0;
            } else {
                printf("HOLD: existing installation differs from this package: %s\n", err);
                rc = 4;
            }
            goto done;
        }
    }
    if (bce_mkdirs(g_root_utf8) != 0) {
        printf("HOLD: cannot create %s\n", g_root_utf8);
        goto done;
    }
    {
        wchar_t staging[BCE_MAX_PATH];
        char staging_utf8[BCE_MAX_PATH];
        char app_utf8[BCE_MAX_PATH];
        if (path_join_wide(staging, BCE_MAX_PATH, g_root, L"staging") != 0) {
            say("HOLD: installation path is too long.");
            goto done;
        }
        wide_to_utf8(staging, staging_utf8, sizeof(staging_utf8));
        bce_rmtree(staging_utf8);
        if (bce_mkdirs(staging_utf8) != 0) {
            say("HOLD: cannot create staging directory.");
            goto done;
        }
        say("Extracting payload files...");
        if (bce_zip_extract(&zip, staging_utf8, err, sizeof(err)) != 0) {
            printf("HOLD: %s\n", err);
            bce_rmtree(staging_utf8);
            goto done;
        }
        say("Verifying every installed file against manifest.bce...");
        if (bce_manifest_verify(staging_utf8, 1, version, sizeof(version), NULL, err, sizeof(err)) != 0) {
            printf("HOLD: payload integrity check failed: %s\n", err);
            bce_rmtree(staging_utf8);
            goto done;
        }
        wide_to_utf8(g_app_dir, app_utf8, sizeof(app_utf8));
        if (BCE_PLATFORM.stat(app_utf8, NULL, NULL) == 0) {
            say("HOLD: destination appeared during installation.");
            bce_rmtree(staging_utf8);
            goto done;
        }
        {
            char staging_utf8b[BCE_MAX_PATH];
            wide_to_utf8(staging, staging_utf8b, sizeof(staging_utf8b));
            if (BCE_PLATFORM.rename_path(staging_utf8b, app_utf8) != 0) {
                say("HOLD: cannot publish the installation directory.");
                bce_rmtree(staging_utf8b);
                goto done;
            }
        }
    }
    say("Installed application files.");

    {
        wchar_t uninstaller[BCE_MAX_PATH];
        if (path_join_wide(uninstaller, BCE_MAX_PATH, g_root, L"uninstall.exe") == 0) {
            CopyFileW(g_setup_path, uninstaller, FALSE);
        }
    }
    if (registry_write() != 0) say("Warning: could not write the per-user uninstall entry.");
    if (create_shortcuts() != 0) say("Warning: shortcuts could not be created.");
    printf("Installed %s %s to %s\n", PRODUCT, version, g_root_utf8);
    rc = 0;

done:
    free(zip_data);
    bce_zip_free(&zip);
    return rc;
}

static int uninstall(int force) {
    char err[BCE_ERR] = {0};
    char app_utf8[BCE_MAX_PATH];
    int is_dir = 0;
    char version[64] = {0};
    wide_to_utf8(g_app_dir, app_utf8, sizeof(app_utf8));
    if (BCE_PLATFORM.stat(app_utf8, &is_dir, NULL) != 0 || !is_dir) {
        say("BCE Studio is not installed for this user. Nothing to remove.");
        delete_shortcuts();
        registry_delete();
        return 0;
    }
    if (bce_manifest_verify(app_utf8, 1, version, sizeof(version), NULL, err, sizeof(err)) != 0) {
        if (!force) {
            printf("HOLD: installed files changed (%s)\n", err);
            say("Nothing was deleted. Review the folder or rerun with --force after a backup.");
            return 3;
        }
        say("WARNING: forced removal of a modified installation.");
    }
    say("Removing application files (workspace is preserved)...");
    if (bce_rmtree(app_utf8) != 0) {
        say("HOLD: some files could not be deleted. Close BCE Studio and retry.");
        return 3;
    }
    delete_shortcuts();
    registry_delete();
    {
        wchar_t uninstaller[BCE_MAX_PATH];
        if (path_join_wide(uninstaller, BCE_MAX_PATH, g_root, L"uninstall.exe") == 0) {
            if (!DeleteFileW(uninstaller)) {
                MoveFileExW(uninstaller, NULL, MOVEFILE_DELAY_UNTIL_REBOOT);
            }
        }
    }
    printf("Removed %s. Workspace kept at %s\\workspace\n", PRODUCT, g_root_utf8);
    return 0;
}

static int verify_install(void) {
    char err[BCE_ERR] = {0};
    char app_utf8[BCE_MAX_PATH];
    char version[64] = {0};
    int files = 0;
    int is_dir = 0;
    wide_to_utf8(g_app_dir, app_utf8, sizeof(app_utf8));
    if (BCE_PLATFORM.stat(app_utf8, &is_dir, NULL) != 0 || !is_dir) {
        printf("NOT_INSTALLED %s\n", app_utf8);
        return 3;
    }
    if (bce_manifest_verify(app_utf8, 1, version, sizeof(version), &files, err, sizeof(err)) != 0) {
        printf("HOLD: %s\n", err);
        return 3;
    }
    printf("VERIFIED %d files, version %s, location %s\n", files, version, app_utf8);
    return 0;
}

static int launch_app(int wait) {
    wchar_t python[BCE_MAX_PATH], launcher[BCE_MAX_PATH], workspace[BCE_MAX_PATH];
    wchar_t command[BCE_MAX_PATH * 3];
    STARTUPINFOW startup;
    PROCESS_INFORMATION process;
    char workspace_utf8[BCE_MAX_PATH];
    if (path_join_wide(python, BCE_MAX_PATH, g_app_dir, L"runtime\\python.exe") != 0 ||
        path_join_wide(launcher, BCE_MAX_PATH, g_app_dir, L"app\\launch.py") != 0 ||
        path_join_wide(workspace, BCE_MAX_PATH, g_root, L"workspace") != 0) {
        say("HOLD: installation path is too long.");
        return 3;
    }
    wide_to_utf8(workspace, workspace_utf8, sizeof(workspace_utf8));
    bce_mkdirs(workspace_utf8);
    _snwprintf(command, BCE_MAX_PATH * 3, L"\"%ls\" -B -I -S \"%ls\" --data \"%ls\"", python,
               launcher, workspace);
    memset(&startup, 0, sizeof(startup));
    startup.cb = sizeof(startup);
    memset(&process, 0, sizeof(process));
    if (!CreateProcessW(NULL, command, NULL, NULL, FALSE, CREATE_NEW_CONSOLE, NULL, g_app_dir,
                        &startup, &process)) {
        say("HOLD: could not start the application.");
        return 3;
    }
    if (wait) WaitForSingleObject(process.hProcess, 15000);
    CloseHandle(process.hThread);
    CloseHandle(process.hProcess);
    say("BCE Studio started in a new window. The browser opens on 127.0.0.1 only.");
    return 0;
}

static void usage(void) {
    printf("BCE Studio %s setup\n", VERSION);
    printf("  (no arguments)     install and launch\n");
    printf("  --install          install only\n");
    printf("  --no-launch        do not open the application after install\n");
    printf("  --uninstall        remove the application, keep the workspace\n");
    printf("  --force            with --uninstall: remove modified files\n");
    printf("  --verify           verify the installed files\n");
    printf("  --launch           start the installed application\n");
    printf("  --info             show paths and version\n");
    printf("  --silent           no prompts, no pause\n");
    printf("  --help             this text\n");
}

static int is_admin_shell(void) {
    HANDLE token = NULL;
    TOKEN_ELEVATION elevation;
    DWORD size = sizeof(elevation);
    int admin = 0;
    if (OpenProcessToken(GetCurrentProcess(), TOKEN_QUERY, &token)) {
        if (GetTokenInformation(token, TokenElevation, &elevation, size, &size)) {
            admin = elevation.TokenIsElevated ? 1 : 0;
        }
        CloseHandle(token);
    }
    return admin;
}

static int run(int argc, char **argv) {
    int do_install = 0, do_uninstall = 0, do_verify = 0, do_launch = 0, no_launch = 0;
    int force = 0, silent = 0, info = 0;
    int rc = 0;
    int i;

    SetConsoleOutputCP(CP_UTF8);
    if (GetModuleFileNameW(NULL, g_setup_path, BCE_MAX_PATH) == 0) {
        say("HOLD: cannot determine the setup path.");
        return 3;
    }
    for (i = 1; i < argc; i++) {
        const char *arg = argv[i];
        if (strcmp(arg, "--install") == 0) do_install = 1;
        else if (strcmp(arg, "--uninstall") == 0) do_uninstall = 1;
        else if (strcmp(arg, "--verify") == 0) do_verify = 1;
        else if (strcmp(arg, "--launch") == 0) do_launch = 1;
        else if (strcmp(arg, "--no-launch") == 0) no_launch = 1;
        else if (strcmp(arg, "--force") == 0) force = 1;
        else if (strcmp(arg, "--silent") == 0 || strcmp(arg, "/S") == 0) silent = 1;
        else if (strcmp(arg, "--info") == 0) info = 1;
        else if (strcmp(arg, "--version") == 0) { printf("%s %s\n", PRODUCT, VERSION); return 0; }
        else if (strcmp(arg, "--help") == 0 || strcmp(arg, "/?") == 0) { usage(); return 0; }
        else {
            printf("Unknown option: %s\n", arg);
            usage();
            return 2;
        }
    }
    if (!do_install && !do_uninstall && !do_verify && !do_launch && !info) do_install = 1;

    if (resolve_root() != 0) {
        say("HOLD: LOCALAPPDATA is unavailable.");
        return 3;
    }
    if (path_join_wide(g_app_dir, BCE_MAX_PATH, g_root, L"" APP_DIR_NAME) != 0) {
        say("HOLD: installation path is too long.");
        return 3;
    }

    if (info) {
        printf("%s %s\n", PRODUCT, VERSION);
        printf("root:      %s\n", g_root_utf8);
        printf("app:       %s\\%s\n", g_root_utf8, APP_DIR_NAME);
        printf("workspace: %s\\workspace\n", g_root_utf8);
        printf("elevated:  %s\n", is_admin_shell() ? "yes (not required)" : "no (expected)");
        return 0;
    }

    line();
    printf("%s %s - per-user, offline installation\n", PRODUCT, VERSION);
    printf("Install root: %s\n", g_root_utf8);
    line();

    if (do_uninstall) {
        rc = uninstall(force);
        if (!silent && rc != 0) ask_continue();
        return rc;
    }
    if (do_verify) {
        rc = verify_install();
        if (!silent && rc != 0) ask_continue();
        return rc;
    }
    if (do_launch) {
        rc = launch_app(0);
        if (!silent && rc != 0) ask_continue();
        return rc;
    }

    rc = install_payload();
    if (rc != 0) {
        say("Installation did not complete. Nothing was registered.");
        if (!silent) ask_continue();
        return rc;
    }
    if (!no_launch) {
        int launched = launch_app(0);
        if (launched != 0) rc = launched;
    } else {
        say("Start it from the Start Menu shortcut \"BCE Studio\".");
    }
    if (!silent) {
        say("You can reinstall the same version at any time; the workspace is never touched.");
        ask_continue();
    }
    return rc;
}

int main(int argc, char **argv) {
    /* Shell links need COM; without this every shortcut silently fell back to a
       .cmd wrapper. Initialisation failure is not fatal: the fallback stays. */
    HRESULT hr = CoInitializeEx(NULL, COINIT_APARTMENTTHREADED | COINIT_DISABLE_OLE1DDE);
    int code = run(argc, argv);
    if (SUCCEEDED(hr)) CoUninitialize();
    return code;
}
