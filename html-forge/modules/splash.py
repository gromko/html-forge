# splash_example.py
import sys
import tkinter as tk

class SplashScreen:
    def __init__(self, root, image_path, timeout=3000, click_to_close=True):
        """
        root: головне вікно (можна передати Tk() або None)
        image_path: шлях до png
        timeout: мс після якого закривається автоматично (0 — не закривати)
        click_to_close: якщо True — клік закриває сплеш
        """
        self.root = root
        self.timeout = timeout
        self.click_to_close = click_to_close

        # створюємо Toplevel для сплешу
        self.win = tk.Toplevel(root) if root is not None else tk.Tk()
        # прибираємо рамку/заголовок
        self.win.overrideredirect(True)
        # завжди зверху
        self.win.attributes('-topmost', True)

 
        # tkinter.PhotoImage підтримує PNG, але іноді альфа працює гірше
        self.photo = tk.PhotoImage(file=image_path)
        self.width = self.photo.width()
        self.height = self.photo.height()
     
        self.canvas = tk.Canvas(self.win, width=self.width, height=self.height,
                                highlightthickness=0)
        self.canvas.pack()

        # Малюємо зображення в позиції (0,0)
        self.canvas.create_image(0, 0, anchor="nw", image=self.photo)


        # Центруємо сплеш на екрані
        self._center_window()

        # Клік для закриття
        if self.click_to_close:
            self.canvas.bind("<Button-1>", lambda e: self.close())

        # Але також закриваємо по таймауту, якщо вказано
        if self.timeout and self.timeout > 0:
            self.win.after(self.timeout, self.close)

    def _center_window(self):
        self.win.update_idletasks()
        sw = self.win.winfo_screenwidth()
        sh = self.win.winfo_screenheight()
        x = (sw - self.width) // 2
        y = 50+(sh - self.height) // 2
        self.win.geometry(f"{self.width}x{self.height}+{x}+{y}")

    def close(self):
        try:
            self.win.destroy()
        except Exception:
            pass


