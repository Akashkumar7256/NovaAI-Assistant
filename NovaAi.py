import os
import tkinter as tk
from tkinter import simpledialog
import threading
import speech_recognition as sr
from gtts import gTTS
from openai import OpenAI
import time
import pygame
from io import BytesIO
import logging
from datetime import datetime

OPENAI_API_KEY ="enter_your_API_here"
MODEL_NAME = "gpt-4o-mini"

client = OpenAI(api_key=OPENAI_API_KEY)
recognizer = sr.Recognizer()
LANGS = ["en-IN","hi-IN"]

conversation = [{"role": "system", "content": "You are a helpful AI assistant named Nova."}]

# ========= UI COLORS =========
BG = "#0B1221"
PANEL_BG = "#0F172A"
SIDEBAR_BG = "#0A0F1A"
TOPIC_BG = "#182640"
TOPIC_ACTIVE = "#1F3B73"
ACCENT = "#41E1FF"
TEXT = "#FFFFFF"

USER_BG = "#165B46"
BOT_BG = "#1E2B44"
SYS_BG = "#3A3A3A"

pygame.mixer.init()
topics = []
current_topic = None
stop_speech_flag = False

# ========= TTS =========
def stop_speaking():
    global stop_speech_flag
    stop_speech_flag = True
    try:
        pygame.mixer.music.stop()
    except:
        pass

def speak(text):
    global stop_speech_flag
    stop_speech_flag = False
    try:
        tts = gTTS(text=text, lang="en")
        fp = BytesIO()
        tts.write_to_fp(fp)
        fp.seek(0)
        pygame.mixer.music.load(fp)
        pygame.mixer.music.play()

        while pygame.mixer.music.get_busy():
            if stop_speech_flag:
                pygame.mixer.music.stop()
                break
            time.sleep(0.1)

    except Exception as e:
        logging.error(f"TTS Error: {e}")

# ========= SPEECH INPUT =========
def listen(timeout=8, limit=8):
    try:
        with sr.Microphone() as mic:
            recognizer.adjust_for_ambient_noise(mic, duration=0.1)
            audio = recognizer.listen(mic, timeout=timeout, phrase_time_limit=limit)

            for lang in LANGS:
                try:
                    return recognizer.recognize_google(audio, language=lang)
                except:
                    continue
    except:
        return None

# ========= AI RESPONSE =========
def ask_ai(text):
    try:
        conversation.append({"role": "user", "content": text})
        response = client.responses.create(model=MODEL_NAME, input=conversation)
        reply = response.output_text.strip()
        conversation.append({"role": "assistant", "content": reply})
        return reply
    except Exception as e:
        logging.error(f"AI Error: {e}")
        return "AI encountered an error. Please try again."

# ========= AUTO TOPIC TITLE =========
def generate_topic_title(text: str) -> str:
    text = text.strip().replace("\n", " ")
    words = text.split()
    if len(words) <= 6:
        return text
    return " ".join(words[:6]) + "…"

# =====================================================
#                     NOVA GUI
# =====================================================
class NovaBotGUI:
    def __init__(self, root):
        self.root = root
        root.title("Nova AI Assistant")
        root.geometry("1150x800")
        root.configure(bg=BG)

        # ========= HEADER =========
        tk.Label(root, text="Chat Section", bg=BG, fg=ACCENT,
                 font=("Segoe UI", 20, "bold")).pack(pady=6)

        # ========= CHAT PANEL =========
        self.canvas = tk.Canvas(root, bg=PANEL_BG, highlightthickness=0)
        self.scroll = tk.Scrollbar(root, command=self.canvas.yview)
        self.frame = tk.Frame(self.canvas, bg=PANEL_BG)

        self.frame.bind("<Configure>",
                        lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))

        self.canvas.create_window((0, 0), window=self.frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scroll.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scroll.pack(side="left", fill="y")

        # ========= SCROLL EVENTS =========
        def on_scroll(event):
            if event.delta:
                self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
            else:
                if event.num == 4:
                    self.canvas.yview_scroll(-3, "units")
                elif event.num == 5:
                    self.canvas.yview_scroll(3, "units")

        self.canvas.bind_all("<MouseWheel>", on_scroll)
        self.canvas.bind_all("<Button-4>", on_scroll)
        self.canvas.bind_all("<Button-5>", on_scroll)

        # ========= SIDEBAR =========
        self.sidebar = tk.Frame(root, bg=SIDEBAR_BG, width=300)
        self.sidebar.pack(side="right", fill="y")

        tk.Label(self.sidebar, text="Your Chat", bg=SIDEBAR_BG, fg=TEXT,
                 font=("Segoe UI", 12, "bold")).pack(pady=(10, 5), padx=10, anchor="w")

        # ========= SEARCH =========
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", self.update_search)

        self.search_entry = tk.Entry(
            self.sidebar,
            textvariable=self.search_var,
            bg="#000000", fg="#FFFFFF",
            insertbackground="#FFFFFF",
            font=("Segoe UI", 12),
            relief="flat"
        )
        self.search_entry.pack(fill="x", padx=10, pady=(0, 6))

        # ========= TOPIC LIST =========
        self.topic_list = tk.Listbox(
            self.sidebar,
            bg=TOPIC_BG, fg=TEXT,
            font=("Segoe UI", 12),
            selectbackground=TOPIC_ACTIVE,
            highlightthickness=0,
            borderwidth=0,
            activestyle="none"
        )
        self.topic_list.pack(fill="both", expand=True, padx=10, pady=5)
        self.topic_list.bind("<<ListboxSelect>>", self.open_topic)

        # ========= BUTTONS =========
        tk.Button(self.sidebar, text="➕ New Chat", bg=ACCENT, fg="black",
                  font=("Segoe UI", 12, "bold"), relief="flat",
                  command=self.new_chat).pack(fill="x", padx=10, pady=6)

        self.rename_btn = tk.Button(self.sidebar, text="Rename",
                                    bg="#CFD916", fg="black",
                                    font=("Segoe UI", 12, "bold"),
                                    relief="flat",
                                    state="disabled",
                                    command=self.rename_topic)
        self.rename_btn.pack(fill="x", padx=10, pady=6)

        tk.Button(self.sidebar, text="Delete",
                  bg="#850FE6", fg="white",
                  font=("Segoe UI", 12, "bold"),
                  relief="flat",
                  command=self.delete_topic).pack(fill="x", padx=10, pady=6)

        # ========= INPUT BAR =========
        bottom = tk.Frame(root, bg=BG)
        bottom.pack(fill="x")

        self.entry = tk.Entry(bottom, bg="#1E2B45", fg=TEXT,
                              font=("Segoe UI", 12),
                              insertbackground=TEXT,
                              relief="flat")
        self.entry.pack(side="left", fill="x", expand=True, padx=8, pady=10)
        self.entry.bind("<Return>", self.send_text)

        tk.Button(bottom, text="Send", font=("Segoe UI", 12, "bold"),
                  command=self.send_text).pack(side="left", padx=6)

        tk.Button(bottom, text="Voice", font=("Segoe UI", 12, "bold"),
                  command=self.voice).pack(side="left", padx=6)

        tk.Button(bottom, text="Pause", font=("Segoe UI", 12, "bold"),
                  command=stop_speaking).pack(side="left", padx=6)

        # ========= CLEAR CHAT BUTTON =========
        tk.Button(bottom, text="Clear", font=("Segoe UI", 12, "bold"),
                  command=self.clear_chat).pack(side="left", padx=6)

        self.start_new_topic()

    # ========= CHAT BUBBLE =========
    def add_msg(self, sender, text, bg, align):
        if sender == "Nova":
            text = "✅ " + text

        wrapper = tk.Frame(self.frame, bg=PANEL_BG)
        bubble = tk.Frame(wrapper, bg=bg, padx=12, pady=10)

        timestamp = datetime.now().strftime("%H:%M")

        lbl = tk.Label(
            bubble,
            text=f"{text}\n\n• {timestamp}",
            bg=bg, fg=TEXT,
            font=("Segoe UI", 10),
            wraplength=650,
            justify="left"
        )
        lbl.pack()
        bubble.pack()

        if align == "right":
            wrapper.pack(anchor="e", pady=7, padx=16)
        elif align == "center":
            wrapper.pack(anchor="center", pady=6)
        else:
            wrapper.pack(anchor="w", pady=7, padx=16)

        self.canvas.update_idletasks()
        if self.frame.winfo_height() > self.canvas.winfo_height():
            self.canvas.yview_moveto(1.0)

    # ========= TOPIC MGMT =========
    def new_chat(self):
        global current_topic
        for w in self.frame.winfo_children():
            w.destroy()

        new_topic = {"title": "New Topic", "messages": []}
        topics.append(new_topic)
        current_topic = new_topic

        self.refresh_topics()
        self.rename_btn.config(state="disabled")
        self.search_var.set("")

    def start_new_topic(self):
        global current_topic
        new_topic = {"title": "New Topic", "messages": []}
        topics.append(new_topic)
        current_topic = new_topic
        self.refresh_topics()

    def refresh_topics(self):
        self.topic_list.delete(0, tk.END)
        self.filtered_indices = list(range(len(topics)))

        for t in topics:
            title = t["title"] if t["messages"] else "(Empty topic)"
            self.topic_list.insert(tk.END, title)

    def update_search(self, *args):
        query = self.search_var.get().lower()
        self.topic_list.delete(0, tk.END)
        self.filtered_indices = []

        for i, t in enumerate(topics):
            title = t["title"] if t["messages"] else "(Empty topic)"
            if query in title.lower():
                self.topic_list.insert(tk.END, title)
                self.filtered_indices.append(i)

    def open_topic(self, event):
        global current_topic
        if not self.topic_list.curselection():
            return

        filtered_index = self.topic_list.curselection()[0]
        actual_index = self.filtered_indices[filtered_index]

        current_topic = topics[actual_index]
        self.rename_btn.config(state="normal")

        for w in self.frame.winfo_children():
            w.destroy()

        for msg in current_topic["messages"]:
            self.add_msg(msg["sender"], msg["text"], msg["bg"], msg["align"])

    def rename_topic(self):
        if not self.topic_list.curselection():
            return

        filtered_index = self.topic_list.curselection()[0]
        actual_index = self.filtered_indices[filtered_index]

        name = simpledialog.askstring("Rename", "Enter new topic name:")

        if name:
            topics[actual_index]["title"] = name

            if self.search_var.get():
                self.update_search()
            else:
                self.refresh_topics()

    def delete_topic(self):
        global current_topic
        if not self.topic_list.curselection():
            return

        filtered_index = self.topic_list.curselection()[0]
        actual_index = self.filtered_indices[filtered_index]

        del topics[actual_index]
        current_topic = None

        for w in self.frame.winfo_children():
            w.destroy()

        if self.search_var.get():
            self.update_search()
        else:
            self.refresh_topics()

    # ========= CLEAR CHAT =========
    def clear_chat(self):
        global current_topic
        if not current_topic:
            return

        current_topic["messages"].clear()

        for w in self.frame.winfo_children():
            w.destroy()

        if self.search_var.get():
            self.update_search()
        else:
            self.refresh_topics()

    def save_to_topic(self, sender, text, bg, align):
        global current_topic
        if not text:
            return

        if len(current_topic["messages"]) == 0 and sender == "You":
            current_topic["title"] = generate_topic_title(text)

        current_topic["messages"].append(
            {"sender": sender, "text": text, "bg": bg, "align": align}
        )

        if self.search_var.get():
            self.update_search()
        else:
            self.refresh_topics()

    # ========= SEND =========
    def send_text(self, event=None):
        stop_speaking()
        text = self.entry.get().strip()
        if not text:
            return

        self.entry.delete(0, tk.END)

        self.add_msg("You", text, USER_BG, "right")
        self.save_to_topic("You", text, USER_BG, "right")

        threading.Thread(target=self.reply, args=(text,), daemon=True).start()

    # ========= VOICE =========
    def voice(self):
        stop_speaking()
        threading.Thread(target=self.voice_thread, daemon=True).start()

    def voice_thread(self):
        self.add_msg("System", "Listening…", SYS_BG, "center")

        text = listen()
        if text:
            self.add_msg("You", text, USER_BG, "right")
            self.save_to_topic("You", text, USER_BG, "right")
            self.reply(text)

    # ========= BOT =========
    def reply(self, text):
        reply = ask_ai(text)

        self.add_msg("Nova", reply, BOT_BG, "left")
        self.save_to_topic("Nova", reply, BOT_BG, "left")

        threading.Thread(target=speak, args=(reply,), daemon=True).start()


# ========= RUN APP =========
if __name__ == "__main__":
    root = tk.Tk()
    app = NovaBotGUI(root)
    root.mainloop()
