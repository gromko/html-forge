import customtkinter as ctk
from modules.widgets import *
from modules.utilities import *
from modules.icons_serialized import icon
from modules.dialogs import *
from tkinter import ttk
from tkinter import colorchooser
from modules.html_text import *
from modules.htmlpreview import *
import customtkinter as ctk
from modules.color_picker import *
from modules.localize import localize
from PIL import Image

file_types = (
    ('Html files', ('.htm', '.html')),
    ('Text files', '.txt'),
    ('All files', '*'))

   
def get_ev_cb(obj, event: str):
    '''Get event callback
    Returns callback for tkinter events such as cut, copy, paste.
    obj - tkinter class instance with focus_get() method'''

    return lambda: obj.focus_get().event_generate(event)


class UnsavedDocument(Exception): pass
class DocumentSaveCancelled(UnsavedDocument): pass
class BreakLoop(Exception): pass

class LineNumbers(ctk.CTkCanvas):
    def __init__(self, parent, text_widget, *args, **kwargs):
        super().__init__(parent, width=40, bg="#2d3748", highlightthickness=0, *args, **kwargs)
        self.text_widget = text_widget

        # події, які оновлюють номери
        self.text_widget.bind("<<Change>>", self.redraw)
        self.text_widget.bind("<Configure>", self.redraw)
        self.text_widget.bind("<KeyRelease>", self.redraw)
        self.text_widget.bind("<Return>", self._on_return)   # <--- нове
        self.redraw()

    def _on_return(self, event=None):
        # невелика затримка, щоб Text встиг додати новий рядок
        self.after(1, self.redraw)

    def redraw(self, event=None):
        self.delete("all")
        i = self.text_widget.index("@0,0")
        while True:
            dline = self.text_widget.dlineinfo(i)
            if dline is None:
                break
            y = dline[1]
            line_number = str(i).split(".")[0]
            self.create_text(38, y,    # майже біля правого краю
                anchor="ne",           # вирівнювання справа
                text=line_number,
                fill="lightgray",
                font=("Courier New", 10)
            )
            i = self.text_widget.index(f"{i}+1line")

            
class SpecialCharactersFrame(ctk.CTkFrame):
    def __init__(self, parent, header, cols=1, *args, **kwargs):
        ctk.CTkFrame.__init__(self, parent, fg_color='#1f2936', *args, **kwargs)
        self.parent = parent
        self.header = header

        self.no_of_cols = cols if cols > 0 else 1
        self.cur_row = 0
        self.cur_col = 0
        self.entity_switch_var = ctk.IntVar()

        self.__setup_widgets()

    def __setup_widgets(self):
        self.bt_frame = ctk.CTkFrame(self, fg_color='#1f2936')
        self.entity_switch_rb = ctk.CTkCheckBox(
            self, text='html entity', variable=self.entity_switch_var)

        self.bt_frame.grid(row=0, column=0)
        self.entity_switch_rb.grid(row=2, column=0)

    def def_chars(self, fn_obj):
        "Special characters."
    
        for c, e in (
                ('←', '&#8592;'), ('↑', '&#8593;'),
                ('→', '&#8594;'), ('↓', '&#8595;'),
                ('⁕', '&#8277;'), ('æ', '&#230;'),
                ('®', '&#174;'), ('©', '&copy;'),
                ('½', '&#189;'), ('∅', '&empty;'),
                ('£', '&#163;'), ('¢', '&cent;'),
                ('¥', '&yen;'), ('€', '&euro;'),
                ('«', '&#171;'), ('»', '&#187;'),
                ('…', '&hellip;'), ('–', '&ndash;'),
                ('—', '&mdash;'), ('―', '&#8213;'),
                ('†', '&dagger;'), ('‡', '&Dagger;'),
                ('␣', '&nbsp;'), ('<', '<'),
                ('>', '>'), ('&', '&amp;'),
                ('"', '&quot;'), ("'", '&apos;'),
                ('§', '&#167;'), ('⋔', '&#x22D4;'),    
                
                ('±', '&plusmn;'),  
                ('∞', '&infin;'),
                ('√', '&radic;'),
                ('≈', '&asymp;'), 
                ('≠', '&ne;'), 
                ('≤', '&le;'), 
                ('≥', '&ge;'),
                ('π', '&pi;'), 
                ('µ', '&micro;'),
                ('Ω', '&Omega;'), 
                ('α', '&alpha;'),
                ('β', '&beta;'),
                ('γ', '&gamma;'),
                ('δ', '&delta;'),
                ('∑', '&sum;'),
                ('∏', '&prod;'),
                ('∫', '&int;'),
                ('∆', '&Delta;'),
                ('◊', '&loz;'),
                ('♥', '&hearts;'),
                ('♦', '&diams;'),
                ('♣', '&clubs;'),  
                ('♠', '&spades;'),
                ('✓', '&#10003;')
        ):
            self.add_char_bt(
                char=c, callback=self.get_char(fn_obj, char=c, htm_entity=e))
    

    def add_char_bt(self, char: str, callback=None):
        """Adds a new button in a free row/column slot."""
        ctk.CTkButton(
            self.bt_frame, 
            text=char, 
            fg_color='#1f2936',  
            text_color='white', 
            command=callback,
            width=20,
            height=20).grid(
                row=self.cur_row, column=self.cur_col)

        if self.cur_col == self.no_of_cols - 1:
            self.cur_row += 1
            self.cur_col = 0
        else:
            self.cur_col += 1

    def get_char(self, fn_obj, char : str = 'c', htm_entity : str = None):
        """Returns callbacks for buttons.
        fn_obj - callable that accepts string as an input."""
        def char_callback():
            if self.entity_switch_var.get() == 0:
                fn_obj(char)
            else:
                fn_obj(htm_entity)
        return char_callback


# ================================
# НОВИЙ БАЗОВИЙ КЛАС ДЛЯ HTML-ПАНЕЛЕЙ
# ================================
class HtmlToolBar(ctk.CTkFrame):
    def __init__(self, parent, editor, *args, **kwargs):
        super().__init__(parent, height=50, *args, **kwargs, fg_color='#1f2936')
        self.pack_propagate(False)
        self.grid_propagate(False)        
        self.grid_rowconfigure(0, weight=1)
        
        self.editor = editor  # ← EditHtml
        self.cur_widgets_col = 0
        self.widgets = list()
        self.user_widgets = list()

        self.tools()

    def sel_menu_target(self, parent):
        return ctk.CTkOptionMenu(parent, values=['_self', '_blank', '_parent', '_top'])

    def formmethod(self, parent):
        return ctk.CTkOptionMenu(parent, values=['get', 'post'])

    def tag_f(self, tag_name, cnt='\n', **kwargs):
        self.editor.insert_tag(
            *self.editor.get_selection_indices(), tag_name,
            closing_tag=True, start_txt=cnt, end_txt=cnt, **kwargs)

    def ctag_f(self, tag_name, closing_tag=True, **kwargs):
        self.editor.insert_tag(
            *self.editor.get_selection_indices(), tag_name,
            closing_tag=closing_tag, **kwargs)

    def tag(self, tag_name, **kwargs):
        return lambda: self.tag_f(tag_name, cnt='\n', **kwargs)

    def ctag(self, tag_name, **kwargs):
        return lambda: self.ctag_f(tag_name, **kwargs)

    def stag(self, tag_name, **kwargs):
        return lambda: self.editor.insert_formatting_tag(opening_tag=tag_name, **kwargs)

    def collect_values_dialog(self, inputs, booleans, tag, **kwargs):
        self.editor.dialog_insert_tag(
            dialog_obj=lambda parent, title=None: CollectValues(
                parent=parent, title=title, inputs=inputs, booleans=booleans),
            opening_tag=tag, **kwargs)

    def dialog_generator(self, inputs, booleans, tag, *args, title=None,
                         start_txt='\n', end_txt='\n', icon=None, **kwargs):
        return (icon, tag, lambda:
                self.collect_values_dialog(inputs, booleans, tag, title=title,
                                           start_txt='\n', end_txt='\n', **kwargs))

    def add_widget(self, widget, *pargs, padx=1, **kwargs):
        btn = widget(self, *pargs, **kwargs)
        self.widgets.append(btn)
        btn.grid(row=0, column=self.cur_widgets_col, sticky='', padx=padx, pady=2)
        self.cur_widgets_col += 1

    def add_tool_buttons(self, *tools):
        for tool in tools:
            self.add_widget(IconButton, *tool)

    def separator(self):
        self.add_widget(ctk.CTkFrame, width=1, fg_color="#374151", padx=3)

    def tools(self):
        pass  # implemented in derived classes


# ================================
# ГОЛОВНА ПАНЕЛЬ (НЕ HTML-ПАНЕЛЬ!)
# ================================
class MainToolBar(ctk.CTkFrame):
    def __init__(self, parent, *args, **kwargs):
        super().__init__(parent, height=50, width=400, *args, **kwargs, fg_color='#1f2936')
       
        self.pack_propagate(False)
        self.grid_propagate(False)
        self.grid_rowconfigure(0, weight=1) 
        
        self.parent = parent
        self.cur_widgets_col = 0
        self.widgets = []
        self.tools()

    def add_widget(self, widget, *pargs, padx=1, **kwargs):
        # Якщо в аргументах передано текст — локалізуємо його
        if 'text' in kwargs and isinstance(kwargs['text'], str):
            kwargs['text'] = localize(kwargs['text'])
        elif len(pargs) >= 1 and isinstance(pargs[0], str):
            # Якщо текст передається позиційно (наприклад: IconButton, icon, 'Text', command)
            pargs = list(pargs)
            pargs[0] = localize(pargs[0])
    
        # Створюємо віджет із оновленим текстом
        btn = widget(self, *pargs, **kwargs)
        self.widgets.append(btn)
        btn.grid(row=0, column=self.cur_widgets_col, sticky='n', padx=padx, pady=2)
        self.cur_widgets_col += 1
    

    def add_tool_buttons(self, *tools):
        for tool in tools:
            self.add_widget(IconButton, *tool)

    def separator(self):
        self.add_widget(ctk.CTkFrame, width=1, fg_color="#374151", padx=3)

    def tools(self):
        self.add_tool_buttons(
            (icon('newfile.png'), 'New', self.parent._new_instance),
            (icon('folder_open.png'), 'Open', self.parent.open_document),
            (icon('save_file.png'), 'Save', self.parent.save_document),
            (icon('save_as.png'), 'Save as', self.parent.save_document_as))

        self.separator()
        
        self.add_tool_buttons(
            (icon('undo_icon.png'), 'Undo',
             self.parent.main_tabs.edit_html.edit_undo),
            (icon('redo_icon.png'), 'Redo',
             self.parent.main_tabs.edit_html.edit_redo))

        self.separator()

        self.add_tool_buttons(
            (icon('copy.png'), 'Copy', get_ev_cb(self.parent, '<<Copy>>')),
            (icon('cut.png'), 'Cut', get_ev_cb(self.parent, '<<Cut>>')),
            (icon('paste.png'), 'Paste', get_ev_cb(self.parent, '<<Paste>>')))

        self.separator()

        self.add_tool_buttons(
            (icon('search.png'), 'Search', self.parent.find_text),
            (icon('globe_icon.png'), 'Browser', self.parent.view_in_browser))


# ================================
# HTML-ПАНЕЛІ (успадковують HtmlToolBar)
# ================================
class PageStructureBar(HtmlToolBar):
    def tools(self):
        media_types = ['', 'all', 'print', 'screen', 'speech']
        referrer_policy_list = ['', 'no-referrer', 'no-referrer-when-downgrade', 'origin', 'origin-when-cross-origin', 'unsafe-url']
        referrer_policy = (lambda parent: ctk.CTkOptionMenu(parent, values=referrer_policy_list), ('referrerpolicy',))
        crossorigin = (lambda parent: ctk.CTkOptionMenu(parent, values=['', 'anonymous', 'use-credentials']), ('crossorigin',))
        link_rel = ['alternate', 'author', 'dns-prefetch', 'help', 'icon', 'license', 'next', 'pingback', 'preconnect', 'prefetch', 'preload', 'prerender', 'prev', 'search', 'stylesheet']

        script_inputs = (
            crossorigin, referrer_policy,
            (lambda parent: ctk.CTkOptionMenu(parent, values=['', 'True', 'False']), ('nomodule',)),
            (lambda parent: ctk.CTkOptionMenu(parent, values=['', 'application/javascript', 'module']), ('type',)),
            (lambda parent: FileChooser(parent, filetypes=[('Javascript files', '*js'), ('All files', '*')]), ('src',))
        )
        script_bools = ('async', 'defer')

        link_inputs = [
            crossorigin,
            (lambda parent: ctk.CTkOptionMenu(parent, values=media_types), ('media',)),
            referrer_policy,
            (lambda parent: ctk.CTkOptionMenu(parent, values=link_rel), ('rel',)),
            (ctk.CTkEntry, ('sizes', 'title', 'type', 'hreflang')),
            (lambda parent: FileChooser(parent, filetypes=[('Css stylesheets', '*css'), ('All files', '*')]), ('href',))
        ]

        self.add_tool_buttons(
            (icon('doctype.png' ), '!doc', self.editor.insert_doctype),
            (icon('head.png'    ), 'head', self.tag('head')),
            (icon('external_link.png'), 'link', lambda: self.collect_values_dialog(inputs=link_inputs, booleans=[], tag='link', title='Insert external link')),
            (icon('css.png'), 'style', self.tag('style', opts='type="text/css"')),
            (icon('script.png'), 'script', lambda: self.collect_values_dialog(inputs=script_inputs, booleans=script_bools, tag='script', title='Insert script', closing_tag=True)),
            (icon('title.png'), 'title', self.ctag('title')),
            (icon('body.png'), 'body', self.tag('body'))
        )

        self.separator()
        self.add_widget(lambda parent: ctk.CTkLabel(parent, text='Meta:', text_color="white"))
        self.add_meta_menu()

    def add_meta_menu(self):
        self.meta_types = ['charset', 'http-equiv', 'name']
        self.add_widget(lambda parent: ctk.CTkOptionMenu(parent, values=self.meta_types, command=self.meta_http_equiv_cb))
        self.meta_names = ['application-name', 'author', 'description', 'generator', 'keywords', 'viewport']

    def meta_http_equiv_cb(self, val):
        if val == 'name':
            inputs = [(lambda parent: ctk.CTkOptionMenu(parent, values=self.meta_names), ('name',)), (ctk.CTkEntry, ('content',))]
            self.collect_values_dialog(inputs=inputs, booleans=[], tag='meta')
        elif val == 'http-equiv':
            self.editor.dialog_insert_tag(opening_tag='meta', dialog_obj=HttpEquivDialog, title='Insert meta tag:')
        elif val == 'charset':
            self.editor.insert_formatting_tag('meta', opts='charset="utf-8"')


class StandardTools(HtmlToolBar):
    def tools(self):
        self.add_tool_buttons(
            (icon('html.png'    ), 'html', self.tag('html')),
            (icon('paragraph.png'), 'P', self.ctag('p')),
            (icon('newline.png'), 'newline', self.stag('br /')),
            (icon('div.png'), 'div', self.ctag('div', opts='class=""')),
            (icon('span.png'), 'span', self.ctag('span', opts='class=""')),
            (icon('hr.png'), 'hr', self.stag('hr /')),
            (icon('insert_image.png'), 'img', lambda: self.editor.dialog_insert_tag(opening_tag='img', title='Insert image', dialog_obj=InsertImgDialog)),
            (icon('insert_hyperlink.png'), 'anchor', lambda: self.collect_values_dialog(inputs=[(ctk.CTkEntry, ('href', 'rel')), (self.sel_menu_target, ('target',))], booleans=[], tag='a', closing_tag=True))
        )
        self.separator()
        self.add_tool_buttons(
            (icon('comment.png'), '<!-', lambda: self.editor.insert_startendtag('<!-- ', ' -->', *self.editor.get_selection_indices()))
        )


class TableBar(HtmlToolBar):
    def tools(self):
        self.add_tool_buttons((icon('insert_table.png'), 'table_creator', self.editor.table_creator))
        self.separator()
        self.add_tool_buttons(
            (icon('table.png'), 'table', self.tag('table')),
            (icon('insert_row.png'), 'row', self.ctag('tr')),
            (icon('table_header.png'), 'th', self.ctag('th')),
            (icon('table_cell.png'), 'td', self.ctag('td'))
        )


class FontTools(HtmlToolBar):
    def tools(self):
        self.add_tool_buttons(
            (icon('bold_type.png'), 'B', self.ctag('b')),
            (icon('font_italic.png'), 'I', self.ctag('i')),
            (icon('strikethrough.png'), 'S', self.ctag('strike')),
            (icon('underline.png'), 'U', self.ctag('u'))
        )
        self.separator()
        self.add_tool_buttons(
            (icon('superscript.png'), 'sup', self.ctag('sup')),
            (icon('subscript.png'), 'sub', self.ctag('sub'))
        )
        self.separator()
        headers = {f'Header {h}': f'h{h}' for h in range(1, 7)}
        def header_command(header):
            self.editor.insert_formatting_tag(opening_tag=headers[header], closing_tag=True)
        self.add_widget(lambda parent: ctk.CTkOptionMenu(parent, values=list(headers.keys()), command=header_command))


class ListTab(HtmlToolBar):
    def tools(self):
        self.add_tool_buttons(
            (icon('unordered_list.png'), 'ul', self.tag('ul')),
            (icon('ordered_list.png'), 'ol', self.tag('ol')),
            (icon('list_item.png'), 'li', self.ctag('li'))
        )
        self.separator()
        self.add_tool_buttons(
            (icon('definition_list.png'), 'dl', self.tag('dl')),
            (icon('defined_term.png'), 'dt', self.ctag('dt')),
            (icon('definition.png'), 'dd', self.ctag('dd'))
        )


class SemanticTags(HtmlToolBar):
    def tools(self):
        self.add_tool_buttons(
            (icon('strong.png'), 'strong', self.ctag('strong')),
            (icon('emph.png'), 'em', self.ctag('em')),
            (icon('blockquote.png'), 'blockquote', lambda: self.editor.insert_tag(*self.editor.get_selection_indices(), 'blockquote', closing_tag=True, start_txt='\n<p>', end_txt='</p>\n')),
            (icon('quote.png'), 'q', self.ctag('q', opts='cite=""')),
            (icon('cite_art.png'), 'cite', self.ctag('cite')),
            (icon('abbr.png'), 'abbr', self.ctag('abbr', opts='title=""')),
            (icon('dfn.png'), 'dfn', self.ctag('dfn')),
            (icon('address_book.png'), 'addr', self.ctag('address')),
            (icon('erase.png'), 'del', self.ctag('del')),
            (icon('insert.png'), 'ins', self.ctag('ins')),
            (icon('s_incorrect.png'), 's', self.ctag('s'))
        )


class FormTab(HtmlToolBar):
    def tools(self):
        sel_inputs = [(ctk.CTkEntry, ('form', 'name')), (lambda parent: ctk.CTkEntry(parent, width=80), ('size',))]
        sel_booleans = ('autofocus', 'disabled', 'multiple', 'required')

        def insert_textarea(parent, title):
            txarea_inputs = [
                (lambda parent: ctk.CTkEntry(parent, width=80), ('cols', 'maxlength', 'rows')),
                (ctk.CTkEntry, ('name', 'placeholder', 'dirname', 'form')),
                (lambda parent: ctk.CTkOptionMenu(parent, values=['', 'hard', 'soft']), ('wrap',))
            ]
            txarea_booleans = ('autofocus', 'disabled', 'readonly', 'required')
            return CollectValues(parent, title, inputs=txarea_inputs, booleans=txarea_booleans)

        self.add_tool_buttons(
            (icon('webform.png'), 'form', lambda: self.editor.dialog_insert_tag(
                dialog_obj=lambda parent, title: CollectValues(parent, title=title, inputs=[
                    (ctk.CTkEntry, ['action']),
                    (lambda parent: ctk.CTkOptionMenu(parent, values=['', 'get', 'post']), ['method'])]),
                opening_tag='form', closing_tag=True, title='Insert form', start_txt='\n', end_txt='\n')),
            self.dialog_generator(sel_inputs, sel_booleans, 'select', icon=icon('select_form.png'), title='Insert select tag:', closing_tag=True),
            (icon('textarea.png'), 'textarea', lambda: self.editor.dialog_insert_tag(dialog_obj=insert_textarea, opening_tag='textarea', closing_tag=True, title='Insert textarea', start_txt='\n', end_txt='\n')),
            self.dialog_generator([(ctk.CTkEntry, ('form', 'name'))], ['disabled'], 'fieldset', icon=icon('fieldset.png'), title='Insert fieldset:', closing_tag=True),
            (icon('legend.png'), 'legend', self.ctag('legend')),
            (icon('button.png'), 'button', self.ctag('button', opts='type="submit"')),
            (icon('option.png'), 'option', self.ctag('option', opts='value=""')),
            (icon('opt_group.png'), 'opt_gr', self.tag('optgroup', opts='label=""')),
            (icon('label.png'), 'label', self.ctag('label', opts='for=""'))
        )
        self.add_html_inputs()

    def add_html_inputs(self):
        self.input_std_opts_vals = [(ctk.CTkEntry, ('name', 'id', 'value'))]
        self.input_std_opts_vals_bools = ('disabled', 'readonly')

        self.input_list_dialog = {
            'file': {'booleans': ('accept', 'multiple')},
            'image': {'inputs': [
                (ctk.CTkEntry, ('formaction',)),
                (lambda parent: FileChooser(parent, filetypes=(('Images', ('.jpg', '.jpeg', '.png', '.gif')), ('All files', '*'))), ('src',)),
                (self.sel_menu_target, ('formtarget',)),
                (self.formmethod, ('formmethod',))]
            },
            'submit': {'booleans': ('formnovalidate',), 'inputs': [
                (ctk.CTkEntry, ('formaction',)),
                (self.sel_menu_target, ('formtarget',)),
                (self.formmethod, ('formmethod',))]
            },
            'tel': {'inputs': [(ctk.CTkEntry, ('list', 'pattern', 'placeholder'))]},
            'url': {'inputs': [(ctk.CTkEntry, ('list', 'pattern', 'placeholder'))]},
            'text': {'inputs': [(ctk.CTkEntry, ('placeholder',))]}
        }

        inputs = ['Insert input', 'button', 'checkbox', 'color', 'date', 'datetime-local', 'email', 'hidden', 'month', 'number', 'week', 'password', 'radio', 'range', 'reset', 'search', 'time']
        inputs.extend(self.input_list_dialog.keys())
        self.input_list = tuple(sorted(inputs))

        self.add_widget(lambda parent: ctk.CTkOptionMenu(parent, values=self.input_list, command=self.html_input))

    def html_input(self, type_):
        if type_ == 'Insert input':
            return
        elif type_ in self.input_list_dialog:
            values = []
            for std_vals, vals_name in ((self.input_std_opts_vals, 'inputs'), (self.input_std_opts_vals_bools, 'booleans')):
                if vals_name in self.input_list_dialog[type_]:
                    val = std_vals + self.input_list_dialog[type_][vals_name]
                else:
                    val = std_vals
                values.append(val)
            inputs, booleans = values
            self.collect_values_dialog(inputs, booleans, 'input', opts=f'type="{type_}" ', title=f'Insert input "{type_}":')
        elif type_ in self.input_list:
            self.ctag_f('input', opts=f'type="{type_}" name="" id="" value=""', closing_tag=False)


class ColorsTab(HtmlToolBar):
    def tools(self):
        color_list = ["black", "white", "red", "green", "blue", "yellow", "orange", "purple", "pink", "gray", "brown", "cyan", "magenta", "gold", "silver", "maroon"]
        for color in color_list:
            self.add_widget(lambda parent, c=color: ctk.CTkButton(
                parent, text="", width=30, height=30,
                fg_color=c, hover_color=c,
                command=lambda col=c: self.editor.insert_text(col)
            ))

        # Зберігаємо іконку як атрибут об'єкта
        img = Image.open("./icons/color-chooser.png")
        self.color_img  = ctk.CTkImage(light_image=img, dark_image=img)
        self.add_widget(lambda parent: ctk.CTkButton(
            parent,
            image=self.color_img,
            text="",
            width=20,
            height=20,
            command=self.choose_color
        ))

    def choose_color(self):    
        pick_color = AskColor(master=self)  
        color = pick_color.get()
        if color:
            self.editor.insert_text(color)

class SpecsTab(HtmlToolBar):
    def tools(self):
        # створюємо фрейм для кнопок спецсимволів
        self.spec_chars = SpecialCharactersFrame(
            self, 
            header="", 
            cols=24  # кількість колонок кнопок
        )
        # передаємо callback – що робити при виборі символу
        self.spec_chars.def_chars(self.editor.insert_text)

        # додаємо цей фрейм у тулбар (HtmlToolBar)
        self.add_widget(lambda parent: self.spec_chars)
    

class StylesTab(HtmlToolBar):
    def tools(self):
        style_buttons = [
            (icon('color.png'), 'color', 'color:;'),
            (icon('background.png'), 'background', 'background-color:;'),
            (icon('font.png'), 'font', 'font-family:;'),
            (icon('size.png'), 'size', 'font-size:;'),
            (icon('align.png'), 'align', 'text-align:;')
        ]
        self.add_tool_buttons(*[
                                (ico, lbl, lambda css=css: self._insert_style_with_cursor(css))
                                for ico, lbl, css in style_buttons ])
    
    def _insert_style_with_cursor(self, css_template):
        """css_template — наприклад, 'color:;'"""
        text_widget = self.editor.edit_field
        insert_pos = text_widget.index("insert")
    
        full_text = f' style="{css_template}"'
        text_widget.insert(insert_pos, full_text)
    
        # Знаходимо позицію двокрапки в шаблоні
        colon_pos_in_css = css_template.find(':')
        if colon_pos_in_css != -1:
            # Позиція курсора: після ' style="' + все до ':' + 1 (сама ':')
            offset = len(' style="') + colon_pos_in_css + 1
            cursor_pos = text_widget.index(f"{insert_pos} + {offset} chars")
            text_widget.mark_set("insert", cursor_pos)
            text_widget.see("insert")

class HTML5Tags(HtmlToolBar):
    def tools(self):
        self.add_tool_buttons(
            (icon('aside.png'), 'aside', self.ctag('aside')),
            (icon('navigation.png'), 'nav', self.ctag('nav')),
            (icon('article.png'), 'article', self.ctag('article')),
            (icon('section.png'), 'section', self.ctag('section')),
            (icon('footer.png'), 'footer', self.ctag('footer'))
        )


# ================================
# ОСНОВНІ ВКЛАДКИ (Edit / Preview)
# ================================
class MainTabs(ctk.CTkTabview):
    def __init__(self, parent, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)
        self.edit_tab_name = localize('Edit')
        self.preview_tab_name =  localize('Preview')
        self.help_tab_name =  localize('Help')

        self.add(self.edit_tab_name)
        self.add(self.preview_tab_name)
        self.add(self.help_tab_name)

        # --- Редактор ---
        self.edit_html = EditHtml(self.tab(self.edit_tab_name))
        self.edit_html.pack(fill="both", expand=True)

        # --- Попередній перегляд ---
        self.html_view = WebPreview(self.tab(self.preview_tab_name))
        self.html_view.pack(fill="both", expand=True)

        # --- Довідка ---
        self.help_view = WebPreview(self.tab(self.help_tab_name))
        self.help_view.pack(fill="both", expand=True)

        # Завантажуємо help.html одразу
        try:
            with open("help.html", "r", encoding="utf-8") as f:
                help_code = f.read()
            self.help_view.preview(help_code)
        except FileNotFoundError:
            self.help_view.preview("<h1>Help file not found</h1>")

        self.configure(command=self.on_tab_change)

    def on_tab_change(self):
        if self.get() == self.preview_tab_name:
            self.html_view.preview(self.edit_html.get_contents())



# ================================
# РЕДАКТОР HTML
# ================================
class EditHtml(ctk.CTkFrame):
    """Main editing tools and edit display-widget."""
    def __init__(self, parent, *args, **kwargs):
        ctk.CTkFrame.__init__(self, parent, *args, **kwargs)

        self.tool_tabs = ctk.CTkTabview(self, height=80)
        self.tool_tabs.grid(row=0, column=0, columnspan=2, sticky='ew')
        
        tab_names = ['Main', 'Page', 'Text', 'Style', 'Table', 'List', 'Semantic', 'HTML5', 'Form', 'Color','SpecChar']
        for name in tab_names:
            self.tool_tabs.add(localize(name))
        
        # Створюємо панелі з посиланням на self (EditHtml)
        main_tools = StandardTools(self.tool_tabs.tab( localize('Main')), editor=self)
        page_struct_bar = PageStructureBar(self.tool_tabs.tab( localize('Page')), editor=self)
        font_bar = FontTools(self.tool_tabs.tab(localize('Text')), editor=self)
        styles_tab = StylesTab(self.tool_tabs.tab( localize('Style')), editor=self)
        table_bar = TableBar(self.tool_tabs.tab( localize('Table')), editor=self)
        list_bar = ListTab(self.tool_tabs.tab( localize('List')), editor=self)
        semantic_tags = SemanticTags(self.tool_tabs.tab( localize('Semantic')), editor=self)
        html5_tags = HTML5Tags(self.tool_tabs.tab( localize('HTML5')), editor=self)
        form_bar = FormTab(self.tool_tabs.tab( localize('Form')), editor=self)
        color_bar = ColorsTab(self.tool_tabs.tab( localize('Color')), editor=self)
        spec_bar = SpecsTab(self.tool_tabs.tab( localize('SpecChar')), editor=self)
        
        for bar in [main_tools, page_struct_bar, font_bar, styles_tab, table_bar,
                    list_bar, semantic_tags, html5_tags, form_bar, color_bar,spec_bar]:
            bar.pack(fill="x", padx=2, pady=2)     

        self.edit_field = HtmlText(self)
        self.line_numbers = LineNumbers(self, self.edit_field)
        self.line_numbers.grid(row=1, column=0, sticky="ns")       
        self.edit_field.grid(row=1, column=1, sticky="nsew")

        self.scroll_y = ctk.CTkScrollbar(self, orientation="vertical", command=self._on_scroll)
        self.edit_field.configure(yscrollcommand=self._on_textscroll)
        self.scroll_y.grid(row=1, column=2, sticky="ns")

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.wrapped = self.edit_field
        
        # Контекстне меню
        self.context_menu = tk.Menu(self.edit_field, tearoff=0)
        self.context_menu.add_command(label=" "+ localize("Undo"), accelerator="Ctrl+Z", command=self.edit_undo)
        self.context_menu.add_command(label=" "+ localize("Redo"), accelerator="Ctrl+Y", command=self.edit_redo)
        
        self.context_menu.add_separator()
        self.context_menu.add_command(label=" "+ localize("Cut"), accelerator="Ctrl+X", command=lambda: self.edit_field.event_generate("<<Cut>>"))
        self.context_menu.add_command(label=" "+ localize("Copy"), accelerator="Ctrl+C", command=lambda: self.edit_field.event_generate("<<Copy>>"))
        self.context_menu.add_command(label=" "+ localize("Paste"), accelerator="Ctrl+V", command=lambda: self.edit_field.event_generate("<<Paste>>"))
        self.context_menu.add_separator()
        self.context_menu.add_command(label=" "+ localize("Select All"), accelerator="Ctrl+A", command=self.edit_select_all)
        self.context_menu.add_command(label=" "+ localize("Find Text"), accelerator="Ctrl+F", command=lambda:self.show_find_dialog('find_text'))
        self.context_menu.add_command(label=" "+ localize("Replace Text"), accelerator="Ctrl+R", command=lambda:self.show_find_dialog('replace_text'))
        self.edit_field.bind("<Button-3>", self.show_context_menu)

        # Прив'язуємо ліву кнопку для закриття
        self.bind("<Button-1>", self._close_context_menu_on_click_outside, add="+")

        self._context_menu_open = False   

    __getattr__ = getattr_redirect

    def show_find_dialog(self,who):
        root = self.winfo_toplevel()
        if who=='find_text':
            if hasattr(root, 'find_text'):
                root.find_text()
        if who=='replace_text':
            if hasattr(root, 'replace_text'):
                root.replace_text()    
    def edit_select_all(self):
        try:
            self.edit_field.select_all()
        except tk.TclError:
            pass

    def edit_undo(self):
        try:
            self.edit_field.edit_undo()
        except tk.TclError:
            pass

    def edit_redo(self):
        try:
            self.edit_field.edit_redo()
        except tk.TclError:
            pass
    def show_context_menu(self, event):
        if self._context_menu_open:
            return
        try:
            self._context_menu_open = True
            self.context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.after(50, lambda: setattr(self, '_context_menu_open', False))

    def _close_context_menu_on_click_outside(self, event):
        if not self._context_menu_open:
            return

        # Отримуємо віджет, на який клікнули
        clicked_widget = event.widget

        # Якщо клік стався НЕ на текстовому полі — закриваємо меню
        if clicked_widget != self.edit_field:
            self.context_menu.unpost()
            self._context_menu_open = False
        # Якщо клік по edit_field — не закриваємо (користувач може вибрати команду)



    def _on_textscroll(self, *args):
        self.scroll_y.set(*args)
        self.line_numbers.redraw()

    def _on_scroll(self, *args):
        self.edit_field.yview(*args)
        self.line_numbers.redraw()

    def focus_set(self):
        self.edit_field.focus_set()

    def get_selection_indices(self):
        try:
            start_idx = self.edit_field.index('sel.first')
            end_idx = self.edit_field.index('sel.last')
        except tk.TclError:
            start_idx = end_idx = self.edit_field.index('insert')
        return start_idx, end_idx

    def get_line_indent(self, index):
        """Returns the leading whitespace (spaces/tabs) of the line at given index."""
        line_num = self.edit_field.index(index).split('.')[0]
        line_start = f"{line_num}.0"
        line_end = f"{line_num}.end"
        line_text = self.edit_field.get(line_start, line_end)
        indent = ""
        for char in line_text:
            if char in (' ', '\t'):
                indent += char
            else:
                break
        return indent

    def insert_tag(self, start_idx, end_idx, opening_tag,
                   start_txt='', end_txt='', closing_tag=False, opts=None):
        # Запам'ятовуємо початкову позицію курсора (де вставляється відкриваючий тег)
        cursor_pos = start_idx
    
        # Формуємо відкриваючий тег
        if opts:
            opening_tag += ' ' + opts.rstrip()
        opening_tag_str = '<' + opening_tag + '>' + start_txt
    
        # Вставляємо відкриваючий тег
        self.edit_field.insert(cursor_pos, opening_tag_str)
    
        if closing_tag:
            # Отримуємо відступ рядка, де був початковий курсор
            indent = self.get_line_indent(cursor_pos)
            closing_tag_str = end_txt + indent + '</' + opening_tag.split()[0] + '>'
    
            # Визначаємо позицію для закриваючого тега:
            # Після вставки відкриваючого тега, курсор "зсунувся" — тому оновлюємо end_idx
            new_end_idx = self.edit_field.index(f"{cursor_pos} + {len(opening_tag_str)} chars")
            self.edit_field.insert(new_end_idx, closing_tag_str)
    
            # Встановлюємо курсор **між тегами**
            cursor_target = new_end_idx
            self.edit_field.mark_set("insert", cursor_target)
            self.edit_field.see("insert")  # Прокручуємо до курсора, якщо потрібно

    def insert_doctype(self):
        dtype_dialog = InsertDoctypeDialog(self, title='doctype')
        if dtype_dialog.result:
            self.edit_field.insert('1.0', dtype_dialog.result)

    def table_creator(self):
        fields = ('rows', 'columns')
        table = CollectValues(self, 'Insert table:', inputs=[(lambda parent: ctk.CTkEntry(parent), fields)])
        if table.result:
            self.insert_table(*(int(table.result[v]) for v in fields))

    def insert_table(self, rows, cols):
        init_idx = self.edit_field.index('insert')
        self.edit_field.insert(init_idx, '</table>')
        for _ in range(rows):
            self.edit_field.insert(init_idx, '</tr>\n')
            self.edit_field.insert(init_idx, '<td></td> ' * cols)
            self.edit_field.insert(init_idx, '<tr>\n')
        self.edit_field.insert(init_idx, '<table id="" border=1>\n')

    def dialog_insert_tag(self, dialog_obj, opening_tag, closing_tag=False, title=localize('Insert html tag:'), opts=None, **kwargs):
        options = dialog_obj(self, title).result
        if not options:
            return
        html_opts = opts or ""
        for opt, val in options.items():
            if val:
                html_opts += f'{opt}="{val}" '
        start_idx, end_idx = self.get_selection_indices()
        self.insert_tag(start_idx=start_idx, end_idx=end_idx, opening_tag=opening_tag, closing_tag=closing_tag, opts=html_opts, **kwargs)

    def insert_startendtag(self, opening_tag, closing_tag, start_idx, end_idx):
        self.edit_field.insert(end_idx, closing_tag)
        self.edit_field.insert(start_idx, opening_tag)

    def insert_formatting_tag(self, opening_tag, closing_tag=False, opts=None):
        self.insert_tag(*self.get_selection_indices(), opening_tag=opening_tag, closing_tag=closing_tag, opts=opts)

    def insert_text(self, text):
        idx = self.edit_field.index('insert')
        self.edit_field.insert(idx, text)

    def get_contents(self) -> str:
        return self.edit_field.get('1.0', 'end-1c')

    
# ================================
# МЕНЮ
# ================================
class MenuBar(ctk.CTkFrame):
    def __init__(self, app):
        ctk.CTkFrame.__init__(self, app, fg_color='#1f2936', height=30)
        self.app = app

        self.file_menu_btn = ctk.CTkButton(self, text="File", width=60, height=25, fg_color='#1f2936', hover_color='#374151')
        self.edit_menu_btn = ctk.CTkButton(self, text="Edit", width=60, height=25, fg_color='#1f2936', hover_color='#374151')
        self.document_menu_btn = ctk.CTkButton(self, text="Document", width=80, height=25, fg_color='#1f2936', hover_color='#374151')
        self.help_menu_btn = ctk.CTkButton(self, text="Help", width=60, height=25, fg_color='#1f2936', hover_color='#374151')

        self.file_menu_btn.grid(row=0, column=0, padx=2)
        self.edit_menu_btn.grid(row=0, column=1, padx=2)
        self.document_menu_btn.grid(row=0, column=2, padx=2)
        self.help_menu_btn.grid(row=0, column=3, padx=2)

        self.file_menu_btn.configure(command=self.show_file_menu)
        self.edit_menu_btn.configure(command=self.show_edit_menu)
        self.document_menu_btn.configure(command=self.show_document_menu)
        self.help_menu_btn.configure(command=self.show_help_menu)

    def show_file_menu(self):
        menu = ctk.CTkToplevel(self)
        menu.title("File Menu")
        menu.geometry("200x150")
        menu.focus()
        buttons = [
            ("New window", self.app._new_instance),
            ("Open", self.app.open_document),
            ("Save", self.app.save_document),
            ("Save as", self.app.save_document_as),
            ("Exit", self.app.quit)
        ]
        for i, (text, command) in enumerate(buttons):
            ctk.CTkButton(menu, text=text, command=command).grid(row=i, column=0, sticky="ew", padx=10, pady=2)

    def show_edit_menu(self):
        menu = ctk.CTkToplevel(self)
        menu.title("Edit Menu")
        menu.geometry("200x200")
        menu.focus()
        buttons = [
            ("Undo", self.app.main_tabs.edit_html.edit_undo),
            ("Redo", self.app.main_tabs.edit_html.edit_redo),
            ("Select all", self.app.main_tabs.edit_html.select_all),
            ("Copy", get_ev_cb(self.app, "<<Copy>>")),
            ("Cut", get_ev_cb(self.app, "<<Cut>>")),
            ("Paste", get_ev_cb(self.app, "<<Paste>>"))
        ]
        for i, (text, command) in enumerate(buttons):
            ctk.CTkButton(menu, text=text, command=command).grid(row=i, column=0, sticky="ew", padx=10, pady=2)

    def show_document_menu(self):
        menu = ctk.CTkToplevel(self)
        menu.title("Document Menu")
        menu.geometry("200x100")
        menu.focus()
        buttons = [
            ("Find text", self.app.find_text),
            ("Replace text", self.app.replace_text),
            ("View in browser", self.app.view_in_browser)
        ]
        for i, (text, command) in enumerate(buttons):
            ctk.CTkButton(menu, text=text, command=command).grid(row=i, column=0, sticky="ew", padx=10, pady=2)

    def show_help_menu(self):
        menu = ctk.CTkToplevel(self)
        menu.title("Help Menu")
        menu.geometry("150x50")
        menu.focus()
        ctk.CTkButton(menu, text="About", command=lambda: None).grid(row=0, column=0, sticky="ew", padx=10, pady=10)
