import threading
from dataclasses import dataclass
import tkinter as tk
import speech_recognition as sr
import pyttsx3
import webbrowser
import subprocess
import platform
import os
import datetime

try:
    from serpapi import GoogleSearch
except Exception:
    GoogleSearch = None


# =====================
# APPLICATIONS & WEBSITES MAPPING
# =====================

WEBSITE_MAP = {
    "google": "https://www.google.com",
    "youtube": "https://www.youtube.com",
    "facebook": "https://www.facebook.com",
    "twitter": "https://www.twitter.com",
    "github": "https://www.github.com",
    "reddit": "https://www.reddit.com",
    "linkedin": "https://www.linkedin.com",
    "instagram": "https://www.instagram.com",
    "wikipedia": "https://www.wikipedia.org",
    "stackoverflow": "https://stackoverflow.com",
}

def get_chrome_path():
    if platform.system() == "Windows":
        return r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    return "google-chrome"

APP_MAP = {
    "notepad": "notepad.exe" if platform.system() == "Windows" else "gedit",
    "calculator": "calc.exe" if platform.system() == "Windows" else "gnome-calculator",
    "chrome": get_chrome_path(),
    "firefox": "firefox",
    "vs code": "code",
    "word": "winword.exe" if platform.system() == "Windows" else None,
    "excel": "excel.exe" if platform.system() == "Windows" else None,
}


def open_website(site_name: str) -> bool:
    site_lower = site_name.lower().strip()
    if site_lower in WEBSITE_MAP:
        webbrowser.open(WEBSITE_MAP[site_lower])
        return True
    return False


def open_application(app_name: str) -> bool:
    app_lower = app_name.lower().strip()
    if app_lower in APP_MAP:
        app_path = APP_MAP[app_lower]
        if app_path:
            try:
                subprocess.Popen(app_path)
                return True
            except Exception:
                return False
    return False


# =====================
# CONFIG
# =====================

SERPAPI_API_KEY = os.getenv("SERPAPI_API_KEY")
MIC_DEVICE_INDEX = None
LISTEN_SECONDS = 12


@dataclass
class SearchResult:
    title: str
    snippet: str
    link: str


# =====================
# TTS
# =====================

def init_tts():
    engine = pyttsx3.init()
    voices = engine.getProperty("voices")
    if voices:
        engine.setProperty("voice", voices[0].id)
    engine.setProperty("rate", 175)
    engine.setProperty("volume", 1)
    return engine


def speak(text):
    engine = init_tts()
    engine.say(text)
    engine.runAndWait()


# =====================
# JARVIS CORE
# =====================

class Jarvis:
    def __init__(self, ui_callback_print, ui_callback_status):
        self.ui_print = ui_callback_print
        self.ui_status = ui_callback_status
        self.stop_event = threading.Event()
        self.listening_thread = None

        self.recognizer = sr.Recognizer()
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.pause_threshold = 0.6

        self.say("Hello, I am Jarvis. How can I help you?")

    def say(self, text: str):
        self.ui_print(f"Jarvis: {text}")
        threading.Thread(target=lambda: speak(text), daemon=True).start()

    def listen_once(self, seconds=LISTEN_SECONDS) -> str | None:
        self.say("Listening...")
        self.ui_status("Listening...")

        try:
            with sr.Microphone(device_index=MIC_DEVICE_INDEX) as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=0.6)
                audio = self.recognizer.listen(source, phrase_time_limit=seconds)
        except Exception as e:
            self.ui_print(f"[Mic Error] {e}")
            return None

        self.ui_status("Transcribing...")
        try:
            text = self.recognizer.recognize_google(audio)
            self.ui_print(f"You said: {text}")
            return text
        except sr.UnknownValueError:
            self.ui_print("Sorry, I could not understand.")
        except sr.RequestError as e:
            self.ui_print(f"Speech API error: {e}")
        return None

    def serp_search(self, query: str) -> SearchResult | None:
        if not GoogleSearch:
            self.ui_print("SerpAPI not installed.")
            return None
        if not SERPAPI_API_KEY:
            self.ui_print("SERPAPI_API_KEY not set.")
            return None

        try:
            params = {
                "engine": "google",
                "q": query,
                "api_key": SERPAPI_API_KEY,
                "num": 3,
            }
            search = GoogleSearch(params)
            results = search.get_dict()
            org = results.get("organic_results", [])
            if not org:
                return None
            top = org[0]
            return SearchResult(
                title=top.get("title", ""),
                snippet=top.get("snippet", ""),
                link=top.get("link", ""),
            )
        except Exception as e:
            self.ui_print(f"[Search Error] {e}")
            return None

    def handle_command(self, text: str):
        lowered = text.lower().strip()

        # TIME COMMAND
        if "time" in lowered:
            now = datetime.datetime.now().strftime("%I:%M %p")
            self.say(f"The current time is {now}")
            return

        # OPEN COMMAND
        if lowered.startswith("open "):
            target = text[5:].strip()

            if open_website(target):
                self.say(f"Opening {target}")
                return

            if open_application(target):
                self.say(f"Opening {target} application")
                return

            self.say(f"I cannot find {target}")
            return

        # SEARCH
        query = text
        if lowered.startswith("search for "):
            query = text[11:]
        elif lowered.startswith("search "):
            query = text[7:]

        self.ui_status("Searching...")
        result = self.serp_search(query)

        if result:
            self.ui_print(f"{result.title}\n{result.snippet}\n{result.link}")
            self.say(result.title)
        else:
            self.say("I could not find anything useful.")

        self.ui_status("Idle")

    def start_listening(self):
        if self.listening_thread and self.listening_thread.is_alive():
            return

        def _flow():
            text = self.listen_once()
            if text:
                self.handle_command(text)

        self.listening_thread = threading.Thread(target=_flow, daemon=True)
        self.listening_thread.start()


# =====================
# GUI
# =====================

class JarvisApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Jarvis Premium Assistant")
        self.root.geometry("650x450")
        self.root.configure(bg="#0d1b2a")

        title = tk.Label(
            self.root,
            text="✨ JARVIS PREMIUM ASSISTANT ✨",
            bg="#0d1b2a",
            fg="#00aaff",
            font=("Segoe UI", 16, "bold"),
        )
        title.pack(pady=10)

        self.text = tk.Text(
            self.root,
            height=16,
            bg="#1b263b",
            fg="#e0e0e0",
            font=("Consolas", 11),
        )
        self.text.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)

        self.status_var = tk.StringVar(value="Idle")
        status = tk.Label(
            self.root,
            textvariable=self.status_var,
            bg="#0d1b2a",
            fg="#bbbbbb",
        )
        status.pack(fill=tk.X)

        speak_btn = tk.Button(
            self.root,
            text="SPEAK",
            bg="#2196f3",
            fg="black",
            font=("Segoe UI", 14, "bold"),
            command=self.on_speak,
        )
        speak_btn.pack(fill=tk.X, padx=100, pady=15)

        self.jarvis = Jarvis(self.ui_print, self.ui_status)

    def ui_print(self, text: str):
        self.text.insert(tk.END, text + "\n")
        self.text.see(tk.END)

    def ui_status(self, text: str):
        self.status_var.set(text)
        self.root.update_idletasks()

    def on_speak(self):
        self.jarvis.start_listening()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = JarvisApp()
    app.run()
