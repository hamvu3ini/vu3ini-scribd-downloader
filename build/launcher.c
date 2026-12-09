/* VU3INI Scribd Downloader launcher: starts runtime\pythonw.exe app\main.pyw from the exe's folder. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <wchar.h>

int WINAPI wWinMain(HINSTANCE h, HINSTANCE p, PWSTR cmd, int show) {
    wchar_t dir[MAX_PATH], py[MAX_PATH], script[MAX_PATH], line[3 * MAX_PATH];
    DWORD n = GetModuleFileNameW(NULL, dir, MAX_PATH);
    if (n == 0 || n >= MAX_PATH) return 1;
    wchar_t *slash = wcsrchr(dir, L'\\');
    if (!slash) return 1;
    *slash = 0;
    if (swprintf(py, MAX_PATH, L"%ls\\runtime\\pythonw.exe", dir) < 0) return 1;
    if (swprintf(script, MAX_PATH, L"%ls\\app\\main.pyw", dir) < 0) return 1;
    if (GetFileAttributesW(py) == INVALID_FILE_ATTRIBUTES || GetFileAttributesW(script) == INVALID_FILE_ATTRIBUTES) {
        MessageBoxW(NULL, L"Some program files are missing. Please reinstall VU3INI Scribd Downloader.",
                    L"VU3INI Scribd Downloader", MB_ICONERROR);
        return 2;
    }
    if (swprintf(line, 3 * MAX_PATH, L"\"%ls\" -s \"%ls\"", py, script) < 0) return 1;
    STARTUPINFOW si = { sizeof(si) };
    PROCESS_INFORMATION pi;
    if (!CreateProcessW(py, line, NULL, NULL, FALSE, 0, NULL, dir, &si, &pi)) {
        MessageBoxW(NULL, L"Could not start the program.", L"VU3INI Scribd Downloader", MB_ICONERROR);
        return 3;
    }
    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
    return 0;
}
