import json
import time
import threading
import tkinter as tk
import os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
config_path = os.path.join(BASE_DIR, "config.json")
from typing import Dict, Any

# NOTE: In a production cross-platform app, you will need OS-specific modules 
# (like pywin32 for Windows or AppKit for macOS) to accurately get the active process name.
# We use a dummy function here to represent the tracking logic.
import psutil
import pygetwindow as gw

class CatOverlay:
    def __init__(self, rest_time_minutes: int):
        self.rest_time_seconds = rest_time_minutes * 60
        self.root = tk.Tk()
        
        # 1. Полноэкранный режим
        self.root.attributes("-fullscreen", True)
        self.root.attributes("-topmost", True)
        self.root.overrideredirect(True)
        
        # КРИТИЧЕСКИЙ МОМЕНТ: Удаляем или закомментируем прозрачность!
        # Если эта строка есть, клики будут проходить сквозь черные области:
        # self.root.attributes("-transparentcolor", "black") 
        
        # 2. Устанавливаем сплошной черный фон
        self.root.configure(bg="black")
        
        # 3. Блокируем стандартные способы закрытия
        self.root.protocol("WM_DELETE_WINDOW", lambda: None)
        
        # 4. Обработка текста
        label = tk.Label(
            self.root, 
            text="🐈 MEOW!\nПОРА ОТДОХНУТЬ", 
            font=("Arial", 50, "bold"), 
            fg="orange", 
            bg="black"
        )
        label.pack(expand=True)

        # Добавим принудительный фокус на окно
        self.root.focus_force()

    def start_blocking(self):
        # 5. Захват всех событий (мышь и клавиатура) внутри приложения
        self.root.grab_set() 
        
        # Закрытие через время
        self.root.after(self.rest_time_seconds * 1000, self.root.destroy)
        self.root.mainloop()

class CatGatekeeperCore:
    """
    Main engine for tracking active apps and managing timers.
    """
    def __init__(self, config_path: str = "config.json"):
        self.config_path = config_path
        self.config = self._load_config()
        self.app_usage: Dict[str, int] = {}  # Tracks seconds spent in each app
        self.is_resting = False
        
    def _load_config(self) -> Dict[str, Any]:
        """Loads configuration from JSON file."""
        try:
            with open(self.config_path, "r", encoding="utf-8") as file:
                return json.load(file)
        except FileNotFoundError:
            print("Config file not found. Using default settings.")
            return {"global_rest_time_minutes": 5, "apps": []}

    def get_active_process_name(self) -> str:
        try:
            active_window = gw.getActiveWindow()
            if active_window is not None:
                # Получаем идентификатор процесса (PID) этого окна
                # В Windows pygetwindow хранит его в атрибуте _hWnd (через win32process)
                import win32process
                
                # Получаем PID процесса, которому принадлежит окно
                _, pid = win32process.GetWindowThreadProcessId(active_window._hWnd)
                
                # С помощью psutil узнаем реальное имя исполняемого файла
                process = psutil.Process(pid)
                process_name = process.name() # Вернет что-то вроде 'Telegram.exe'
                
                # Печатаем для проверки в консоль
                print(f"DEBUG: Активный EXE: {process_name}")
                
                return process_name
        except Exception as e:
            # print(f"Ошибка: {e}")
            pass
        return "unknown"

    def is_fullscreen_video_playing(self) -> bool:
        """
        Detects if a user is watching a full-screen video to prevent interruptions.
        TODO: Implement logic to check if active window size equals screen size.
        """
        if not self.config.get("smart_video_detection", False):
            return False
        # Placeholder for smart detection
        return False

    def trigger_rest(self, process_name: str):
        """Triggers the Cat overlay and resets the timer for the app."""
        print(f"Time limit reached for {process_name}! The Cat is taking over the screen.")
        self.is_resting = True
        
        rest_minutes = self.config.get("global_rest_time_minutes", 5)
        overlay = CatOverlay(rest_minutes)
        overlay.start_blocking()
        
        # Reset the timer after the break
        self.app_usage[process_name] = 0
        self.is_resting = False
        print("Rest is over. Back to work!")

    def start_tracking(self):
        """Main loop that tracks time every second."""
        print("Cat Gatekeeper is awake and watching your apps... 🐈")
        
        # Build limits dictionary for faster lookup (Seconds)
        limits = {
            app["process_name"]: app["time_limit_minutes"] * 60 
            for app in self.config.get("apps", [])
        }

        while True:
            
            time.sleep(1) # Check every second
            
            if self.is_resting:
                continue
                
            if self.is_fullscreen_video_playing():
                continue

            active_process = self.get_active_process_name()
           
            print(f"[ВНИМАНИЕ] Обнаружено приложение под контролем: {active_process}")
            
                    
            if active_process in limits:
                # Initialize tracking for the process if not exists
                if active_process not in self.app_usage:
                    self.app_usage[active_process] = 0
                    
                self.app_usage[active_process] += 1
                
                # Check if the limit is exceeded
                if self.app_usage[active_process] >= limits[active_process]:
                    self.trigger_rest(active_process)


if __name__ == "__main__":
    # Run the tracker in the main thread (or a separate thread if building a GUI control panel)
    gatekeeper = CatGatekeeperCore()
    gatekeeper.start_tracking()
