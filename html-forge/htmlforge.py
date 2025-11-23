import customtkinter as ctk
import os
import pathlib
from pathlib import Path
from tkinter import messagebox
from modules.html_editor import *
import webbrowser
from modules.ctkmessagebox import *
from modules.splash import *
from bs4 import BeautifulSoup, NavigableString, Tag
# Визначаємо каталог, де знаходиться цей файл
APP_DIR = Path(__file__).parent.resolve()
ICONS_DIR = APP_DIR / "icons"
class MainApp(ctk.CTkToplevel):
    def __init__(self, root, path_to_doc=None):
        ctk.CTkToplevel.__init__(self, root)
        # Центруємо ще до показу
        self.center_on_screen(900, 700)
        self.root = root
        self.html_file_path = None
        self.app_name = localize('HTML Editor')
        self.configure(fg_color="#1f2936")
        
        # Стан панелі інструментів
        self.toolbar_visible = True
        
        self._arrange_subframes()
        self.menu_bar_visible = True
        
        # Створюємо меню
        self.menu = MenuBar(self)
        
        # Прив'язуємо Alt для показу меню
        self.bind("<Alt_L>", self.toggle_menu_with_alt)
        self.bind("<Alt_R>", self.toggle_menu_with_alt)

        if path_to_doc:
            self.open_document(path=path_to_doc)

        # Event handlers:
        self.protocol("WM_DELETE_WINDOW", self.quit)
        self.bind_events()

        self.set_mw_title()
        self.main_tabs.edit_html.edit_field.focus_set()        
      
    def _arrange_subframes(self):
        # --- Кнопка-перемикач ---
        self.toggle_toolbar_btn = ctk.CTkButton(
            self,
            text="▼",
            font=("Courier New",7),
            height=3,
            fg_color="#4b5563",
            hover_color="#6b7280",
            corner_radius=0,
            command=self.toggle_main_toolbar
        )
        self.toggle_toolbar_btn.grid(row=0, column=0, sticky="ew")
    
        # --- Вкладки редактора  ---
        self.main_tabs = MainTabs(self)
        self.main_tabs.grid(row=2, column=0, sticky="nsew")
    
        # --- Тулбар  ---
        self.main_toolbar = MainToolBar(self)
        self.main_toolbar.grid(row=1, column=0, sticky="ew")
        
      
        # --- Фрейм для слайдера розміру шрифту та додаткових інструментів (внизу) ---
        self.bottom_panel_frame = ctk.CTkFrame(self, height=30, fg_color="#1f2936")
        self.bottom_panel_frame.grid(row=3, column=0, sticky="ew")
        self.bottom_panel_frame.grid_propagate(False)

        try:
            magic_wand_img = ctk.CTkImage(
                light_image=Image.open("icons/magic-wand.png"),
                dark_image=Image.open("icons/magic-wand.png"),
                size=(16, 16)
            )
            search_img = ctk.CTkImage(
                light_image=Image.open("icons/search.png"),
                dark_image=Image.open("icons/search.png"),
                size=(16, 16)
            )
            goto_img = ctk.CTkImage(
                light_image=Image.open("icons/goto.png"),
                dark_image=Image.open("icons/goto.png"),
                size=(16, 16)
            )
            flags_img = ctk.CTkImage(
                light_image=Image.open("icons/flags.png"),
                dark_image=Image.open("icons/flags.png"),
                size=(24, 16)
            )
        except Exception as e:
            print(f"Warning: could not load icon: {e}")
            magic_wand_img = None
            search_img = None 
            goto_img = None
             
        # Поле вводу для пошуку
        self.search_entry = ctk.CTkEntry(
            self.bottom_panel_frame,
            placeholder_text=localize("Find..."),
            width=120,
            height=24,
            font=("Segoe UI", 10)
        )
        self.search_entry.pack(side="left", padx=(10, 2))

        # Кнопка пошуку
        self.search_btn = ctk.CTkButton(
            self.bottom_panel_frame,
            image=search_img,
            text="",
            width=24,
            height=24,
            fg_color="transparent",
            hover_color="#374151",
            command=self._quick_find
        )
        self.search_btn.pack(side="left", padx=(0, 10))

        # Кнопка "Beautify HTML"
        self.beautify_btn = ctk.CTkButton(
            self.bottom_panel_frame,
            image=magic_wand_img,
            text="",
            width=24,
            height=24,
            fg_color="transparent",
            hover_color="#374151",
            command=self.beautify_html
        )
        self.beautify_btn.pack(side="left", padx=(0, 5))

        # Мітка "Font size"
        self.font_label = ctk.CTkLabel(
            self.bottom_panel_frame,
            text=localize("Font size:"),
            font=("Segoe UI", 10),
            text_color="#d1d5db"
        )
        self.font_label.pack(side="left", padx=(5, 5))

        # Слайдер
        self.font_size_slider = ctk.CTkSlider(
            self.bottom_panel_frame,
            from_=8,
            to=32,
            number_of_steps=24,
            command=self._on_font_size_change
        )
        self.font_size_slider.set(12)
        self.font_size_slider.pack(side="left", fill="x", expand=True, padx=(0, 10))

        # Поле вводу для номера рядка
        self.goto_line_entry = ctk.CTkEntry(
            self.bottom_panel_frame,
            placeholder_text=localize("Line..."),
            width=60,
            height=24,
            font=("Segoe UI", 10)
        )
        self.goto_line_entry.pack(side="left", padx=(2, 5))

        # Кнопка переходу до рядка
        self.goto_line_btn = ctk.CTkButton(
            self.bottom_panel_frame,
            image=goto_img,
            text="",
            width=24,
            height=24,
            fg_color="transparent",
            hover_color="#374151",
            command=self._goto_line
        )
        self.goto_line_btn.pack(side="left", padx=(0, 10))
        self.lang_btn = ctk.CTkButton(
            self.bottom_panel_frame,            
            image=flags_img,
            text="",
            width=24,
            height=24,
            fg_color="transparent",
            hover_color="#374151",
            command=self.toggle_language_and_refresh
        )
        self.lang_btn.pack(side="right", padx=(0, 10))
        # --- Оновлення сітки ---
        self.grid_rowconfigure(2, weight=1)
        self.grid_rowconfigure(3, weight=0)  # Фрейм зі слайдером — фіксована висота
        self.grid_columnconfigure(0, weight=1)
        self.toggle_language_and_refresh()      
        self.toggle_main_toolbar()
    
   
    def custom_prettify(self,html_code, indent=' ' * 4):
        soup = BeautifulSoup(html_code, 'html.parser')
    
        def format_elem(elem, level=0):
            lines = []
    
            if isinstance(elem, NavigableString):
                text = elem.strip()
                if text:
                    lines.append(f"{indent * level}{text}")
                return lines
    
            if isinstance(elem, Tag):
                # відкривний тег
                attrs = ''.join(f' {k}="{v}"' for k, v in elem.attrs.items())
                open_tag = f"{indent * level}<{elem.name}{attrs}>"
    
                inner_lines = []
                prev_was_tag = False
                first_text_on_same_line = True
    
                for child in elem.contents:
                    if isinstance(child, NavigableString):
                        text = child.strip()
                        if not text:
                            continue
                        if first_text_on_same_line:
                            # перший текст іде після відкривного тегу
                            open_tag += text
                            first_text_on_same_line = False
                        else:
                            # текст після тегу або між тегами
                            inner_lines.append(f"{indent * (level + 1)}{text}")
                        prev_was_tag = False
                    elif isinstance(child, Tag):
                        inner_lines.extend(format_elem(child, level + 1))
                        first_text_on_same_line = False
                        prev_was_tag = True
    
                # збираємо все
                lines.append(open_tag)
                if inner_lines:
                    lines.extend(inner_lines)
                lines.append(f"{indent * level}</{elem.name}>")
    
            return lines
    
        formatted_lines = []
        for element in soup.contents:
            if isinstance(element, NavigableString):
                text = element.strip()
                if text:
                    formatted_lines.append(text)
            else:
                formatted_lines.extend(format_elem(element, 0))
    
        return '\n'.join(formatted_lines)
    
        
    def beautify_html(self):
        """Форматує HTML-код у редакторі за допомогою BeautifulSoup."""
        current_text = self.main_tabs.edit_html.edit_field.get("1.0", "end-1c")
        if not current_text.strip():
            return  # Нічого форматувати

        try:
            # Парсимо HTML і "pretty-print"
            pretty_html = self.custom_prettify(current_text)
            # Зберігаємо курсор (опціонально — тут просто замінюємо весь текст)
            self.main_tabs.edit_html.edit_field.delete("1.0", "end")
            self.main_tabs.edit_html.edit_field.insert("1.0", pretty_html)
            self.main_tabs.edit_html.edit_modified(True)  # Позначаємо як змінений
            self.after(100, self.main_tabs.edit_html.update_whole_doc)

        except Exception as e:
            CTkMessagebox(
                title=localize("Formatting error"),
                message=localize("Failed to format HTML:\n{}").format(str(e)),
                icon="cancel"
            )

    def _quick_find(self):
        """Швидкий пошук тексту у редакторі."""
        query = self.search_entry.get().strip()
        if not query:
            return

        text_widget = self.main_tabs.edit_html.edit_field
        text_widget.tag_remove("sel", "1.0", "end")  # знімаємо попереднє виділення

        # Шукаємо з поточної позиції
        current_pos = text_widget.index("insert")
        pos = text_widget.search(query, current_pos, nocase=True, stopindex="end")

        if not pos:
            # Якщо не знайдено — шукаємо з початку
            pos = text_widget.search(query, "1.0", nocase=True, stopindex="end")

        if pos:
            end_pos = f"{pos}+{len(query)}c"
            text_widget.tag_add("sel", pos, end_pos)
            text_widget.mark_set("insert", end_pos)
            text_widget.see(pos)

    def _goto_line(self):
        """Перехід до вказаного рядка."""
        line_input = self.goto_line_entry.get().strip()
        if not line_input.isdigit():
            return

        line_number = int(line_input)
        total_lines = int(self.main_tabs.edit_html.edit_field.index('end-1c').split('.')[0])

        if 1 <= line_number <= total_lines:
            self.main_tabs.edit_html.edit_field.mark_set("insert", f"{line_number}.0")
            self.main_tabs.edit_html.edit_field.see(f"{line_number}.0")
            self.main_tabs.edit_html.edit_field.focus_set()  
            # Опціонально: виділити весь рядок
            # self.main_tabs.edit_html.edit_field.tag_add("sel", f"{line_number}.0", f"{line_number}.end")
        else:
            # Показати помилку або ігнорувати
            pass   

    def _on_font_size_change(self, value):
        """Змінює розмір шрифту в текстовому полі редактора."""
        size = int(float(value))        
        
        self.main_tabs.edit_html.edit_field.configure(font=("Consolas", size))
            
    def toggle_main_toolbar(self):
        """Показує або ховає основну панель інструментів."""
        if self.toolbar_visible:
            # Ховаємо тулбар
            self.bottom_panel_frame.grid_remove()
            self.main_toolbar.grid_remove()
            self.toolbar_visible = False
            self.toggle_toolbar_btn.configure(text="▼", fg_color="#1f2936")
        else:
            # Показуємо тулбар
            self.main_toolbar.grid(row=1, column=0, sticky="ew")
            self.bottom_panel_frame.grid(row=3, column=0, sticky="ew")
            self.toolbar_visible = True
            self.toggle_toolbar_btn.configure(text="▲", fg_color="#4b5563")
    

        
    def show_menu_bar(self, event=None):
        if not self.menu_bar_visible:            
            self.configure(menu=self.menu) # Використовуємо збережене посилання main_menu            
            self.menu_bar_visible = True

    def hide_menu_bar(self, event=None):
        print("hide_menu_bar")
        self.configure(menu=ctk.CTkFrame(self))  # Замінюємо меню на пустий фрейм
        self.menu_bar_visible = False

    def toggle_menu_with_alt(self, event=None):
        if self.menu_bar_visible:
            self.hide_menu_bar()        
        else:
            self.show_menu_bar()
        return "break"

    def toggle_language_and_refresh(self):
        from modules.localize import toggle_language
        toggle_language()
        self.refresh_ui_texts()
    
    def refresh_ui_texts(self):
        import os
        os.chdir(APP_DIR)  # повертаємо робочу теку до теки програми
    
        # --- 1) Зберігаємо стан редактора (текст, курсор, верхній індекс, modified) ---
        saved_text = ""
        cursor_index = None
        top_index = None
        modified = False
        try:
            if hasattr(self, "main_tabs") and hasattr(self.main_tabs, "edit_html"):
                edit_obj = self.main_tabs.edit_html
                # правильна назва текстового віджета у твоєму коді — edit_field
                if hasattr(edit_obj, "edit_field"):
                    edit = edit_obj.edit_field
                else:
                    # запасний варіант — намагаймося взяти щось, що працюватиме
                    edit = getattr(edit_obj, "html_text", None) or getattr(edit_obj, "wrapped", None)
    
                # Переконуємось, що це справді Text-подібний віджет
                if edit and hasattr(edit, "get"):
                    saved_text = edit.get("1.0", "end-1c")
                    cursor_index = edit.index("insert")
                    try:
                        top_index = edit.index("@0,0")
                    except Exception:
                        top_index = None
                    try:
                        # edit.edit_modified() повертає 1/0 або викине помилку
                        modified = bool(edit.edit_modified())
                    except Exception:
                        # якщо edit не має edit_modified, спробуємо EditHtml.proxy
                        try:
                            modified = bool(self.main_tabs.edit_html.edit_modified())
                        except Exception:
                            modified = False
                else:
                    raise AttributeError("text widget not found or doesn't support .get()")
        except Exception as e:
            print(f"Warning: unable to save text before refresh: {e}")
    
        # --- 2) Перевідтворюємо UI (створюємо заново тулбар і вкладки) ---
        try:
            if hasattr(self, "main_tabs"):
                self.main_tabs.destroy()
        except Exception:
            pass
    
        self.main_tabs = MainTabs(self)
        self.main_tabs.grid(row=2, column=0, sticky="nsew")
    
        try:
            if hasattr(self, "main_toolbar"):
                self.main_toolbar.destroy()
        except Exception:
            pass
    
        self.main_toolbar = MainToolBar(self)
        self.main_toolbar.grid(row=1, column=0, sticky="ew")
    
        # --- 3) Відновлюємо текст і стан всередині нового редактора ---
        try:
            new_edit_obj = getattr(self.main_tabs, "edit_html", None)
            if new_edit_obj and hasattr(new_edit_obj, "edit_field"):
                new_edit = new_edit_obj.edit_field
                # вставляємо текст
                new_edit.delete("1.0", "end")
                if saved_text:
                    new_edit.insert("1.0", saved_text)
    
                # відновлюємо положення курсора / видимість
                if cursor_index:
                    try:
                        new_edit.mark_set("insert", cursor_index)
                        new_edit.see(cursor_index)
                    except Exception:
                        pass
                elif top_index:
                    try:
                        new_edit.see(top_index)
                    except Exception:
                        pass
    
                # відновлюємо прапорець modified (безпечний виклик)
                try:
                    new_edit.edit_modified(modified)
                except Exception:
                    try:
                        new_edit_obj.edit_modified(modified)
                    except Exception:
                        pass
    
                # перерисовуємо лінійки (якщо є)
                if hasattr(new_edit_obj, "line_numbers"):
                    try:
                        new_edit_obj.line_numbers.redraw()
                    except Exception:
                        pass
        except Exception as e:
            print(f"Warning: unable to restore text after refresh: {e}")
    
        # --- 4) Оновлюємо нижню панель та заголовок ---
        if hasattr(self, "font_label"):
            self.font_label.configure(text=localize("Font size:"))
        if hasattr(self, "search_entry"):
            try:
                self.search_entry.configure(placeholder_text=localize("Find..."))
            except Exception:
                pass
        if hasattr(self, "goto_line_entry"):
            try:
                self.goto_line_entry.configure(placeholder_text=localize("Line..."))
            except Exception:
                pass
        self.after(100, self.main_tabs.edit_html.update_whole_doc)
        self.set_mw_title()
    
        
            
        
            



    def _new_instance(self, path_to_doc=None):
        os.chdir(APP_DIR) 
        app = MainApp(self.root, path_to_doc)
        return app



    def bind_events(self):
        events = (
            ('<Control-n>', lambda ev: self._new_instance()),
            ('<Control-o>', lambda ev: self.open_document(event=ev)),
            ('<Control-s>', self.save_document),
            ('<Control-q>', self.quit),
            ('<Control-f>', self.find_text),
            ('<Control-r>', self.replace_text))
        for ev, fn in events:
            self.bind(ev, fn)

        self.bind('<FocusIn>', self.set_current_working_dir)

    def set_current_working_dir(self, event=None):
        """Sets current working directory (according to currently opened file)
        on window FocusIn event.
        """
        if (
                getattr(self, 'html_file_path')
                and self.html_file_path is not None
                and os.getcwd() != os.path.dirname(self.html_file_path)
        ):
            os.chdir(os.path.dirname(self.html_file_path))

    def find_text(self, event=None):
        SearchTextDialog(self.main_tabs.edit_html, self.main_tabs.edit_html)

    def replace_text(self, event=None):
        ReplaceTextDialog(
            self.main_tabs.edit_html, self.main_tabs.edit_html)

    def open_document(self, path=None, event=None):
        if path:
            filename = path
        else:
            filename = fd.askopenfilename(
                parent=self, initialdir='./test', title=localize('Select file'),
                filetypes=file_types)

            if not filename:
                return

            elif filename in self.root.opened_files:
                CTkMessagebox(
                    title=localize('File already opened.'),
                    message=localize('The file is already opened in another window.'), icon="cancel")
                return

        try:
            self.main_tabs.edit_html.load_doc(filename)
            # --- оновлюємо нумерацію рядків ---
            if hasattr(self.main_tabs.edit_html, "line_numbers"):
                self.main_tabs.edit_html.line_numbers.redraw()           

        except TextFieldModified:
            self._new_instance(filename)

        except IOError as e:
            CTkMessagebox(
                title=localize('I/O Error'),
                message=localize('Error while attempting to load file: {}').format(e), icon="cancel")

        else:
            self.update_work_state(filename)

    class InnerDecorators:
        @classmethod
        def save_as(cls, fn):
            def wrapper(self):
                file_path = fd.asksaveasfilename(
                    title=localize('Save as a new file:'),
                    initialdir='./test',
                    filetypes=file_types)

                if file_path:
                    fn(self, file_path)

                    if self.html_file_path:
                        self.root.opened_files.remove(self.html_file_path)

                    if self.html_file_path != file_path:
                        self.update_work_state(file_path)

                else:
                    raise DocumentSaveCancelled(
                        'The document is unsaved - '
                        'cancelled while selecting a file.')
            return wrapper

        @classmethod
        def save(cls, fn):
            def wrapper(self, event=None):
                if not self.main_tabs.edit_html.edit_modified():
                    return
                if self.html_file_path:
                    fn(self, file_path=self.html_file_path)
                else:
                    self.save_document_as()
            return wrapper

    def _save(self, file_path, txt_fld):
        with open(file_path, 'w') as file:
            file.write(txt_fld.get("1.0", "end-1c"))

    def save_doc(self, file_path):
        try:
            self._save(file_path, self.main_tabs.edit_html)

        except IOError as e:
            CTkMessagebox(
                title=localize('I/O Error'),
                message=localize('Error while attempting to save file: {}').format(e), icon="cancel")
            raise
        else:
            self.main_tabs.edit_html.edit_modified(False)

    save_document_as = InnerDecorators.save_as(save_doc)
    save_document = InnerDecorators.save(save_doc)

    def update_work_state(self, file_path):
        '''Sets current: window title, working directory and appends
        opened/saved file(name) to the list of the currently opened
        files (root.opened_files).
        '''
        self.html_file_path = file_path
        self.root.opened_files.append(file_path)
        self.set_current_working_dir()
        self.set_mw_title()

    def set_mw_title(self):
        if self.html_file_path:
            title_addon = ' - ' + base_file_name(self.html_file_path)
        else:
            title_addon = ' - '+localize('new document')
        self.title(self.app_name + title_addon)
        print("***:",self.app_name + title_addon)

    def ask_to_save_file(self):
        # Формуємо повний шлях до іконки
        question_icon = str(ICONS_DIR / "question.png")
        
        ask = CTkMessagebox(            
            title=localize('unsaved document'),
            message=localize("The document '{}' was modified but wasn't saved. ").format(
                base_file_name(self.html_file_path)) +
            localize("Do you want to save it now?"),
            icon=question_icon,  # ← тепер це шлях, а не рядок "question"
            option_1="Cancel",
            option_2="No",
            option_3="Yes"
        )
        result = ask.get() 
        if result == "Yes":
            self.save_document()
        elif result == "No":
            return
        elif result == "Cancel":
            raise DocumentSaveCancelled

    def view_in_browser(self):
        if self.main_tabs.edit_html.edit_modified():
            try:
                self.save_document()
            except DocumentSaveCancelled:
                CTkMessagebox(
                    title='Unsaved file',
                    message='You have to save the file first in order'
                    ' to view it in an external browser.')

                return  # zamiast return powinno raczej wzn. wyjątek

        if not self.html_file_path:
            return

        try:
            webbrowser.open(pathlib.Path(self.html_file_path).as_uri())

        except webbrowser.Error as err:
            CTkMessagebox(
                title='Browser control error',
                message='During the operation browser control error'
                f' has occured: {err}.', icon="cancel")

    def quit(self, event=None):
        if self.main_tabs.edit_html.edit_modified():
            try:
                self.ask_to_save_file()
            except DocumentSaveCancelled:
                print('document save cancelled')
                return

        if self.html_file_path:
            self.root.opened_files.remove(self.html_file_path)

        self.destroy()

        # Following is the call to RootWin's quit()
        # method, which in turn counts
        # the number of remaining instances of the MainApp
        # class and terminates the application only if
        # the counter drops to 0.

        self.root.quit()
    
    def center_on_screen(self, width=900, height=700):
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = (sw - width) // 2
        y = (sh - height) // 2
        self.geometry(f"{width}x{height}+{x}+{y}")
    
    

class RootWin(ctk.CTk):
    '''Every MainApp instance should be a child window of the RootWin and
    there should only be a single instance of RootWin.

    Thus we can have multiple MainApp windows within
    a single Python process.'''

    instance_count = 0

    def __init__(self, *pargs, **kwargs):
        if RootWin.instance_count > 0:
            raise RuntimeError(
                'Only one instance of this class is allowed to be created'
                + ' at the same time.')

        RootWin.instance_count += 1
        self.opened_files = []

        ctk.CTk.__init__(self, *pargs, **kwargs)
        self.withdraw()

    def __del__(self):
        '''Tkinter application runs only as long as the Tk root window exists,
        so this is only for the reason of cohesiveness.'''

        RootWin.instance_count -= 1

    def quit(self):
        if len(self.winfo_children()) < 1:
            super().quit()


def main():
    
    root = RootWin()
    splash = SplashScreen(root, "splash.png", timeout=1500, click_to_close=True)
    MainApp(root)
    
    # Завантажуємо PNG-іконку
    icon = ImageTk.PhotoImage(file="icon.png")
    # Встановлюємо іконку вікна
    root.wm_iconphoto(True, icon)
    root.mainloop()


if __name__ == '__main__':
    main()
