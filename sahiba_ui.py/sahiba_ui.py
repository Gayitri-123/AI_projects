import tkinter as tk
from tkinter import ttk

LYRICS = [
    "Sahiba, samundar, meri aankho me rah gaye",
    "Ham aate-aate jaana, teri yaado me reh gaye",
    "Ye palke gawahi hai, ham raato me reh gaye",
    "Jo vaade kiye saare, bas baato me reh gaye",
    "",
    "Baato-baato me hi, khwabo-khwabo me hi mere qareeb hai tu",
    "Teri talab mujhko, teri talab, jaana, ho to kabhi ru-ba-ru",
    "Shor-sharaba jo seene me hai mere, kaise bayaan mai karu?",
    "Haal jo mera hai, mai kis ko batau?",
    "",
    "Mere sahiba, dil na kiraaye ka, thoda to sambhalo na",
    "Nazuk hai yeh, toot jaata hai"
]

class LyricsPlayer:
    def __init__(self, root):
        self.root = root
        root.title("Sahiba - Lyrics Player")
        root.geometry("720x420")

        self.playing = False
        self.index = 0
        self.after_id = None

        # Top bar
        top = ttk.Frame(root, padding=10)
        top.pack(fill="x")

        ttk.Label(top, text="🎵 Sahiba Lyrics Player", font=("Segoe UI", 14, "bold")).pack(side="left")

        # Controls
        controls = ttk.Frame(root, padding=(10, 0, 10, 10))
        controls.pack(fill="x")

        self.play_btn = ttk.Button(controls, text="Play", command=self.toggle_play)
        self.play_btn.pack(side="left")

        ttk.Button(controls, text="Restart", command=self.restart).pack(side="left", padx=8)

        ttk.Label(controls, text="Speed:").pack(side="left", padx=(20, 6))
        self.speed = tk.DoubleVar(value=1.1)
        ttk.Scale(controls, from_=0.3, to=2.5, variable=self.speed, orient="horizontal", length=220).pack(side="left")

        # Lyrics box
        frame = ttk.Frame(root, padding=10)
        frame.pack(fill="both", expand=True)

        self.text = tk.Text(frame, wrap="word", font=("Consolas", 13), padx=12, pady=12)
        self.text.pack(fill="both", expand=True)

        self.text.tag_configure("current", font=("Consolas", 13, "bold"))

        # Load lyrics
        self.text.insert("end", "\n".join(LYRICS))
        self.text.config(state="disabled")

    def toggle_play(self):
        self.playing = not self.playing
        self.play_btn.config(text="Pause" if self.playing else "Play")
        if self.playing:
            self.tick()
        else:
            if self.after_id:
                self.root.after_cancel(self.after_id)
                self.after_id = None

    def restart(self):
        self.index = 0
        self.highlight_line(-1)  # clear
        if self.playing:
            self.tick()

    def highlight_line(self, i):
        self.text.config(state="normal")
        self.text.tag_remove("current", "1.0", "end")

        if i >= 0:
            line_start = f"{i+1}.0"
            line_end = f"{i+1}.end"
            self.text.tag_add("current", line_start, line_end)
            self.text.see(line_start)

        self.text.config(state="disabled")

    def tick(self):
        if not self.playing:
            return

        if self.index >= len(LYRICS):
            self.playing = False
            self.play_btn.config(text="Play")
            return

        self.highlight_line(self.index)

        line = LYRICS[self.index].strip()
        delay = self.speed.get()
        wait = int((delay if line else delay * 0.6) * 1000)

        self.index += 1
        self.after_id = self.root.after(wait, self.tick)

if __name__ == "__main__":
    root = tk.Tk()
    try:
        root.call("tk", "scaling", 1.2)
    except Exception:
        pass
    app = LyricsPlayer(root)
    root.mainloop()
