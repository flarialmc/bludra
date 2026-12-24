# Licences of what is in `win64.types`

`tools/winapi/make.py` makes the file `win64.types` from the sources below. Keep this page beside every copy of it.

| Source | Version | Licence |
|---|---|---|
| `Windows.Win32.winmd` of the crate `windows-default` 0.103.0, https://github.com/microsoft/windows-rs | commit 33d4acfeb5b690b75a9fb825fcc6fc6e4f608848 | MIT or Apache 2.0; used here under MIT. Copyright (c) Microsoft Corporation |
| `generation/WinSDK/enums.json`, https://github.com/microsoft/win32metadata | commit d6d7983138d82991cdaf76f855dc0ab3b70bb8a5 | MIT. Copyright (c) Microsoft Corporation |
| `Include/`, https://github.com/microsoft/libHttpClient | commit 6240847ef7aeef195baa87f1d0927bbb64f8c855 | MIT. Copyright (c) 2017 Microsoft Corporation |
| `Include/xsapi-c/`, https://github.com/microsoft/xbox-live-api | commit 9ba5490016e3d4665c995d5fa0a90af91b9f9c3e | MIT. Copyright (c) Microsoft Corporation |
| `Platforms/Windows/Include/`, https://github.com/PlayFab/PlayFabMultiplayerUnreal | commit c5bb23df608ded32cc35b4c15619a0f86d4d3824 | MIT. Copyright (c) Microsoft Corporation |
| `dev/WindowsAppRuntime_BootstrapDLL/MddBootstrap.h`, https://github.com/microsoft/WindowsAppSDK | commit d0eba8e0d1a125ea97abefda6ce5a9ab5f4cef50 | MIT. Copyright (c) Microsoft Corporation |
| `ordlookup/`, https://github.com/erocarrera/pefile | v2024.8.26 | MIT. Copyright (c) 2004-2024 Ero Carrera |
| `mingw-w64-headers/crt/`, https://github.com/mingw-w64/mingw-w64: only files that say of themselves that they are in the public domain | commit fa932e4a585d459b0bb63ffae29fd74b8a67a24a | public domain |
| `own.h`, `uses.txt` | this repository | that of this repository |

The MIT licence, for all sources above that have it:

> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

# Licences of what is in `ndk.types`

`tools/winapi/ndk.py` makes it from the C headers of the Android NDK r27c: names, types, sizes and values, no text and no code.

| Source | Licence |
|---|---|
| bionic, Android's C library | BSD |
| The headers of Android itself, `android/`, `aaudio/`, `camera/`, `media/`, `jni.h` | Apache 2.0. Copyright (C) The Android Open Source Project |
| Those of the Linux kernel as bionic has them | their first lines: "contains only constants, structures, and macros generated from the original header, and thus, contains no copyrightable information" |
| EGL, OpenGL ES, OpenSL ES | MIT or Apache 2.0. Copyright (c) The Khronos Group Inc. |
| `zlib.h` | zlib. Copyright (C) Jean-loup Gailly and Mark Adler |
