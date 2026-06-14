import tkinter as tk

TEXT = "GL DesktopText22 sanitized real-window probe 2026-06-06"
TITLE = "DesktopText22ProbeWindow - Whitelisted Local Test"

root = tk.Tk()
root.title(TITLE)
root.geometry("820x420+120+120")
root.configure(bg="#f7f8fb")
root.attributes("-topmost", True)
root.after(1200, lambda: root.attributes("-topmost", False))

frame = tk.Frame(root, bg="#ffffff", padx=28, pady=24, highlightbackground="#d7e4e7", highlightthickness=1)
frame.pack(fill="both", expand=True, padx=24, pady=24)

title = tk.Label(frame, text="DesktopText-22 白名单真实窗口测试", font=("Microsoft YaHei", 20, "bold"), bg="#ffffff", fg="#17202a")
title.pack(anchor="w")

hint = tk.Label(frame, text="这个窗口只用于截图和可访问文本摘要 probe；没有发送、保存、删除或外网行为。", font=("Microsoft YaHei", 11), bg="#ffffff", fg="#4d5e6c")
hint.pack(anchor="w", pady=(8, 18))

label = tk.Label(frame, text="固定测试文本", font=("Microsoft YaHei", 12, "bold"), bg="#ffffff", fg="#17202a")
label.pack(anchor="w")

text = tk.Text(frame, height=4, wrap="word", font=("Consolas", 15), bg="#fbfdff", fg="#17202a", highlightbackground="#9ebbc0", highlightthickness=1)
text.insert("1.0", TEXT)
text.configure(state="disabled")
text.pack(fill="x", pady=(8, 18))

status = tk.Label(frame, text=f"char_count={len(TEXT)} | side_effect=NONE | whitelist=DesktopText22ProbeWindow", font=("Consolas", 11), bg="#eef7f6", fg="#116466", padx=12, pady=10)
status.pack(fill="x")

root.mainloop()
