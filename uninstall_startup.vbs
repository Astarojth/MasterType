Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

startupDir = shell.SpecialFolders("Startup")
shortcutPath = startupDir & "\MasterType V5.lnk"

If fso.FileExists(shortcutPath) Then
    fso.DeleteFile shortcutPath, True
    MsgBox "Startup removed.", vbInformation, "MasterType V5"
Else
    MsgBox "No startup entry was found.", vbExclamation, "MasterType V5"
End If
