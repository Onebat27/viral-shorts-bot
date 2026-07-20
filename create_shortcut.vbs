Set oWS = WScript.CreateObject("WScript.Shell")
Set oLink = oWS.CreateShortcut(oWS.SpecialFolders("Desktop") & "\🔥 AURA MINDSET.lnk")
oLink.TargetPath = "C:\Users\Onel Bat\Desktop\Aura_Mindset\LANCER_AURA_MINDSET.bat"
oLink.WorkingDirectory = "C:\Users\Onel Bat\Desktop\Aura_Mindset"
oLink.WindowStyle = 1
oLink.Description = "Aura Mindset - Production automatique YouTube Shorts"
oLink.IconLocation = "C:\Windows\System32\imageres.dll, 14"
oLink.Save
WScript.Echo "Raccourci créé sur le bureau !"
