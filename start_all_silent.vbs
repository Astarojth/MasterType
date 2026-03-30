Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

baseDir = fso.GetParentFolderName(WScript.ScriptFullName)

If Not IsRunning("start_server.exe") Then
    shell.Run """" & baseDir & "\start_server.exe""", 0, False
    WScript.Sleep 2000
End If

If Not IsRunning("start_client.exe") Then
    shell.Run """" & baseDir & "\start_client.exe""", 0, False
End If

Function IsRunning(processName)
    Set execObj = shell.Exec("cmd /c tasklist /fi ""imagename eq " & processName & """")
    output = LCase(execObj.StdOut.ReadAll())
    IsRunning = (InStr(output, LCase(processName)) > 0)
End Function
