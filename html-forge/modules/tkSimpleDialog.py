import customtkinter as ctk
from tkinter import TclError

class Dialog(ctk.CTkToplevel):
    """Custom transient dialog window for CustomTkinter."""

    def __init__(self, parent, title=None):
        super().__init__(parent)
        self.transient(parent)

        if title:
            self.title(title)

        self.parent = parent
        self.result = None

        # Встановлюємо модальність після того, як вікно стане видимим
        self.after(10, self._set_modal)

        # Тіло діалогу
        body = ctk.CTkFrame(self, fg_color="#ebebeb")
        self.initial_focus = self.body(body)
        body.pack(padx=20, pady=20, fill="both", expand=True)

        # Кнопки
        self.buttonbox()

        # Позиціонування відносно батьківського вікна
        self.geometry(f"+{parent.winfo_rootx() + 50}+{parent.winfo_rooty() + 50}")

        # Встановлюємо фокус
        if self.initial_focus:
            self.initial_focus.focus_set()
        else:
            self.focus_set()

        # Чекаємо закриття вікна
        self.wait_window(self)

    def _set_modal(self):
        """Set grab and focus after window is visible."""
        try:
            self.grab_set()
            self.focus_set()
        except TclError:
            pass  # якщо ще не видно, ігноруємо

    # --- Інші методи: body, buttonbox, ok, cancel, validate, apply ---

        # Чекаємо закриття вікна
        self.wait_window(self)

    def body(self, master):
        """Create dialog body. Return widget that should have initial focus.
        This method should be overridden."""
        pass

    def buttonbox(self):
        """Add standard button box with OK/Cancel buttons."""
        box = ctk.CTkFrame(self, fg_color="#ebebeb")
        
        # Кнопка OK
        self.ok_bt = ctk.CTkButton(
            box, 
            text="OK", 
            width=80,
            command=self.ok
        )
        self.ok_bt.pack(side="left", padx=10, pady=10)
        
        # Кнопка Cancel
        self.cancel_bt = ctk.CTkButton(
            box, 
            text="Cancel", 
            width=80,
            fg_color="gray",
            hover_color="#555555",
            command=self.cancel
        )
        self.cancel_bt.pack(side="left", padx=10, pady=10)

        # Прив'язка клавіш
        self.bind("<Return>", self.ok)
        self.bind("<Escape>", self.cancel)

        box.pack(pady=(0, 15))

    def ok(self, event=None):
        """Handle OK button click."""
        if not self.validate():
            if self.initial_focus:
                self.initial_focus.focus_set()
            return

        self.withdraw()
        self.update_idletasks()
        self.apply()
        self.cancel()

    def cancel(self, event=None):
        """Handle Cancel button click or window close."""
        self.parent.focus_set()
        self.destroy()

    def validate(self):
        """Validate dialog input. Override this method."""
        return True

    def apply(self):
        """Apply dialog results. Override this method."""
        pass
