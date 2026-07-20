Set oWS = WScript.CreateObject("WScript.Shell")
sDesktop = oWS.SpecialFolders("Desktop")
Set oFSO = CreateObject("Scripting.FileSystemObject")

' Supprimer tous les anciens raccourcis Supervisor sur le bureau
Dim oFolder, oFile
Set oFolder = oFSO.GetFolder(sDesktop)
For Each oFile In oFolder.Files
    If InStr(LCase(oFile.Name), "supervisor") > 0 And InStr(LCase(oFile.Name), ".lnk") > 0 Then
        oFSO.DeleteFile oFile.Path, True
    End If
Next

' Nom du raccourci (sans emoji pour la compatibilité maximale)
Dim shortcutName
shortcutName = "Aura Systeme Supervisor.lnk"

' Créer le raccourci
Set oLink = oWS.CreateShortcut(sDesktop & "\" & shortcutName)
oLink.TargetPath       = "C:\Users\Onel Bat\Desktop\Aura_Mindset\LANCER_SUPERVISEUR.bat"
oLink.WorkingDirectory = "C:\Users\Onel Bat\Desktop\Aura_Mindset"
oLink.Description      = "Superviseur Aura Mindset - Verification et Corrections Automatiques"
oLink.WindowStyle      = 1
oLink.IconLocation     = "%SystemRoot%\System32\shell32.dll,14"
oLink.Save

WScript.Echo "Raccourci cree : " & sDesktop & "\" & shortcutName
