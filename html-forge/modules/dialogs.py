import pathlib
import tkinter as tk
from tkinter import filedialog as fd
from modules.utilities import *
from modules.widgets import *
from tkinter import messagebox as msgbox
from modules.tkSimpleDialog import Dialog
from modules.ctkmessagebox import *
import customtkinter as ctk

class InsertImgDialog(Dialog):
    def body(self, parent):
        def adjust_preview(event=None):
            img = getattr(preview_lbl, 'img', None)
            if not img:
                if self.no_img_available:
                    preview_lbl.configure(image=self.no_img_available,
                                          width=preview_def_size['width'],
                                          height=preview_def_size['height'])
                else:
                    preview_lbl.configure(text="No preview", **preview_def_size)
                return
        
            # Отримуємо розміри оригінального зображення
            pil_img = getattr(preview_lbl, 'pil_img', None)
            if pil_img is None:
                return  # якщо немає джерела PIL, не можемо масштабувати
        
            img_w, img_h = pil_img.size
        
            # Розміри області перегляду
            frame_w = preview_lbl.winfo_width() or preview_def_size['width']
            frame_h = preview_lbl.winfo_height() or preview_def_size['height']
        
            # Масштабуємо лише якщо зображення виходить за межі області
            if img_w > frame_w or img_h > frame_h:
                scale = min(frame_w / img_w, frame_h / img_h)
                new_size = (int(img_w * scale), int(img_h * scale))
            else:
                new_size = (img_w, img_h)
        
            # Оновлюємо CTkImage
            preview_lbl.img = ctk.CTkImage(
                light_image=pil_img,
                dark_image=pil_img,
                size=new_size
            )
            preview_lbl.configure(image=preview_lbl.img, width=new_size[0], height=new_size[1])
        

        def img_browse_callback():
            path_to_image = fd.askopenfilename(filetypes=(
                ('Images', ('.jpg', '.jpeg', '.png', '.gif')),
                ('All files', '*')
            ))
            if not path_to_image:
                return

            self.path_to_image = path_to_image
            image_file_name = base_file_name(self.path_to_image)
            self.img_path.set(image_file_name)
            load_preview(path_to_image)

        def load_preview(path):
            try:
                pil_img = Image.open(path).convert("RGBA")
                preview_lbl.pil_img = pil_img
                preview_lbl.img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=pil_img.size)
                preview_lbl.configure(image=preview_lbl.img, width=pil_img.width, height=pil_img.height)

                # Зберігаємо оригінальні розміри
                self.orig_width = pil_img.width
                self.orig_height = pil_img.height

                # Автоматично встановлюємо оригінальні розміри у поля
                self.width_ent.delete(0, 'end')
                self.width_ent.insert(0, str(pil_img.width))
                self.height_ent.delete(0, 'end')
                self.height_ent.insert(0, str(pil_img.height))

            except Exception as e:
                print("load_preview error:", e)
                preview_lbl.img = self.no_img_available
                preview_lbl.pil_img = None
                self.orig_width = self.orig_height = None
                self.width_ent.delete(0, 'end')
                self.height_ent.delete(0, 'end')
            adjust_preview()

        def load_preview_from_url(url):
            try:
                import urllib.request, io
                from PIL import Image

                with urllib.request.urlopen(url) as u:
                    raw_data = u.read()

                pil_img = Image.open(io.BytesIO(raw_data)).convert("RGBA")

                preview_lbl.pil_img = pil_img
                preview_lbl.img = ctk.CTkImage(
                    light_image=pil_img,
                    dark_image=pil_img,
                    size=pil_img.size
                )
                preview_lbl.configure(
                    image=preview_lbl.img,
                    width=pil_img.width,
                    height=pil_img.height
                )

                # Зберігаємо оригінальні розміри
                self.orig_width = pil_img.width
                self.orig_height = pil_img.height

                # Автоматично встановлюємо оригінальні розміри
                self.width_ent.delete(0, 'end')
                self.width_ent.insert(0, str(pil_img.width))
                self.height_ent.delete(0, 'end')
                self.height_ent.insert(0, str(pil_img.height))

            except Exception as e:
                msgbox.showerror("Can't load image from Internet", str(e))
                preview_lbl.img = self.no_img_available
                preview_lbl.pil_img = None
                self.orig_width = self.orig_height = None
                self.width_ent.delete(0, 'end')
                self.height_ent.delete(0, 'end')

            adjust_preview()

        def on_source_change():
            src = img_source.get()
            if src == 'local':
                img_browse_bt.grid()
                self.img_path_ent.configure(state='readonly')
                self.img_path.set('')
            else:  # internet
                img_browse_bt.grid_remove()
                self.img_path_ent.configure(state='normal')
                self.img_path.set('')

        def on_entry_change(*_):
            if img_source.get() == 'internet':
                url = self.img_path.get().strip()
                if url:
                    load_preview_from_url(url)

        # --- Налаштування ---
        try:
            self.no_img_available = tk.PhotoImage(file='icons/no_image_available.png')
        except tk.TclError as e:
            print(e)
            self.no_img_available = ''

        preview_def_size = dict(width=256, height=256)
        self.img_path = tk.StringVar()
        self.path_to_image = ''
        self.img_path.trace_add("write", on_entry_change)

        # Ініціалізація оригінальних розмірів
        self.orig_width = None
        self.orig_height = None

        # --- Джерело зображення ---
        img_source = tk.StringVar(value='local')
        ctk.CTkLabel(parent, text='source:').grid(row=0, column=0, sticky='w', pady=4)
        ctk.CTkRadioButton(parent, text='Local file', variable=img_source, value='local',
                           command=on_source_change).grid(row=0, column=1, sticky='w', pady=4)
        ctk.CTkRadioButton(parent, text='From Internet', variable=img_source, value='internet',
                           command=on_source_change).grid(row=0, column=2, sticky='w', pady=4)

        # --- Поля форми ---
        ctk.CTkLabel(parent, text='File:').grid(row=1, column=0, sticky='w', pady=4)
        self.img_path_ent = ctk.CTkEntry(parent, textvariable=self.img_path, state='readonly')
        self.img_path_ent.grid(row=1, column=1, columnspan=2, sticky='we', pady=4)

        ctk.CTkLabel(parent, text='alt:').grid(row=2, column=0, sticky='w', pady=4)
        self.alt_ent = ctk.CTkEntry(parent)
        self.alt_ent.grid(row=2, column=1, columnspan=2, sticky='we', pady=4)

        ctk.CTkLabel(parent, text='height:').grid(row=3, column=0, sticky='w', pady=4)
        self.height_ent = ctk.CTkEntry(parent)
        self.height_ent.grid(row=3, column=1, columnspan=2, sticky='we', pady=4)

        ctk.CTkLabel(parent, text='width:').grid(row=4, column=0, sticky='w', pady=4)
        self.width_ent = ctk.CTkEntry(parent)
        self.width_ent.grid(row=4, column=1, columnspan=2, sticky='we', pady=4)

        ctk.CTkLabel(parent, text='style:').grid(row=5, column=0, sticky='w', pady=4)
        self.style_ent = ctk.CTkEntry(parent)
        self.style_ent.grid(row=5, column=1, columnspan=2, sticky='we', pady=4)

        img_browse_bt = ctk.CTkButton(parent, text=localize('Browse'), command=img_browse_callback)
        img_browse_bt.grid(row=6, column=1, sticky='we', pady=6)

        ctk.CTkLabel(parent, text=localize('Preview:')).grid(row=0, column=3, pady=4)
        preview_lbl = ctk.CTkLabel(parent, text="", **preview_def_size)
        preview_lbl.grid(row=1, column=3, rowspan=6, padx=10, pady=5, sticky='snwe')
        preview_lbl.img = ''

        tk.Grid.columnconfigure(self, 3, weight=1)
        tk.Grid.rowconfigure(self, 1, weight=1)

    def apply(self):
        path_to_image = ''
        if self.path_to_image:
            path_to_image = pathlib.Path(self.path_to_image).as_uri()

        # Отримуємо поточні значення з полів
        width_val = self.width_ent.get().strip()
        height_val = self.height_ent.get().strip()

        # Визначаємо, чи варто зберігати width/height
        width_to_save = ''
        height_to_save = ''

        # Перевіряємо width
        if width_val.isdigit():
            if self.orig_width is None or int(width_val) != self.orig_width:
                width_to_save = width_val
        elif width_val:  # якщо не число, але щось є (наприклад, "100%")
            width_to_save = width_val

        # Перевіряємо height
        if height_val.isdigit():
            if self.orig_height is None or int(height_val) != self.orig_height:
                height_to_save = height_val
        elif height_val:
            height_to_save = height_val

        self.result = {
            'src'      : path_to_image,
            'alt'      : str(self.alt_ent.get()),
            'height'   : height_to_save,
            'width'    : width_to_save,
            'style'    : str(self.style_ent.get())
        }


class InsertDoctypeDialog(Dialog):
    def body(self, master):
        self.doctype_var = tk.IntVar()
        self.doctype_var.set(0)
        ctk.CTkRadioButton(
            master, text='HTML5 Doctype', variable=self.doctype_var,
            command=self.on_dtype_sel, value=0
        ).grid(row=0, column=0, sticky='w')

        ctk.CTkRadioButton(
            master, text='Other:', variable=self.doctype_var,
            command=self.on_dtype_sel, value=1
        ).grid(row=1, column=0, sticky='w')

        self.doc_type = {
            'HTML 4.01 Strict': '<!DOCTYPE HTML PUBLIC '
            + '"-//W3C//DTD HTML 4.01//EN" '
            + '"http://www.w3.org/TR/html4/strict.dtd">',

            'HTML 4.01 Transitional': '<!DOCTYPE HTML PUBLIC '
            + '"-//W3C//DTD HTML 4.01 Transitional//EN" '
            + '"http://www.w3.org/TR/html4/loose.dtd">',

            'HTML 4.01 Frameset': '<!DOCTYPE HTML PUBLIC '
            + '"-//W3C//DTD HTML 4.01 Frameset//EN" '
            + '"http://www.w3.org/TR/html4/frameset.dtd">',

            'XHTML 1.0 Strict': '<!DOCTYPE html PUBLIC '
            + '"-//W3C//DTD XHTML 1.0 Strict//EN" "http://www.w3.o'
            + 'rg/TR/xhtml1/DTD/xhtml1-strict.dtd">',

            'XHTML 1.0 Transitional': '<!DOCTYPE html PUBLIC '
            + '"-//W3C//DTD XHTML 1.0 Transitional//EN" "http://www.w3'
            + '.org/TR/xhtml1/DTD/xhtml1-transitional.dtd">',

            'XHTML 1.0 Frameset': '<!DOCTYPE html PUBLIC "-//W3C//'
            + 'DTD XHTML 1.0 Frameset//EN" "http://www.w3.org/TR/'
            + 'xhtml1/DTD/xhtml1-frameset.dtd">',

            'XHTML 1.1': '<!DOCTYPE html PUBLIC "-'
            + '//W3C//DTD XHTML 1.1//EN" "http://www.w3.org/TR'
            + '/xhtml11/DTD/xhtml11.dtd">'}

        self.dtype_option = tk.StringVar()
        self.dtype_option.set('HTML 4.01 Strict')

        self.dtype_version = tk.OptionMenu(
            master, self.dtype_option, *self.doc_type)
        self.dtype_version.configure(state="disabled")
        self.dtype_version.grid(row=1, column=1)

    def on_dtype_sel(self):
        "on doctype select"

        {
            '0': lambda: self.dtype_version.configure(state='disabled'),
            '1': lambda: self.dtype_version.configure(state='normal')
        }[str(self.doctype_var.get())]()

    def apply(self):
        val = self.doctype_var.get()

        if val == 0:
            self.result = '<!DOCTYPE html>'
        elif val == 1:
            self.result = self.doc_type[self.dtype_option.get()]
        else:
            raise ValueError(
                'Unexpected value returned by self.doctype_var.get():', val)
        self.result += '\n'


class SearchTextDialog(Dialog):
    def __init__(self, master, txt_fld: tk.Text):
        for attr in 'direction', 'mode', 'case':
            setattr(self, attr, tk.IntVar())

        self.last_idx = txt_fld.index(tk.INSERT)

        self.txt_field_ref = txt_fld
        txt_fld.tag_configure(
            'highlight', background='blue', foreground='white')

        Dialog.__init__(self, master, title=localize('Search phrase:'))

    def body(self, master):
        for col, name in zip(range(0, 3), ('Direction:', 'Mode:', 'Case:')):
            ctk.CTkLabel(master, text=localize(name)).grid(column=col, row=0, sticky="w")

        col = 0
        for names, var in ((('forward', 'backward'), self.direction),
                           (('exact', 'regexp'), self.mode),
                           (('case', 'nocase'), self.case)):
            for row, name in zip(range(1, 3), names):
                val = row - 1
                ctk.CTkRadioButton(
                    master,
                    text=localize(name),
                    variable=var,
                    value=val
                ).grid(column=col, row=row, sticky="w",pady=4)
            col += 1

        self.entry_text = tk.StringVar()
        ctk.CTkLabel(master, text=localize('Search for:')).grid(column=0, row=3, sticky="w")
        entry = ctk.CTkEntry(master, width=200, textvariable=self.entry_text)
        entry.grid(column=1, row=3, columnspan=3, sticky="w",pady=4)

        return entry

    def buttonbox(self):
        Dialog.buttonbox(self)
        self.ok_bt.configure(text=localize('Search'))
        self.cancel_bt.configure(text=localize('Close'))

    def ok(self, event=None):
        self.search_text()

    def get_word_end_index(self, init_idx, text_len):
        '''Returns outer bound of a given phrase in the form
        of a tk.Text index: line.column.'''
        return self.txt_field_ref.index('{0}+{1}c'.format(
            init_idx, text_len))

    def clear_tags(self):
        self.txt_field_ref.tag_remove('highlight', '1.0', tk.END)

    def highlight_text(self, start_idx, end_idx):
        self.txt_field_ref.tag_add('highlight', start_idx, end_idx)

    def highlight_make_visible(self, found_text_idx, last_idx):
        self.highlight_text(found_text_idx, last_idx)
        self.bring_index_up(found_text_idx)

    def _search_text(
            self, search_txt, direction, mode,
            case, start_idx, stop_idx=None):
        """Returns indices marking search phrase bounds if successes.
        None otherwise."""

        # Put all search code into UML diagrams.
        # merge this meth into search_text()

        found_text_idx = self.txt_field_ref.search(
            search_txt, start_idx, stop_idx, forwards=direction,
            backwards=direction, exact=mode, regexp=mode, nocase=case)

        if found_text_idx:
            self.clear_tags()
            self.last_idx = '{0}+{1}c'.format(found_text_idx, len(search_txt))
            self.txt_field_ref.mark_set('insert', found_text_idx)
            self.highlight_make_visible(found_text_idx, self.last_idx)

            return found_text_idx, self.last_idx

    def get_form_values(self):
        return (self.entry_text.get(),
                self.direction.get(),
                self.mode.get(),
                self.case.get())

    def get_start_stop_idx(self, direction):
        """Returns indices needed by search methods
        for seeking through contents of the tk.Text."""

        if direction == 0:  # forward search
            start_idx = self.last_idx
            stop_idx = tk.END
        else:
            start_idx = self.txt_field_ref.index(tk.INSERT)
            stop_idx = '1.0'

        return start_idx, stop_idx

    def search_text(self):
        (entry_text, direction, mode, case, *other) = self.get_form_values()
        if not entry_text:
            return

        start_idx, stop_idx = self.get_start_stop_idx(direction)
        found_text_idxs = self._search_text(
            entry_text, direction, mode, case, start_idx, stop_idx)

        if not found_text_idxs and direction == 0:
            self.ask_to_restart_search(direction)
        elif not found_text_idxs:
            print(found_text_idxs, direction)
            CTkMessagebox(
                title=localize('End of backward search'),
                message=localize('You reached the beginning of the document.'))

    def bring_index_up(self, idx):
        '''Moves the view into the position of a given index.'''
        self.txt_field_ref.see(idx)

    def cancel(self, event=None):
        self.clear_tags()
        Dialog.cancel(self, event)

    def ask_to_restart_search(self, direction):
        msg = CTkMessagebox(title=localize('End of search'), message=localize('Do you want to restart search?'),
                        icon="question", option_1="Cancel", option_2="No", option_3="Yes")
        response = msg.get()
    
        decision =(response=="Yes")


        if decision is True:
            if direction == 0:
                self.last_idx = '1.0'
            else:
                self.last_idx = tk.END
            self.ok()


class ReplaceTextDialog(SearchTextDialog):
    def __init__(self, *pargs, **kwargs):
        SearchTextDialog.__init__(self, *pargs, **kwargs)

    def body(self, master):
        focus = SearchTextDialog.body(self, master)

        ctk.CTkLabel(master, text=localize('Replace with:')).grid(column=0, row=4, sticky="w")
        self.replace_entry = tk.StringVar()
        replace_ent = ctk.CTkEntry(
            master, width=200, textvariable=self.replace_entry)
        replace_ent.grid(column=1, row=4, columnspan=3, sticky="w")

        self.replace_all_var = tk.IntVar()
        ctk.CTkCheckBox(master, text=localize('Replace all'),                         
                       variable=self.replace_all_var).grid(column=1, row=5,pady=4)

        return focus

    def get_form_values(self):
        return (SearchTextDialog.get_form_values(self)
                + (self.replace_entry.get(),))

    def phrase_replacer(self, idx_1, idx_2, new_phrase):
        self.txt_field_ref.delete(idx_1, idx_2)
        self.txt_field_ref.insert(idx_1, new_phrase)

    def replace_text(
            self, searched_text, mode, case, replace_txt,
            interactive_mode=False, direction=0,):
        '''Searches and replaces text from the current cursor position
        to the end of the document (noninteractive mode is default).'''

        start_idx, stop_idx = self.get_start_stop_idx(direction)
        found_text_len = tk.IntVar()
        end_text_idx = ''
        replaced_phrases_no = 0

        def _noninteractive_replace():
            nonlocal found_text_init_idx, end_text_idx
            nonlocal replace_txt, replaced_phrases_no

            self.phrase_replacer(
                found_text_init_idx, end_text_idx, replace_txt)
            end_text_idx = self.get_word_end_index(
                found_text_init_idx, len(replace_txt))
            replaced_phrases_no += 1

        def _interactive_replace():
            decision = msgbox.askyesnocancel(
                parent=self, title=localize('Found phrase'), message=localize('Replace?'))

            if decision is True:
                _noninteractive_replace()
            elif decision is None:
                raise BreakLoop

        while True:
            found_text_init_idx = self.txt_field_ref.search(
                searched_text, start_idx, stop_idx, count=found_text_len,
                backwards=direction, exact=mode, regexp=mode, nocase=case)

            if not found_text_init_idx:
                break

            end_text_idx = self.get_word_end_index(
                    found_text_init_idx, found_text_len.get())

            if interactive_mode:
                self.highlight_make_visible(found_text_init_idx, end_text_idx)
                try:
                    _interactive_replace()
                except BreakLoop:
                    break
                self.clear_tags()
            else:
                _noninteractive_replace()

            if direction == 0:
                start_idx = end_text_idx
            else:
                start_idx = found_text_init_idx

        title = localize('Search and replace summary')
        if replaced_phrases_no:
            message = localize('Number of changes made: {}.').format(replaced_phrases_no)
        else:
            message = localize('No changes have been made.')

        CTkMessagebox(title=title, message=message)

    def ok(self, event=None):
        (search_txt, direction,
         mode, case, replace_txt) = self.get_form_values()

        if not search_txt:
            return

        self.clear_tags()

        if self.replace_all_var.get():
            self.last_idx = '1.0'
            self.replace_text(searched_text=search_txt, mode=mode, case=case,
                              replace_txt=replace_txt)
        else:
            self.replace_text(
                search_txt, mode, case,
                replace_txt, direction=direction, interactive_mode=True)


class CollectValues(Dialog):
    "Generic dialog to collect value/boolean input."

    def __init__(
            self, parent, title=None, booleans=[], inputs=[], maxlength=100):
        self.fields = []
        self.inputs = inputs
        self.booleans = booleans
        self.maxlength = maxlength

        Dialog.__init__(self, parent, title)

    def body(self, master):
        if self.inputs:
            self.inputs_frame = ctk.CTkFrame(master, fg_color="#ebebeb")
            self.inputs_fr(self.inputs_frame)

        if self.booleans:
            self.booleans_frame = ctk.CTkFrame(master, fg_color="#ebebeb")
            self.booleans_fr(ctk.CTkFrame(master, fg_color="#ebebeb"))

    def inputs_fr(self, frame):
        frame.pack()
        row = 0
        for items in self.inputs:
            for name in items[1]:
                ctk.CTkLabel(frame, text=name+':').grid(column=0, row=row,pady=4)
                setattr(self, name+'__', items[0](frame))
                getattr(self, name+'__').grid(
                    column=1, row=row, columnspan=2, sticky='we',pady=4)
                row += 1

            self.fields.extend(items[1])

    def booleans_fr(self, frame):
        frame.pack()
        row = 0
        col = 0
        for name in self.booleans:
            if row > 1:
                row = 0
                col += 1

            setattr(self, name+'__', tk.IntVar())
            setattr(self, name+'_cbutton', ctk.CTkCheckBox(
                frame, text=name, variable=getattr(self, name+'__')))

            getattr(self, name+'_cbutton').grid(
                column=col, row=row, sticky='w', pady=4)
            row += 1

    def validate(self):
        try:
            for field in self.fields:
                fld = getattr(self, field+'__')

                if (
                        type(fld) is ctk.CTkEntry and
                        (len(fld.get())) > self.maxlength
                ):
                    raise ValueError(
                        f'The text in the field "{field}" is too long.')

                elif type(fld) is tk.Spinbox:
                    if not fld.get().isdigit():
                        raise ValueError(
                            f'The value in the field "{field}"'
                            + ' should be numerical.')
                else:
                    if hasattr(fld, 'get'):
                        # getting widget's value can raise exception
                        fld.get()

        except ValueError as err:
            msgbox.showerror(parent=self, title='Input error', message=err)
            return False

        else:
            return True

    def apply(self):
        # using dict() instead of unpacking dict comprehension
        # wouldn't be sufficient?
        self.result = {
            **{bl: bl for bl in self.booleans
               if getattr(self, bl+'__').get()}}

        val = dict()
        for attr_name in self.fields:
            attr = getattr(self, attr_name+'__')

            if attr.cget('state') == 'disabled':
                continue

            if type(attr) is tk.Spinbox:
                sbox_val = attr.get()
                if int(sbox_val) > 0:
                    val = {attr_name: sbox_val}
            else:
                val = {attr_name: attr.get()}

            if val:
                self.result.update(val)
                val = {}


class HttpEquivDialog(CollectValues):
    def __init__(self, parent, *pargs, **kwargs):
        options = ('content-type', 'content-security-policy', 'default-style',
                   'refresh', 'x-ua-compatible')

        CollectValues.__init__(
            self, parent, *pargs, inputs=[
                (lambda parent: SelectMenu(
                    parent, *options, command=self.mtag_cb), ('http-equiv',)),
                (ctk.CTkEntry, ('content',))],
            **kwargs)

    def body(self, master):
        CollectValues.body(self, master)
        filetypes = [('CSS Stylesheets', '.css'), ('All files', '*')]

        # had to add it manually:
        #
        self.css_fc = FileChooser(
            self.inputs_frame, filetypes=filetypes)
        self.css_fc.grid(column=1, row=3)
        self.mtag_cb('content-type')

    def mtag_cb(self, val):
        self.content__.configure(state='normal')
        self.css_fc.disable(True)

        if val == 'content-type':
            self.set_text('text/html; charset=utf-8')

        elif val == 'default-style':
            self.content__.configure(state='disabled')
            self.css_fc.disable(False)

        elif val == 'x-ua-compatible':
            self.set_text('IE=edge')

        else:
            self.set_text()

    def set_text(self, text=''):
        "set text in self.content__"

        self.content__.delete(0, tk.END)
        self.content__.insert(0, text)

    def apply(self):
        CollectValues.apply(self)

        if not self.css_fc.disabled():
            self.result.update({'content': self.css_fc.get()})


if __name__ == '__main__':
    # tests (for manual testing only):
    root = tk.Tk()
    hed = HttpEquivDialog(root)
    # print(cv.result)
    tk.mainloop()
