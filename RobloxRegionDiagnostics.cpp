// Roblox Region Diagnostics - Windows C++ utility
// Read-only diagnostics: this program does NOT spoof location, change proxy
// settings, modify Roblox, or bypass account/region restrictions.

#define UNICODE
#define _UNICODE
#include <windows.h>
#include <winhttp.h>
#include <iostream>
#include <string>

#pragma comment(lib, "winhttp.lib")

static void PrintLine(const wchar_t* label, const wchar_t* value) {
    std::wcout << label << (value && *value ? value : L"(not available / not set)") << L"\n";
}

int wmain() {
    std::wcout << L"==========================================\n";
    std::wcout << L"       ROBLOX REGION DIAGNOSTICS\n";
    std::wcout << L"==========================================\n\n";

    wchar_t geoName[16] = {};
    int geoLen = GetUserDefaultGeoName(geoName, static_cast<int>(sizeof(geoName) / sizeof(geoName[0])));
    if (geoLen > 0) {
        PrintLine(L"Windows geographic region code: ", geoName);
    } else {
        std::wcout << L"Windows geographic region code: (unavailable)\n";
    }

    wchar_t localeName[LOCALE_NAME_MAX_LENGTH] = {};
    if (GetUserDefaultLocaleName(localeName, LOCALE_NAME_MAX_LENGTH) > 0) {
        PrintLine(L"Windows user locale: ", localeName);
    } else {
        std::wcout << L"Windows user locale: (unavailable)\n";
    }

    DYNAMIC_TIME_ZONE_INFORMATION tz{};
    DWORD tzResult = GetDynamicTimeZoneInformation(&tz);
    if (tzResult != TIME_ZONE_ID_INVALID) {
        PrintLine(L"Windows time zone: ", tz.TimeZoneKeyName);
        PrintLine(L"Time zone display name: ", tz.StandardName);
    } else {
        std::wcout << L"Windows time zone: (unavailable)\n";
    }

    std::wcout << L"\n--- Current-user Internet proxy configuration ---\n";
    WINHTTP_CURRENT_USER_IE_PROXY_CONFIG ieProxy{};
    if (WinHttpGetIEProxyConfigForCurrentUser(&ieProxy)) {
        std::wcout << L"Automatic proxy detection: "
                   << (ieProxy.fAutoDetect ? L"enabled" : L"disabled") << L"\n";
        PrintLine(L"Automatic configuration URL: ", ieProxy.lpszAutoConfigUrl);
        PrintLine(L"Proxy server: ", ieProxy.lpszProxy);
        PrintLine(L"Proxy bypass list: ", ieProxy.lpszProxyBypass);

        if (ieProxy.lpszAutoConfigUrl) GlobalFree(ieProxy.lpszAutoConfigUrl);
        if (ieProxy.lpszProxy) GlobalFree(ieProxy.lpszProxy);
        if (ieProxy.lpszProxyBypass) GlobalFree(ieProxy.lpszProxyBypass);
    } else {
        std::wcout << L"Could not read current-user proxy settings ("
                   << GetLastError() << L").\n";
    }

    std::wcout << L"\n--- WinHTTP system proxy configuration ---\n";
    WINHTTP_PROXY_INFO systemProxy{};
    if (WinHttpGetDefaultProxyConfiguration(&systemProxy)) {
        if (systemProxy.dwAccessType == WINHTTP_ACCESS_TYPE_NO_PROXY) {
            std::wcout << L"WinHTTP proxy mode: direct connection\n";
        } else if (systemProxy.dwAccessType == WINHTTP_ACCESS_TYPE_NAMED_PROXY) {
            std::wcout << L"WinHTTP proxy mode: named proxy\n";
            PrintLine(L"WinHTTP proxy: ", systemProxy.lpszProxy);
            PrintLine(L"WinHTTP bypass list: ", systemProxy.lpszProxyBypass);
        } else {
            std::wcout << L"WinHTTP proxy mode: " << systemProxy.dwAccessType << L"\n";
        }
        if (systemProxy.lpszProxy) GlobalFree(systemProxy.lpszProxy);
        if (systemProxy.lpszProxyBypass) GlobalFree(systemProxy.lpszProxyBypass);
    } else {
        std::wcout << L"Could not read WinHTTP proxy configuration ("
                   << GetLastError() << L").\n";
    }

    std::wcout << L"\n==========================================\n";
    std::wcout << L"Important: these are Windows settings only.\n";
    std::wcout << L"They do not reveal or change your Roblox account\n";
    std::wcout << L"location, public IP geolocation, or chat permissions.\n";
    std::wcout << L"No settings have been modified.\n";
    std::wcout << L"==========================================\n\n";
    std::wcout << L"Press Enter to exit...";
    std::wstring wait;
    std::getline(std::wcin, wait);
    return 0;
}
