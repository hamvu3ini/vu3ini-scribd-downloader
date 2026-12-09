; VU3INI Scribd Downloader - setup wizard (NSIS 3, Modern UI 2)
Unicode true
ManifestDPIAware true
SetCompressor /SOLID lzma
SetCompressorDictSize 64

!define APPNAME   "VU3INI Scribd Downloader"
!define VERSION   "1.0.0"
!define PUBLISHER "Sasanka Boruah (VU3INI)"
!define EMAIL     "hamvu3ini@gmail.com"
!define EXE       "VU3INI Scribd Downloader.exe"
!define UNINST    "Software\Microsoft\Windows\CurrentVersion\Uninstall\VU3INI Scribd Downloader"
!define STAGE     "/home/claude/work/stage"

!include "MUI2.nsh"
!include "x64.nsh"
!include "LogicLib.nsh"
!include "FileFunc.nsh"

Name "${APPNAME} ${VERSION}"
OutFile "/home/claude/work/out/VU3INI_Scribd_Downloader_Setup_v${VERSION}.exe"
InstallDir "$PROGRAMFILES64\${APPNAME}"
InstallDirRegKey HKLM "${UNINST}" "InstallLocation"
RequestExecutionLevel admin
ShowInstDetails show
ShowUninstDetails show
BrandingText "${APPNAME} ${VERSION}  |  ${PUBLISHER}"

VIProductVersion "${VERSION}.0"
VIAddVersionKey "ProductName" "${APPNAME}"
VIAddVersionKey "ProductVersion" "${VERSION}"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "CompanyName" "${PUBLISHER}"
VIAddVersionKey "FileDescription" "${APPNAME} Setup"
VIAddVersionKey "LegalCopyright" "Sasanka Boruah, VU3INI. Personal use only."

!define MUI_ICON "app.ico"
!define MUI_UNICON "app.ico"
!define MUI_HEADERIMAGE
!define MUI_HEADERIMAGE_RIGHT
!define MUI_HEADERIMAGE_BITMAP "header.bmp"
!define MUI_HEADERIMAGE_UNBITMAP "header.bmp"
!define MUI_WELCOMEFINISHPAGE_BITMAP "wizard.bmp"
!define MUI_UNWELCOMEFINISHPAGE_BITMAP "wizard.bmp"
!define MUI_ABORTWARNING
!define MUI_FINISHPAGE_NOAUTOCLOSE
!define MUI_UNFINISHPAGE_NOAUTOCLOSE

!define MUI_WELCOMEPAGE_TITLE "Welcome to ${APPNAME} ${VERSION}"
!define MUI_WELCOMEPAGE_TEXT "This wizard installs ${APPNAME} by Sasanka Boruah (VU3INI).$\r$\n$\r$\nEverything the app needs (Python, all libraries, Chrome for Testing and the download engine) is inside this setup, so no internet connection is needed to install it.$\r$\n$\r$\nThe app is for personal use only. You will be asked to accept the Terms of Use on the next page.$\r$\n$\r$\nClick Next to continue."
!insertmacro MUI_PAGE_WELCOME

!define MUI_LICENSEPAGE_TEXT_TOP "Please read the Terms of Use. Scroll down to see all of it."
!define MUI_LICENSEPAGE_TEXT_BOTTOM "By clicking I Agree you accept these terms, you agree to use the software for personal use only, and you accept that you alone are responsible for how you use it."
!insertmacro MUI_PAGE_LICENSE "terms.txt"
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES

!define MUI_FINISHPAGE_TITLE "${APPNAME} is installed"
!define MUI_FINISHPAGE_TEXT "${APPNAME} ${VERSION} has been installed.$\r$\n$\r$\nYou can start it from the Start menu or the desktop. Questions: ${EMAIL}"
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_TEXT "Start ${APPNAME} now"
!define MUI_FINISHPAGE_RUN_FUNCTION RunAppAsUser
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_WELCOME
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_UNPAGE_FINISH

!insertmacro MUI_LANGUAGE "English"

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "${APPNAME} needs 64-bit Windows 10 or 11."
    Abort
  ${EndIf}
  SetRegView 64
  ; refuse while the app is running (files would be locked)
  System::Call 'kernel32::CreateMutex(p 0, i 0, t "VU3INI_Scribd_Setup_Mutex") p .r1 ?e'
  Pop $R0
  ${If} $R0 = 183
    MessageBox MB_ICONEXCLAMATION "The setup is already running."
    Abort
  ${EndIf}
FunctionEnd

Function RunAppAsUser
  ; start through Explorer so the app runs as the normal user, not elevated
  Exec '"$WINDIR\explorer.exe" "$INSTDIR\${EXE}"'
FunctionEnd

Section "!${APPNAME} (required)" SecMain
  SectionIn RO
  SetOverwrite on
  DetailPrint "Removing files from an earlier version..."
  RMDir /r "$INSTDIR\app"
  RMDir /r "$INSTDIR\runtime"
  RMDir /r "$INSTDIR\chrome"

  SetOutPath "$INSTDIR"
  DetailPrint "Installing the launcher..."
  File "${STAGE}\${EXE}"
  File "app.ico"

  DetailPrint "Installing the app and the download engine..."
  SetOutPath "$INSTDIR\app"
  File /r "${STAGE}\app\*.*"

  DetailPrint "Installing Python 3.12 and the libraries (this takes a moment)..."
  SetOutPath "$INSTDIR\runtime"
  File /r "${STAGE}\runtime\*.*"

  DetailPrint "Installing Chrome for Testing 158 and ChromeDriver..."
  SetOutPath "$INSTDIR\chrome"
  File /r "${STAGE}\chrome\*.*"

  DetailPrint "Installing licences..."
  SetOutPath "$INSTDIR\licenses"
  File /r "${STAGE}\licenses\*.*"
  File "/oname=Terms of Use.txt" "terms.txt"

  SetOutPath "$INSTDIR"
  DetailPrint "Writing the uninstaller..."
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  WriteRegStr HKLM "${UNINST}" "DisplayName" "${APPNAME}"
  WriteRegStr HKLM "${UNINST}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKLM "${UNINST}" "Publisher" "${PUBLISHER}"
  WriteRegStr HKLM "${UNINST}" "Contact" "${EMAIL}"
  WriteRegStr HKLM "${UNINST}" "DisplayIcon" "$INSTDIR\app.ico"
  WriteRegStr HKLM "${UNINST}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKLM "${UNINST}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegStr HKLM "${UNINST}" "QuietUninstallString" '"$INSTDIR\Uninstall.exe" /S'
  WriteRegDWORD HKLM "${UNINST}" "NoModify" 1
  WriteRegDWORD HKLM "${UNINST}" "NoRepair" 1
  ${GetSize} "$INSTDIR" "/S=0K" $0 $1 $2
  IntFmt $0 "0x%08X" $0
  WriteRegDWORD HKLM "${UNINST}" "EstimatedSize" "$0"
  DetailPrint "Done."
SectionEnd

Section "Start menu shortcuts" SecStart
  SetShellVarContext all
  CreateDirectory "$SMPROGRAMS\${APPNAME}"
  CreateShortcut "$SMPROGRAMS\${APPNAME}\${APPNAME}.lnk" "$INSTDIR\${EXE}" "" "$INSTDIR\app.ico" 0 SW_SHOWNORMAL "" "Save Scribd documents as PDF, DOCX or TXT"
  CreateShortcut "$SMPROGRAMS\${APPNAME}\Terms of Use.lnk" "$INSTDIR\licenses\Terms of Use.txt"
  CreateShortcut "$SMPROGRAMS\${APPNAME}\Uninstall ${APPNAME}.lnk" "$INSTDIR\Uninstall.exe" "" "$INSTDIR\app.ico" 0
SectionEnd

Section "Desktop shortcut" SecDesk
  SetShellVarContext all
  CreateShortcut "$DESKTOP\${APPNAME}.lnk" "$INSTDIR\${EXE}" "" "$INSTDIR\app.ico" 0 SW_SHOWNORMAL "" "Save Scribd documents as PDF, DOCX or TXT"
SectionEnd

!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
  !insertmacro MUI_DESCRIPTION_TEXT ${SecMain} "The app, Python 3.12 with all libraries, Chrome for Testing and the download engine. About 620 MB."
  !insertmacro MUI_DESCRIPTION_TEXT ${SecStart} "Add the app, the Terms of Use and the uninstaller to the Start menu."
  !insertmacro MUI_DESCRIPTION_TEXT ${SecDesk} "Put a shortcut to the app on the desktop."
!insertmacro MUI_FUNCTION_DESCRIPTION_END

Function un.onInit
  SetRegView 64
FunctionEnd

Section "Uninstall"
  SetShellVarContext all
  DetailPrint "Removing shortcuts..."
  Delete "$DESKTOP\${APPNAME}.lnk"
  RMDir /r "$SMPROGRAMS\${APPNAME}"
  DetailPrint "Removing program files..."
  RMDir /r "$INSTDIR\app"
  RMDir /r "$INSTDIR\runtime"
  RMDir /r "$INSTDIR\chrome"
  RMDir /r "$INSTDIR\licenses"
  Delete "$INSTDIR\${EXE}"
  Delete "$INSTDIR\app.ico"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  DeleteRegKey HKLM "${UNINST}"
  ; user data lives in the profile of whoever ran the app
  SetShellVarContext current
  IfSilent done
  MessageBox MB_YESNO|MB_ICONQUESTION "Also remove your settings, history and logs?$\r$\n(Downloaded documents are never removed.)" IDNO done
    RMDir /r "$APPDATA\${APPNAME}"
    RMDir /r "$LOCALAPPDATA\${APPNAME}"
  done:
  DetailPrint "${APPNAME} has been removed."
SectionEnd
