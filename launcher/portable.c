/*
 * Prism USB handoff. No installation, privileges, hooks or persistent settings.
 * The original image and working directory are released when wWinMain returns.
 * A visible Windows console waits for the local PyInstaller session and removes
 * only its unique local executable and the empty directory we just created.
 */
#define WIN32_LEAN_AND_MEAN
#define UNICODE
#define _UNICODE
#include <windows.h>
#include <objbase.h>
#include <strsafe.h>

static int problem(const wchar_t *text) {
    MessageBoxW(NULL, text, L"Prism | Security simulation", MB_ICONERROR | MB_OK);
    return 1;
}

int WINAPI wWinMain(HINSTANCE instance, HINSTANCE prev, PWSTR args, int show) {
    (void)prev; (void)args; (void)show;
    wchar_t temp[MAX_PATH], volume[MAX_PATH], shell[MAX_PATH], folder[MAX_PATH];
    wchar_t filename[MAX_PATH], guid[40], command[1024];
    GUID id;
    DWORD n = GetTempPathW(MAX_PATH, temp);
    if (!n || n > MAX_PATH - 100 || temp[1] != L':' ||
        !GetVolumePathNameW(temp, volume, MAX_PATH) || GetDriveTypeW(volume) != DRIVE_FIXED)
        return problem(L"Prism needs a writable temporary folder on a local fixed drive.");

    n = GetSystemDirectoryW(shell, MAX_PATH);
    if (!n || n >= MAX_PATH - 10 || FAILED(StringCchCatW(shell, MAX_PATH, L"\\cmd.exe")))
        return problem(L"The Windows command processor is unavailable.");

    HRSRC res = FindResourceW(instance, MAKEINTRESOURCEW(101), RT_RCDATA);
    HGLOBAL handle = res ? LoadResource(instance, res) : NULL;
    const void *data = handle ? LockResource(handle) : NULL;
    DWORD size = res ? SizeofResource(instance, res) : 0;
    if (!data || size < 2 || ((const BYTE*)data)[0] != 'M' || ((const BYTE*)data)[1] != 'Z')
        return problem(L"The embedded Prism session could not be read.");

    if (FAILED(CoCreateGuid(&id)) || !StringFromGUID2(&id, guid, 40) ||
        FAILED(StringCchPrintfW(folder, MAX_PATH, L"%lsPrism-%ls", temp, guid)) ||
        FAILED(StringCchPrintfW(filename, MAX_PATH, L"%ls\\PrismSession.exe", folder)))
        return problem(L"Could not prepare a private session path.");

    /* The console bootloader shares this visible console. A console command
       runs synchronously, so cleanup starts only after the session finishes.
       Only a system-generated GUID is interpolated into the command. No shell
       parsing of the USB path, username, temp path, arguments or user input.
       /D disables Command Processor AutoRun. No hidden or detached process. */
    if (FAILED(StringCchPrintfW(command, 1024,
            L"cmd.exe /D /V:OFF /Q /C \"title Prism - Portable session"
            L" & echo PRISM 1.1    /    SECURITY SIMULATOR"
            L" & echo Preparing an offline simulation. Wait for the dashboard before ejecting the USB."
            L" & .\\Prism-%ls\\PrismSession.exe"
            L" & del /q .\\Prism-%ls\\PrismSession.exe"
            L" & rd .\\Prism-%ls\"", guid, guid, guid)))
        return problem(L"Could not prepare the local session.");

    if (!CreateDirectoryW(folder, NULL))
        return problem(L"Could not create a new temporary directory.");
    HANDLE output = CreateFileW(filename, GENERIC_WRITE, 0, NULL, CREATE_NEW,
                                FILE_ATTRIBUTE_NORMAL, NULL);
    if (output == INVALID_HANDLE_VALUE) {
        RemoveDirectoryW(folder);
        return problem(L"Could not create the local session file.");
    }
    DWORD written = 0;
    BOOL ok = WriteFile(output, data, size, &written, NULL) && written == size
              && FlushFileBuffers(output);
    CloseHandle(output);
    if (ok) {
        /* These changes apply to this process tree only. */
        ok = SetEnvironmentVariableW(L"TEMP", folder) &&
             SetEnvironmentVariableW(L"TMP", folder);
    }
    if (ok) {
        STARTUPINFOW si = {0};
        PROCESS_INFORMATION pi = {0};
        si.cb = sizeof(si);
        ok = CreateProcessW(shell, command, NULL, NULL, FALSE, CREATE_NEW_CONSOLE,
                            NULL, temp, &si, &pi);
        if (ok) {
            CloseHandle(pi.hThread);
            CloseHandle(pi.hProcess);
            return 0;
        }
    }
    DeleteFileW(filename);
    RemoveDirectoryW(folder);
    return problem(L"Prism could not start a local session. Check available disk space and local policy.");
}
