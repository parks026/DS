import sys  
import random  
import threading  
import os  
import subprocess  
from PyQt5.QtWidgets import QApplication, QLabel, QWidget, QVBoxLayout, QToolTip  
from PyQt5.QtCore import Qt, QTimer, QPoint  
from PyQt5.QtGui import QMovie, QFont  
  
# Tkinter and SiriOpener imports  
import tkinter as tk  
from tkinter import messagebox, filedialog, simpledialog, ttk  
import json  
import speech_recognition as sr  
import pyttsx3  

SETTINGS_FILE = 'siri_opener_settings.json'  
  
def load_settings():  
    if not os.path.exists(SETTINGS_FILE):  
        return {}  
    with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:  
        return json.load(f)  
  
def save_settings(settings):  
    with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:  
        json.dump(settings, f, indent=4)  
  
def say(text):  
    engine = pyttsx3.init()  
    engine.say(text)  
    engine.runAndWait()  
  
def open_path(path):  
    if sys.platform.startswith('darwin'):  
        subprocess.Popen(['open', path])  
    elif os.name == 'nt':  
        try:  
            os.startfile(path)  
        except Exception:  
            subprocess.Popen(path, shell=True)  
    elif os.name == 'posix':  
        subprocess.Popen(['xdg-open', path])  
    else:  
        print("Unsupported OS.")  
  
# --- SiriOpener Tkinter window ---
class TypeChoiceDialog(tk.Toplevel):  
    def __init__(self, parent):  
        super().__init__(parent)  
        self.title("Choose Type")  
        self.resizable(False, False)  
        self.choice = None  
  
        self.configure(bg='#2e2e2e')  
  
        label = tk.Label(self, text="Select the path type to add:", bg='#2e2e2e', fg='white')  
        label.pack(padx=20, pady=(15,5))  
  
        btn_frame = tk.Frame(self, bg='#2e2e2e')  
        btn_frame.pack(pady=10, padx=20)  
  
        self.file_btn = tk.Button(btn_frame, text="File", width=10, command=lambda: self.set_choice("file"),  
                                   bg='#444', fg='white', activebackground='#666', activeforeground='white')  
        self.file_btn.pack(side=tk.LEFT, padx=5)  
  
        self.folder_btn = tk.Button(btn_frame, text="Folder", width=10, command=lambda: self.set_choice("folder"),  
                                     bg='#444', fg='white', activebackground='#666', activeforeground='white')  
        self.folder_btn.pack(side=tk.LEFT, padx=5)  
  
        self.app_btn = tk.Button(btn_frame, text="App/Command", width=12, command=lambda: self.set_choice("app"),  
                                  bg='#444', fg='white', activebackground='#666', activeforeground='white')  
        self.app_btn.pack(side=tk.LEFT, padx=5)  
  
        self.cancel_btn = tk.Button(self, text="Cancel", width=10, command=self.cancel,  
                                     bg='#444', fg='white', activebackground='#666', activeforeground='white')  
        self.cancel_btn.pack(pady=(0,15))  
  
        self.transient(parent)  
        self.grab_set()  
        self.protocol("WM_DELETE_WINDOW", self.cancel)  
        self.wait_window()  
  
    def set_choice(self, choice):  
        self.choice = choice  
        self.destroy()  
  
    def cancel(self):  
        self.choice = None  
        self.destroy()
        
class SiriOpenerApp(tk.Tk):  
    def __init__(self):  
        super().__init__()  
        self.title("SiriOpener")  
        self.geometry("500x400")  
        self.settings = load_settings()  
        self.set_dark_theme()  
        self.create_widgets()  
        self.update_listbox()  
  
    def set_dark_theme(self):  
        style = ttk.Style(self)  
        style.theme_use('clam')  
        style.configure('.', background='#2e2e2e', foreground='white', fieldbackground='#444')  
        style.configure('TLabel', background='#2e2e2e', foreground='white')  
        style.configure('TButton', background='#444', foreground='white')  
        style.configure('TFrame', background='#2e2e2e')  
        style.configure('TScrollbar', background='#444')  
        self.configure(bg='#2e2e2e')  
  
    def create_widgets(self):  
        frame = ttk.Frame(self)  
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)  
  
        self.lb = tk.Listbox(frame, height=10, font=('Consolas', 11), bg='#444', fg='white',  
                             selectbackground='#666', selectforeground='white', borderwidth=0, highlightthickness=0)  
        self.lb.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)  
        self.sb = tk.Scrollbar(frame, orient=tk.VERTICAL, command=self.lb.yview)  
        self.sb.pack(fill=tk.Y, side=tk.RIGHT)  
        self.lb.config(yscrollcommand=self.sb.set)  
  
        btn_frame = ttk.Frame(self)  
        btn_frame.pack(fill=tk.X, padx=10, pady=5)  
        btn_add = ttk.Button(btn_frame, text="Add Keyword", command=self.add_keyword)  
        btn_remove = ttk.Button(btn_frame, text="Remove Selected", command=self.remove_selected)  
        btn_choose = ttk.Button(btn_frame, text="Choose Path", command=self.choose_path)  
        btn_add.pack(side=tk.LEFT, padx=5)  
        btn_remove.pack(side=tk.LEFT, padx=5)  
        btn_choose.pack(side=tk.LEFT, padx=5)  
  
        self.status_var = tk.StringVar()  
        self.status_var.set("Ready.")  
        self.status = ttk.Label(self, textvariable=self.status_var, anchor='w', font=('Segoe UI', 10))  
        self.status.pack(fill=tk.X, padx=10, pady=5)  
  
    def update_listbox(self):  
        self.lb.delete(0, tk.END)  
        for k, v in self.settings.items():  
            self.lb.insert(tk.END, f"{k:20}  ->  {v}")  
  
    def add_keyword(self):  
        keyword = simpledialog.askstring("Keyword", "Enter keyword (e.g., chrome):", parent=self)  
        if not keyword:  
            return  
        keyword = keyword.strip().lower()  
        if keyword in self.settings:  
            messagebox.showerror("Error", "Keyword already exists.")  
            return  
      
        dialog = TypeChoiceDialog(self)  
        choice = dialog.choice  
        if not choice:  
            return  
      
        if choice == "file":  
            path = filedialog.askopenfilename(title="Choose file to open")  
            if not path:  
                return  
        elif choice == "folder":  
            path = filedialog.askdirectory(title="Choose folder to open")  
            if not path:  
                return  
        elif choice == "app":  
            path = simpledialog.askstring("App/Command", "Enter app/command (e.g., calc, notepad):", parent=self)  
            if not path:  
                return  
        else:  
            messagebox.showerror("Error", "Invalid type.")  
            return  
      
        self.settings[keyword] = path  
        save_settings(self.settings)  
        self.update_listbox()  
  
    def remove_selected(self):  
        idx = self.lb.curselection()  
        if not idx:  
            return  
        line = self.lb.get(idx[0])  
        keyword = line.split()[0]  
        del self.settings[keyword]  
        save_settings(self.settings)  
        self.update_listbox()  
  
    def choose_path(self):  
        idx = self.lb.curselection()  
        if not idx:  
            return  
        line = self.lb.get(idx[0])  
        keyword = line.split()[0]  
        dialog = TypeChoiceDialog(self)  
        choice = dialog.choice  
        if not choice:  
            return  
        if choice == "file":  
            path = filedialog.askopenfilename(title="Choose file to open")  
            if not path:  
                return  
        elif choice == "folder":  
            path = filedialog.askdirectory(title="Choose folder to open")  
            if not path:  
                return  
        elif choice == "app":  
            path = simpledialog.askstring("App/Command", "Enter app/command (e.g., calc, notepad):", parent=self)  
            if not path:  
                return  
        else:  
            messagebox.showerror("Error", "Invalid type.")  
            return  
        self.settings[keyword] = path  
        save_settings(self.settings)  
        self.update_listbox()  
  
# --- Background voice listener ---  
def listen_for_commands():  
    recognizer = sr.Recognizer()  
    mic = sr.Microphone()  
    print("Listening for 'Hey Siri'... (in background)")
    say("Hajimemashite,zenitsu desu.")
    say("Say hey siri to start.")
    try:  
        with mic as source:  
            recognizer.adjust_for_ambient_noise(source)  
        while True:
            settings = load_settings()
            print("Say 'Hey Siri'...")  
            try:  
                with mic as source:  
                    audio = recognizer.listen(source, timeout=6)  
                cmd = recognizer.recognize_google(audio).lower()  
                print("Heard:", cmd)  
                if "hey siri" in cmd:  
                    say("I'm listening.")  
                    print("Say 'Open [keyword]' ...")  
                    with mic as source:  
                        audio2 = recognizer.listen(source, timeout=6)  
                    cmd2 = recognizer.recognize_google(audio2).lower()  
                    print("Heard:", cmd2)  
                    if cmd2.startswith("open "):  
                        keyword = cmd2.replace("open ", "").strip().lower()  
                        if keyword in settings:  
                            say(f"Opening {keyword}")  
                            open_path(settings[keyword])  
                        else:  
                            say(f"Keyword {keyword} not found.")  
                    else:  
                        say("Command not recognized. Please say Open and your keyword.")  
            except sr.WaitTimeoutError:  
                print("Listening timed out, restarting listening loop.")  
                continue  # instead of break  
            except sr.UnknownValueError:  
                print("Could not understand audio.")  
            except sr.RequestError:  
                print("Network error.")  
    except Exception as e:  
        print(f"Error: {e}")  
  
# --- Your resource_path and asset definitions here ---  
def resource_path(relative_path):  
    try:  
        base_path = sys._MEIPASS  
    except Exception:  
        base_path = os.path.abspath(".")  
    return os.path.join(base_path, relative_path)  
  
cat1 = resource_path("assets/cat_frame1.gif")  
cat2 = resource_path("assets/cat_frame2.gif")  
cat3 = resource_path("assets/cat_frame3.gif")  
cat4 = resource_path("assets/cat_frame4.gif")  
cat5 = resource_path("assets/cat_frame5.gif")
cat6 = resource_path("assets/cat_frame6.gif")  
cat7 = resource_path("assets/cat_frame7.gif")  
cat8 = resource_path("assets/cat_frame8.gif")  
car1 = resource_path("assets/cat_frame6.1.gif")  
car2 = resource_path("assets/cat_frame6.2.gif")
car3 = resource_path("assets/cat_frame6.3.gif")  
cat9 = resource_path("assets/cat_frame9.gif")  
cat10 = resource_path("assets/cat_frame10.gif")  
cat10_2 = resource_path("assets/cat_frame10.2.gif")  
cat11 = resource_path("assets/cat_frame11.gif")  
cat12 = resource_path("assets/cat_frame12.gif")  
cat13 = resource_path("assets/cat_frame13.gif")  
cat13_2 = resource_path("assets/cat_frame13.2.gif")  
cat14 = resource_path("assets/cat_frame14.gif")  
cat15 = resource_path("assets/cat_frame15.gif")  
cat16 = resource_path("assets/cat_frame16.gif")  
cat16_2 = resource_path("assets/cat_frame16.2.gif")  
cat17 = resource_path("assets/cat_frame17.gif")  
cat18 = resource_path("assets/cat_frame18.gif")  
cat19 = resource_path("assets/cat_frame19.gif")  
cat20 = resource_path("assets/cat_frame20.gif")  
cat21 = resource_path("assets/cat_frame21.gif")  
cat22 = resource_path("assets/cat_frame22.gif")  
cat23 = resource_path("assets/cat_frame23.gif")  
cat24 = resource_path("assets/cat_frame24.gif")  
cat25 = resource_path("assets/cat_frame25.gif")  
cat26 = resource_path("assets/cat_frame26.gif")  
logo = resource_path('assets/Tech4.png')  
logo2 = resource_path('assets/Tech2.png')  
logo3 = resource_path('assets/Tech3.png')  

  
class GifPlayer(QWidget):  
    def __init__(self):  
        super().__init__()  
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)  
        self.setAttribute(Qt.WA_TranslucentBackground, True)  
  
        self.label = QLabel(self)  
        self.label.setAlignment(Qt.AlignCenter)  
  
        self.gif_sets = {  
            'right': [QMovie(cat1),QMovie(cat2),QMovie(cat2),QMovie(cat9),QMovie(cat9),QMovie(cat9),QMovie(cat9),QMovie(cat9)],  
            'left': [QMovie(cat7), QMovie(cat7),QMovie(car3)],  
            'down': [QMovie(cat7), QMovie(cat7),QMovie(cat8),QMovie(cat8)],  
            'up': [QMovie(cat6), QMovie(cat6),QMovie(cat7),QMovie(cat7)],  
            'down-right': [QMovie(cat14), QMovie(cat15), QMovie(cat16)],  
            'up-right': [QMovie(cat5), QMovie(cat5), QMovie(car1), QMovie(car1)],  
            'down-left': [QMovie(cat12), QMovie(cat12),QMovie(cat13),QMovie(cat13)],  
            'up-left': [QMovie(cat10), QMovie(cat10), QMovie(cat11),QMovie(cat11), QMovie(cat11)],  
            'dragging': [ QMovie(cat17), QMovie(cat17), QMovie(car1), QMovie(car1)], 
            'fire': [QMovie(cat12), QMovie(cat12), QMovie(cat9), QMovie(cat9), QMovie(cat9)],  
            'bow': [QMovie(cat10), QMovie(cat10), QMovie(cat12), QMovie(cat12), QMovie(cat10_2), QMovie(cat10_2), QMovie(cat10_2)],  
            'jump': [QMovie(cat14), QMovie(cat14), QMovie(cat12), QMovie(cat12)],  
            'cry': [QMovie(cat15), QMovie(cat12)],  
            'enter': [QMovie(cat1), QMovie(cat1), QMovie(cat1), QMovie(cat2), QMovie(cat2),QMovie(cat2), QMovie(cat8), QMovie(cat8)],  
        }  
  
        self.current_set = 'enter'  
        self.current_index = 0  
        self.set_gif_speed(50)  
        self.label.setMovie(self.gif_sets[self.current_set][self.current_index])  
        self.gif_sets[self.current_set][self.current_index].start()  
  
        layout = QVBoxLayout()  
        layout.addWidget(self.label)  
        self.setLayout(layout)  
        self.adjustSize()  
  
        self.move_timer = QTimer(self)  
        self.move_timer.timeout.connect(self.move_window)  
        self.move_timer.start(10)  
  
        self.gif_timer = QTimer(self)  
        self.gif_timer.timeout.connect(self.next_gif)  
        self.gif_timer.start(100)  
  
        self.direction = QPoint(0, 0)  
        QToolTip.setFont(QFont('SansSerif', 20))  
        self.setToolTip('▲from PARKS\n★Right click to open tool\n★Press q to exit\n★Press A,S,D,W to navigate\n▲Say "hey Siri"')  
  
        self.click_running = False  
        self.dragging = False  
        self.start_drag_position = None  
        self.start_drag_widget_position = None  
  
    def set_gif_speed(self, speed_percentage):  
        for direction, movies in self.gif_sets.items():  
            for movie in movies:  
                movie.setSpeed(speed_percentage)  
  
    def next_gif(self):  
        self.gif_sets[self.current_set][self.current_index].stop()  
        self.current_index = (self.current_index + 1) % len(self.gif_sets[self.current_set])  
        self.label.setMovie(self.gif_sets[self.current_set][self.current_index])  
        self.gif_sets[self.current_set][self.current_index].start()  
  
    def move_window(self):  
        if self.dragging:  
            return  
        current_pos = self.pos()  
        new_pos = current_pos + self.direction  
        screen_rects = [QApplication.desktop().screenGeometry(i) for i in range(QApplication.desktop().screenCount())]  
        combined_rect = screen_rects[0].united(screen_rects[0])  
        for rect in screen_rects[1:]:  
            combined_rect = combined_rect.united(rect)  
        if (new_pos.x() < combined_rect.left() or new_pos.x() + self.width() > combined_rect.right() or  
            new_pos.y() < combined_rect.top() or new_pos.y() + self.height() > combined_rect.bottom()):  
            self.change_direction(new_pos, combined_rect)  
        if new_pos.x() < combined_rect.left():  
            new_pos.setX(combined_rect.left())  
        if new_pos.x() + self.width() > combined_rect.right():  
            new_pos.setX(combined_rect.right() - self.width())  
        if new_pos.y() < combined_rect.top():  
            new_pos.setY(combined_rect.top())  
        if new_pos.y() + self.height() > combined_rect.bottom():  
            new_pos.setY(combined_rect.bottom() - self.height())  
        self.move(new_pos)  
  
    def change_direction(self, new_pos, screen_rect):  
        directions = [  
            (QPoint(5, 0), 'right'),  
            (QPoint(-5, 0), 'left'),  
            (QPoint(0, 5), 'down'),  
            (QPoint(0, -5), 'up'),  
            (QPoint(5, 5), 'down-right'),  
            (QPoint(5, -5), 'up-right'),  
            (QPoint(-5, 5), 'down-left'),  
            (QPoint(-5, -5), 'up-left')  
        ]  
        if new_pos.x() < screen_rect.left():  
            directions = [d for d in directions if d[0].x() > 0]  
        if new_pos.x() + self.width() > screen_rect.right():  
            directions = [d for d in directions if d[0].x() < 0]  
        if new_pos.y() < screen_rect.top():  
            directions = [d for d in directions if d[0].y() > 0]  
        if new_pos.y() + self.height() > screen_rect.bottom():  
            directions = [d for d in directions if d[0].y() < 0]  
        if directions:  
            self.direction, self.current_set = random.choice(directions)  
            self.current_index = 0  
            self.label.setMovie(self.gif_sets[self.current_set][self.current_index])  
            self.gif_sets[self.current_set][self.current_index].start()  
        else:  
            self.direction = QPoint(-self.direction.x(), -self.direction.y())  
            self.current_set = self.get_direction_name(self.direction)  
            self.current_set = 'cry'  
            self.current_index = 0  
            self.label.setMovie(self.gif_sets[self.current_set][self.current_index])  
            self.gif_sets[self.current_set][self.current_index].start()  
  
    def get_direction_name(self, direction):  
        if direction == QPoint(5, 0):  
            return 'right'  
        elif direction == QPoint(-5, 0):  
            return 'left'  
        elif direction == QPoint(0, 5):  
            return 'down'  
        elif direction == QPoint(0, -5):  
            return 'up'  
        elif direction == QPoint(5, 5):  
            return 'down-right'  
        elif direction == QPoint(5, -5):  
            return 'up-right'  
        elif direction == QPoint(-5, 5):  
            return 'down-left'  
        elif direction == QPoint(-5, -5):  
            return 'up-left'  
        return 'right'  
  
    def keyPressEvent(self, event):  
        if event.key() == Qt.Key_Q:  
            self.close()  
        elif event.key() == Qt.Key_W:
            self.move_timer.start(10)
            self.direction = QPoint(0, -5)  
            self.current_set = 'up'  
        elif event.key() == Qt.Key_A:
            self.move_timer.start(10)
            self.direction = QPoint(-5, 0)  
            self.current_set = 'left'  
        elif event.key() == Qt.Key_S:
            self.move_timer.start(10)
            self.direction = QPoint(0, 5)  
            self.current_set = 'down'  
        elif event.key() == Qt.Key_D:  
            self.direction = QPoint(5, 0)
            self.move_timer.start(2)
            self.current_set = 'right'  
        self.current_index = 0  
        self.label.setMovie(self.gif_sets[self.current_set][self.current_index])  
        self.gif_sets[self.current_set][self.current_index].start()  
  
    def mousePressEvent(self, event):  
        if event.button() == Qt.RightButton:
            
            if self.click_running:  
                self.direction = QPoint(0, 0)  
                print(self, 'Information', 'The on_click function is still running.')  
                self.current_set = 'up'  
                self.current_index = 0  
                self.label.setMovie(self.gif_sets[self.current_set][self.current_index])  
                self.gif_sets[self.current_set][self.current_index].start()  
            else:  
                self.direction = QPoint(0, 0)  
                self.current_set = 'up'  
                self.current_index = 0  
                self.label.setMovie(self.gif_sets[self.current_set][self.current_index])  
                self.gif_sets[self.current_set][self.current_index].start()  
                self.on_click()  
                # --- Open SiriOpener Tkinter Window on right-click ---  
                threading.Thread(target=self.open_siriopener, daemon=True).start()  
  
        elif event.button() == Qt.LeftButton:  
            self.dragging = True  
            self.start_drag_position = event.globalPos()  
            self.start_drag_widget_position = self.pos()  
            self.direction = QPoint(0, 0)  
            self.current_set = 'dragging'  
            self.current_index = 0  
            self.label.setMovie(self.gif_sets[self.current_set][self.current_index])  
            self.gif_sets[self.current_set][self.current_index].start()  
  
    def open_siriopener(self):  
        app = SiriOpenerApp()  
        app.mainloop()  
  
    def mouseMoveEvent(self, event):  
        if self.dragging:  
            delta = event.globalPos() - self.start_drag_position  
            new_pos = self.start_drag_widget_position + delta  
            self.move(new_pos)  
  
    def mouseReleaseEvent(self, event):  
        if event.button() == Qt.LeftButton:  
            self.dragging = False  
            self.current_set = 'enter'  
            self.current_index = 0  
            self.label.setMovie(self.gif_sets[self.current_set][self.current_index])  
            self.gif_sets[self.current_set][self.current_index].start()  
  
    def on_click(self):  
        print("settings opened")  
  
if __name__ == "__main__":  
    # Start background voice listening  
    listen_thread = threading.Thread(target=listen_for_commands, daemon=True)  
    listen_thread.start()  
  
    # Start PyQt5 GUI  
    app = QApplication(sys.argv)  
    player = GifPlayer()  
    player.show()  
    sys.exit(app.exec_())  
