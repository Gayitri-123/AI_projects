import os
import subprocess

class SpotifyLinuxController:
    def play_pause(self):
        os.system("playerctl play-pause")

    def next(self):
        os.system("playerctl next")

    def previous(self):
        os.system("playerctl previous")

    def set_volume(self, vol):
        vol = max(0, min(100, vol)) / 100
        os.system(f"playerctl volume {vol}")

    def current_track(self):
        try:
            return subprocess.check_output(
                ["playerctl", "metadata", "--format", "{{title}} - {{artist}}"]
            ).decode().strip()
        except:
            return None
