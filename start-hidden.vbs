' 无窗口启动 codebuddy2openai，供任务计划程序调用
Set sh = CreateObject("WScript.Shell")
sh.CurrentDirectory = "C:\Users\R00010454\CodeBuddy\20261111083945\codebuddy2openai"
sh.Run """run-silent.bat""", 0, False
