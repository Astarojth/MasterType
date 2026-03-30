Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

baseDir = fso.GetParentFolderName(WScript.ScriptFullName)
startupDir = shell.SpecialFolders("Startup")
shortcutPath = startupDir & "\MasterType V5.lnk"
targetPath = baseDir & "\start_all_silent.vbs"
iconPath = baseDir & "\assets\icon.ico"

If Not fso.FileExists(targetPath) Then
    MsgBox "Startup script not found:" & vbCrLf & targetPath, vbCritical, "MasterType V5"
    WScript.Quit 1
End If

Set shortcut = shell.CreateShortcut(shortcutPath)
shortcut.TargetPath = targetPath
shortcut.WorkingDirectory = baseDir
shortcut.WindowStyle = 7
shortcut.Description = "MasterType V5 silent startup"
If fso.FileExists(iconPath) Then
    shortcut.IconLocation = iconPath
End If
shortcut.Save

MsgBox "Startup installed." & vbCrLf & "MasterType V5 will launch silently after Windows sign-in.", vbInformation, "MasterType V5"
