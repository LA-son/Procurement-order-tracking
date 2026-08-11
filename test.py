import tkinter as tk
from tkinter import ttk
from tkinter import filedialog, messagebox
import tkinter.font as tkfont
from datetime import datetime, timedelta
import os
import sqlite3

import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure
import matplotlib.dates as mdates

COLUMNS = (
    "ID", "Ngày đặt", "Nhà CC", "Hàng hóa", "Phương thức VC", "T/g SX", "Ước ngày xong hàng", "Xuất xứ", "Cho khách", 
    "CO", "CQ", "Tên khai", "Tem NK", "BOL", "INV", "Ảnh", 
    "% thanh toán", "Trạng thái", "Ảnh thùng", "Shipping mark", "Số vận đơn"
)

CHECKBOX_COLUMNS = ["CO", "CQ", "Tên khai", "Tem NK", "BOL", "INV", "Ảnh", "Ảnh thùng", "Shipping mark"]
SHIPPING_METHODS = ["Air", "Sea", "Tiểu ngạch bộ", "Tiểu ngạch bay", "Chính ngạch bộ", "Khác..."]
DISABLED_FOR_TIEU_NGACH = ["CO", "Tên khai", "Tem NK", "BOL", "INV"]
DB_NAME = "procurement_data.db"

STATUS_MAP = {
    "Air": ["Chờ TT", "Đang sx", "Đang ra sân bay", "Đang bay", "Đang thông quan", "Đang vc về", "Hoàn thành"],
    "Sea": ["Chờ TT", "Đang sx", "Đang ra cảng", "Đang trên tàu", "Đang thông quan", "Đang vc về", "Hoàn thành"],
    "Tiểu ngạch bộ": ["Đang sx", "Đang ra biên", "Đang thông quan", "Đang vc về", "Hoàn thành"],
    "Tiểu ngạch bay": ["Đang sx", "Giao đầu TQ", "Đang bay", "Đang vc về", "Hoàn thành"],
    "Chính ngạch bộ": ["Đang sx", "Đang ra biên", "Đang thông quan", "Đang vc về", "Hoàn thành"],
    "Khác...": ["Chờ TT", "Đang sx", "Đang VC", "Hoàn thành"]
}

LOGICAL_STATUS_ORDER = [
    "Chờ TT", 
    "Đang sx", 
    "Đang ra sân bay", 
    "Đang ra cảng", 
    "Đang ra biên", 
    "Giao đầu TQ", 
    "Đang VC", 
    "Đang bay", 
    "Đang trên tàu", 
    "Đang thông quan", 
    "Đang vc về",
    "Hoàn thành"
]

METHOD_COLORS = {
    "Air": "#ff9999",             
    "Sea": "#66b2ff",             
    "Tiểu ngạch bộ": "#99ff99",   
    "Tiểu ngạch bay": "#ffcc99",  
    "Chính ngạch bộ": "#c2c2f0",  
    "Khác...": "#e0e0e0"          
}

HEADER_DISPLAY_NAMES = {
    "Xuất xứ": "Xx",
    "Phương thức VC": "PT VC",
    "Ước ngày xong hàng": "Dự kiến xong",
    "Shipping mark": "S.Mark",
    "% thanh toán": "% TT",
    "Số vận đơn": "Vận đơn",
    "Tên khai": "T.Khai",
    "Tem NK": "TemNK",
    "Ảnh thùng": "Ảnh T."
}

class ProcurementApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Procurement Order Tracker")
        
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        self.root.geometry(f"{screen_width}x{screen_height}")
        
        try:
            self.root.state('zoomed')
        except tk.TclError:
            pass

        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=1)

        self.top_frame = ttk.Frame(self.root, padding=10)
        self.top_frame.grid(row=0, column=0, sticky="ew")
        
        self.add_btn = ttk.Button(
            self.top_frame, 
            text="Thêm đơn hàng (Add Order)", 
            command=self.open_form_window
        )
        self.add_btn.pack(side="left")

        self.notebook = ttk.Notebook(self.root)
        self.notebook.grid(row=1, column=0, sticky="nsew")

        self.tab_active = ttk.Frame(self.notebook)
        self.tab_completed = ttk.Frame(self.notebook)
        self.tab_gantt = ttk.Frame(self.notebook, padding=5)

        self.notebook.add(self.tab_active, text="List đơn")
        self.notebook.add(self.tab_completed, text="Đơn đã xong")
        self.notebook.add(self.tab_gantt, text="Gantt Chart")
        
        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_changed)

        self.current_form_window = None
        self.form_vars = {}
        self.form_widgets = {}

        # ==========================================
        # TAB 1 & 2: DATA (TREEVIEWS)
        # ==========================================
        self.tree_active = self.create_treeview(self.tab_active)
        self.tree_completed = self.create_treeview(self.tab_completed)

        # ==========================================
        # TAB 3: MATPLOTLIB GANTT CHART
        # ==========================================
        self.fig = Figure(figsize=(10, 6), dpi=100)
        self.ax = self.fig.add_subplot(111)
        
        self.fig.subplots_adjust(left=0.01, right=0.95, top=0.9, bottom=0.1)

        self.canvas = FigureCanvasTkAgg(self.fig, master=self.tab_gantt)
        self.canvas_widget = self.canvas.get_tk_widget()
        self.canvas_widget.pack(fill=tk.BOTH, expand=True)

        self.toolbar = NavigationToolbar2Tk(self.canvas, self.tab_gantt)
        self.toolbar.update()
        self.canvas_widget.pack(fill=tk.BOTH, expand=True)
        
        self.cid_xlim = None
        self.cid_ylim = None

        self.setup_database()
        self.load_data()

    def create_treeview(self, parent_frame):
        parent_frame.columnconfigure(0, weight=1)
        parent_frame.rowconfigure(0, weight=1)

        tree = ttk.Treeview(parent_frame, columns=COLUMNS, show="headings")
        
        for col in COLUMNS:
            display_text = HEADER_DISPLAY_NAMES.get(col, col) 
            tree.heading(col, text=display_text, command=lambda c=col, t=tree: self.treeview_sort_column(t, c, False))
            
            if col in CHECKBOX_COLUMNS:
                tree.column(col, width=35, anchor="center", stretch=tk.NO) 
            elif col == "Xuất xứ":
                tree.column(col, width=40, anchor="center", stretch=tk.NO)
            elif col in ["ID", "Ngày đặt", "Ước ngày xong hàng"]:
                tree.column(col, width=80, anchor="center", stretch=tk.NO)
            elif col in ["% thanh toán", "T/g SX"]:
                tree.column(col, width=45, anchor="center", stretch=tk.NO)
            elif col == "Trạng thái":
                tree.column(col, width=120, anchor="center", stretch=tk.NO)
            else:
                tree.column(col, width=100, stretch=tk.NO)

        tree.grid(row=0, column=0, sticky="nsew")
        
        vsb = ttk.Scrollbar(parent_frame, orient="vertical", command=tree.yview)
        hsb = ttk.Scrollbar(parent_frame, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        tree.bind('<ButtonRelease-1>', self.on_single_click)
        tree.bind('<Double-1>', self.on_double_click)
        
        return tree

    # ---------------------------------------------------------
    # Sorting Function for Treeview
    # ---------------------------------------------------------
    def treeview_sort_column(self, tree, col, reverse):
        for c in COLUMNS:
            tree.heading(c, text=HEADER_DISPLAY_NAMES.get(c, c))

        indicator = " ▼" if reverse else " ▲"
        tree.heading(col, text=HEADER_DISPLAY_NAMES.get(col, col) + indicator)

        data_list = [(tree.set(k, col), k) for k in tree.get_children('')]

        def sort_key(item):
            val = item[0]
            if val == "" or val == "☐": return "\uffff" if not reverse else "" 

            if col in CHECKBOX_COLUMNS:
                # 3-State Sort Order (Using the new X character)
                order_map = {"☐": 0, "☒": 1, "☑": 2}
                return order_map.get(val, -1)
                
            elif col in ["Ngày đặt", "Ước ngày xong hàng"]:
                if "_" in val: return datetime.max if not reverse else datetime.min
                try:
                    return datetime.strptime(val, "%d/%m/%Y")
                except ValueError:
                    return datetime.max if not reverse else datetime.min
                    
            elif col in ["% thanh toán", "T/g SX"]:
                try:
                    return float(val)
                except ValueError:
                    return float('inf') if not reverse else -float('inf')
                    
            elif col == "Trạng thái":
                clean_status = val.replace("◀", "").replace("▶", "").strip()
                if clean_status in LOGICAL_STATUS_ORDER:
                    return LOGICAL_STATUS_ORDER.index(clean_status)
                else:
                    return 999 if not reverse else -1 
            else:
                return str(val).lower()

        data_list.sort(key=sort_key, reverse=reverse)

        for index, (val, k) in enumerate(data_list):
            tree.move(k, '', index)

        tree.heading(col, command=lambda: self.treeview_sort_column(tree, col, not reverse))

    def on_tab_changed(self, event):
        if self.current_form_window and self.current_form_window.winfo_exists():
            # Cleanly unbind mousewheel if closing abruptly via tab switch
            self.current_form_window.unbind_all("<MouseWheel>")
            self.current_form_window.destroy()

        selected_tab = event.widget.select()
        tab_text = event.widget.tab(selected_tab, "text")
        if tab_text == "Gantt Chart":
            self.draw_gantt_chart()

    def enforce_bounds(self, ax):
        if getattr(ax, '_enforcing_bounds', False): return
        ax._enforcing_bounds = True
        
        x0, x1 = ax.get_xlim()
        y0, y1 = ax.get_ylim() 
        
        dx = x1 - x0
        max_dx = self.max_x - self.min_x
        if dx > max_dx:
            x0, x1 = self.min_x, self.max_x
        else:
            if x0 < self.min_x:
                x0 = self.min_x
                x1 = x0 + dx
            elif x1 > self.max_x:
                x1 = self.max_x
                x0 = x1 - dx
                
        dy = y0 - y1
        max_dy = self.min_y - self.max_y
        if dy > max_dy:
            y0, y1 = self.min_y, self.max_y
        else:
            if y1 < self.max_y:
                y1 = self.max_y
                y0 = y1 + dy
            elif y0 > self.min_y:
                y0 = self.min_y
                y1 = y0 - dy
                
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
        ax._enforcing_bounds = False

    def draw_gantt_chart(self):
        self.ax.clear()
        
        if self.cid_xlim: self.fig.canvas.mpl_disconnect(self.cid_xlim)
        if self.cid_ylim: self.fig.canvas.mpl_disconnect(self.cid_ylim)
        
        orders = []
        date_format = "%d/%m/%Y"
        
        for item_id in self.tree_active.get_children():
            vals = self.tree_active.item(item_id, "values")
            date_str = vals[COLUMNS.index("Ngày đặt")]
            tgsx_str = vals[COLUMNS.index("T/g SX")]
            est_date_str = vals[COLUMNS.index("Ước ngày xong hàng")]
            method_str = vals[COLUMNS.index("Phương thức VC")]
            status_str = self.get_clean_db_values(vals)[COLUMNS.index("Trạng thái")]
            
            name_str = vals[COLUMNS.index('Nhà CC')] 
            hanghoa_str = vals[COLUMNS.index('Hàng hóa')]
            
            if status_str == "Hoàn thành":
                continue
            
            if "_" not in date_str and tgsx_str.isdigit():
                try:
                    start_date = datetime.strptime(date_str, date_format)
                    duration = int(tgsx_str)
                    
                    try:
                        est_date = datetime.strptime(est_date_str, date_format)
                    except ValueError:
                        est_date = start_date + timedelta(days=duration)
                    
                    if duration > 0:
                        orders.append({
                            "name": name_str,
                            "hanghoa": hanghoa_str,
                            "method": method_str,
                            "start": start_date,
                            "duration": duration,
                            "status": status_str,
                            "est_date": est_date
                        })
                except ValueError:
                    pass
        
        if not orders:
            self.ax.text(0.5, 0.5, 'Không có đơn hàng nào đang hoạt động hợp lệ.', 
                         horizontalalignment='center', verticalalignment='center', 
                         transform=self.ax.transAxes, fontsize=14)
            self.canvas.draw()
            return

        orders.sort(key=lambda x: x["est_date"])

        starts = [mdates.date2num(o["start"]) for o in orders]
        durations = [o["duration"] for o in orders]
        y_positions = range(len(orders))
        
        colors = [METHOD_COLORS.get(o["method"], "#4a90e2") for o in orders]

        self.ax.barh(y_positions, durations, left=starts, color=colors, height=50/55, align='center', edgecolor='black', linewidth=0.5)

        self.ax.invert_yaxis()
        self.ax.set_yticks([])
        
        today_num = mdates.date2num(datetime.now())

        for i, o in enumerate(orders):
            start = mdates.date2num(o["start"])
            dur = o["duration"]
            combined_text = f"{o['name']} - {o['hanghoa']} - {o['method']} - {o['status']}"
            bar_end = start + dur
            
            if start < (today_num - 1) and bar_end > today_num:
                text_x = today_num - 0.5 
            else:
                text_x = start + 0.2 
            
            self.ax.text(text_x, i, combined_text, va='center', ha='left', fontsize=10, fontweight='bold', color='black')

        self.ax.xaxis_date()
        self.ax.xaxis.set_major_locator(mdates.DayLocator(interval=1))
        self.ax.xaxis.set_major_formatter(mdates.DateFormatter('%d/%m'))
        self.fig.autofmt_xdate(rotation=45)
        self.ax.format_coord = lambda x, y: ""

        oldest_date = min(starts)
        furthest_date = max([s + d for s, d in zip(starts, durations)])
        
        self.min_x = min(oldest_date, today_num) - 2
        self.max_x = max(furthest_date, today_num + 30) + 5
        self.min_y = len(orders) - 0.5
        self.max_y = -0.5
        
        self.cid_xlim = self.ax.callbacks.connect('xlim_changed', self.enforce_bounds)
        self.cid_ylim = self.ax.callbacks.connect('ylim_changed', self.enforce_bounds)

        right_lim = min(self.max_x, today_num + 30) 
        self.ax.set_xlim(left=today_num - 1, right=right_lim) 

        self.ax.set_xlabel('Timeline (Từng ngày)')
        self.ax.set_title('Biểu đồ Gantt Tiến độ Đơn hàng (Đang Hoạt Động)')
        self.ax.grid(True, axis='x', linestyle='-', alpha=0.3)

        self.canvas.draw()

    # ---------------------------------------------------------
    # App Logic 
    # ---------------------------------------------------------
    def format_status_for_display(self, raw_status, method):
        statuses = STATUS_MAP.get(method, STATUS_MAP["Khác..."])
        if raw_status not in statuses:
            raw_status = statuses[0]
            
        idx = statuses.index(raw_status)
        left_arrow = "◀ " if idx > 0 else "  "
        right_arrow = " ▶" if idx < len(statuses) - 1 else "  "
        return f"{left_arrow}{raw_status}{right_arrow}"

    def get_clean_db_values(self, treeview_values):
        clean_vals = list(treeview_values)
        status_idx = COLUMNS.index("Trạng thái")
        clean_vals[status_idx] = clean_vals[status_idx].replace("◀", "").replace("▶", "").strip()
        return clean_vals

    def setup_database(self):
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cols_def = []
        for col in COLUMNS:
            if col == "ID":
                cols_def.append(f'"{col}" TEXT PRIMARY KEY')
            else:
                cols_def.append(f'"{col}" TEXT')
        create_table_sql = f"CREATE TABLE IF NOT EXISTS orders ({', '.join(cols_def)})"
        cursor.execute(create_table_sql)
        conn.commit()
        conn.close()

    def load_data(self):
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM orders")
        rows = cursor.fetchall()
        
        for item in self.tree_active.get_children(): self.tree_active.delete(item)
        for item in self.tree_completed.get_children(): self.tree_completed.delete(item)
            
        method_idx = COLUMNS.index("Phương thức VC")
        status_idx = COLUMNS.index("Trạng thái")
        
        for row in rows:
            row_list = list(row)
            method = row_list[method_idx]
            clean_status = row_list[status_idx]
            
            # Migrate old dash character to new X character if needed
            for j, c in enumerate(COLUMNS):
                if c in CHECKBOX_COLUMNS:
                    if row_list[j] not in ["☐", "☒", "☑"]:
                        row_list[j] = "☑" if row_list[j] in ["True", "☑", "1"] else "☐"

            row_list[status_idx] = self.format_status_for_display(clean_status, method)
            
            if clean_status == "Hoàn thành":
                self.tree_completed.insert("", tk.END, values=row_list)
            else:
                self.tree_active.insert("", tk.END, values=row_list)
        conn.close()
        
        self.treeview_sort_column(self.tree_active, "Trạng thái", False)
        self.treeview_sort_column(self.tree_completed, "Trạng thái", False)

    def db_insert(self, clean_row_values):
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        placeholders = ", ".join(["?"] * len(COLUMNS))
        insert_sql = f"INSERT INTO orders VALUES ({placeholders})"
        cursor.execute(insert_sql, clean_row_values)
        conn.commit()
        conn.close()

    def db_update(self, db_id, clean_row_values):
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        set_clauses = ", ".join([f'"{col}" = ?' for col in COLUMNS])
        update_sql = f"UPDATE orders SET {set_clauses} WHERE \"ID\" = ?"
        params = list(clean_row_values) + [db_id]
        cursor.execute(update_sql, params)
        conn.commit()
        conn.close()

    def is_tieu_ngach(self, method_value):
        return method_value in ["Tiểu ngạch bộ", "Tiểu ngạch bay"]

    def on_single_click(self, event):
        tree = event.widget
        region = tree.identify_region(event.x, event.y)
        if region != "cell":
            return
            
        row_id = tree.identify_row(event.y)
        col_id = tree.identify_column(event.x)
        
        if not row_id or not col_id:
            return
            
        col_index = int(col_id.replace('#', '')) - 1
        col_name = COLUMNS[col_index]
        
        current_values = list(tree.item(row_id, "values"))
        
        method_index = COLUMNS.index("Phương thức VC")
        current_method = current_values[method_index]
        if col_name in DISABLED_FOR_TIEU_NGACH and self.is_tieu_ngach(current_method):
            return 
        
        if col_name in CHECKBOX_COLUMNS:
            if tree == self.tree_completed:
                return

            # Cycle through the new 3 states (Empty -> X -> Checked)
            current_val = current_values[col_index]
            if current_val == "☐":
                new_val = "☒"
            elif current_val == "☒":
                new_val = "☑"
            else:
                new_val = "☐"
            
            current_values[col_index] = new_val
            
            tree.item(row_id, values=current_values)
            db_values = self.get_clean_db_values(current_values)
            self.db_update(db_values[0], db_values)
            
        elif col_name == "Trạng thái":
            bbox = tree.bbox(row_id, col_id)
            if bbox:
                rel_x = event.x - bbox[0]
                cell_width = bbox[2]
                
                clean_vals = self.get_clean_db_values(current_values)
                raw_status = clean_vals[col_index]
                method = clean_vals[method_index]
                
                statuses = STATUS_MAP.get(method, STATUS_MAP["Khác..."])
                if raw_status not in statuses:
                    raw_status = statuses[0]
                idx = statuses.index(raw_status)
                
                if rel_x < cell_width / 2:
                    new_idx = max(0, idx - 1)
                else:
                    new_idx = min(len(statuses) - 1, idx + 1)
                    
                if new_idx != idx:
                    new_status = statuses[new_idx]
                    current_values[col_index] = self.format_status_for_display(new_status, method)
                    
                    if (raw_status == "Hoàn thành" and new_status != "Hoàn thành") or \
                       (raw_status != "Hoàn thành" and new_status == "Hoàn thành"):
                        
                        tree.delete(row_id)
                        if new_status == "Hoàn thành":
                            self.tree_completed.insert("", tk.END, values=current_values)
                        else:
                            self.tree_active.insert("", tk.END, values=current_values)
                    else:
                        tree.item(row_id, values=current_values)
                    
                    db_values = self.get_clean_db_values(current_values)
                    self.db_update(db_values[0], db_values)

    def on_double_click(self, event):
        tree = event.widget
        region = tree.identify_region(event.x, event.y)
        if region != "cell":
            return

        row_id = tree.identify_row(event.y)
        col_id = tree.identify_column(event.x)
        
        if not row_id or not col_id:
            return

        col_index = int(col_id.replace('#', '')) - 1
        col_name = COLUMNS[col_index]
        
        # Disabled opening file explorer on checkboxes
        if col_name in CHECKBOX_COLUMNS:
            return
            
        if col_name == "Trạng thái":
            return

        self.open_form_window(item_id=row_id, source_tree=tree)

    def toggle_form_cb(self, col_name):
        """Helper to cycle checkbox state and colors in the form"""
        v = self.form_vars[col_name]
        w = self.form_widgets[col_name]
        c = v.get()
        
        if c == "☐": 
            v.set("☒")
            w.config(fg="red")
        elif c == "☒": 
            v.set("☑")
            w.config(fg="black")
        else: 
            v.set("☐")
            w.config(fg="red")

    def update_field_states(self, *args):
        current_method = self.form_vars["Phương thức VC"].get()
        should_disable = self.is_tieu_ngach(current_method)
        new_state = "disabled" if should_disable else "normal"
        
        for col in DISABLED_FOR_TIEU_NGACH:
            if col in self.form_widgets:
                if col in CHECKBOX_COLUMNS:
                    if should_disable:
                        self.form_vars[col].set("☐")
                        self.form_widgets[col].unbind("<Button-1>")
                        self.form_widgets[col].config(fg="#a0a0a0", cursor="arrow") # Grey out when disabled
                    else:
                        self.form_widgets[col].bind("<Button-1>", lambda e, c=col: self.toggle_form_cb(c))
                        color = "red" if self.form_vars[col].get() in ["☐", "☒"] else "black"
                        self.form_widgets[col].config(fg=color, cursor="hand2")
                else:
                    self.form_widgets[col].configure(state=new_state)
                    if should_disable:
                        self.form_vars[col].set("")
                        
        # Ensure non-disabled checkboxes are appropriately colored and bound
        for col in CHECKBOX_COLUMNS:
            if col not in DISABLED_FOR_TIEU_NGACH or not should_disable:
                if col in self.form_widgets:
                    self.form_widgets[col].bind("<Button-1>", lambda e, c=col: self.toggle_form_cb(c))
                    color = "red" if self.form_vars[col].get() in ["☐", "☒"] else "black"
                    self.form_widgets[col].config(fg=color, cursor="hand2")
                        
        if "Trạng thái" in self.form_vars:
            current_status = self.form_vars["Trạng thái"].get()
            valid_statuses = STATUS_MAP.get(current_method, STATUS_MAP["Khác..."])
            if current_status not in valid_statuses:
                self.form_vars["Trạng thái"].set(valid_statuses[0])

        if current_method and current_method not in ["Air", "Sea", "Khác..."]:
            if "Xuất xứ" in self.form_vars:
                self.form_vars["Xuất xứ"].set("TQ")

    def handle_date_keypress(self, event, entry_widget, var):
        keysym = event.keysym
        char = event.char
        
        if keysym in ('Left', 'Right', 'Up', 'Down', 'Tab'):
            return
            
        entry_widget.selection_clear()
        cursor_pos = entry_widget.index(tk.INSERT)
        current_text = var.get()

        if keysym == 'BackSpace':
            if cursor_pos > 0:
                new_pos = cursor_pos - 1
                if new_pos in (2, 5):
                    new_pos -= 1
                new_text = current_text[:new_pos] + '_' + current_text[new_pos+1:]
                var.set(new_text)
                entry_widget.icursor(new_pos)
            return "break"

        elif keysym == 'Delete':
            if cursor_pos < 10 and cursor_pos not in (2, 5):
                new_text = current_text[:cursor_pos] + '_' + current_text[cursor_pos+1:]
                var.set(new_text)
            return "break"

        elif char.isdigit():
            if cursor_pos in (2, 5):
                cursor_pos += 1
                entry_widget.icursor(cursor_pos)
                
            if cursor_pos < 10:
                new_text = current_text[:cursor_pos] + char + current_text[cursor_pos+1:]
                var.set(new_text)
                
                new_pos = cursor_pos + 1
                if new_pos in (2, 5):
                    new_pos += 1
                entry_widget.icursor(new_pos)
            return "break"
        else:
            if char: 
                return "break"

    def calculate_estimated_date(self, *args):
        if "Ngày đặt" not in self.form_vars or "T/g SX" not in self.form_vars or "Ước ngày xong hàng" not in self.form_vars:
            return
        date_val = self.form_vars["Ngày đặt"].get()
        tgsx_val = self.form_vars["T/g SX"].get().strip()
        try:
            start_date = datetime.strptime(date_val, "%d/%m/%Y")
            days_to_add = int(tgsx_val)
            est_date = start_date + timedelta(days=days_to_add)
            self.form_vars["Ước ngày xong hàng"].set(est_date.strftime("%d/%m/%Y"))
        except ValueError:
            self.form_vars["Ước ngày xong hàng"].set("")

    def open_form_window(self, item_id=None, source_tree=None):
        if self.current_form_window and self.current_form_window.winfo_exists():
            self.current_form_window.unbind_all("<MouseWheel>")
            self.current_form_window.destroy()

        form_win = tk.Toplevel(self.root)
        self.current_form_window = form_win

        # Function to ensure mouse wheel bindings are safely cleared on close
        def clean_close():
            form_win.unbind_all("<MouseWheel>")
            form_win.destroy()
        
        form_win.protocol("WM_DELETE_WINDOW", clean_close)

        is_editing = item_id is not None
        if is_editing:
            form_win.title("Sửa thông tin đơn hàng (Edit Order)")
            current_values = self.get_clean_db_values(source_tree.item(item_id, "values"))
        else:
            form_win.title("Nhập thông tin đơn hàng (New Order)")
            
        form_win.geometry("500x600") # Reduced height because it's now scrollable!
        
        # Configure grid to hold scrollable area at top, fixed buttons at bottom
        form_win.rowconfigure(0, weight=1)
        form_win.columnconfigure(0, weight=1)

        # -------------------------------------------------------------
        # SCROLLABLE INPUT AREA
        # -------------------------------------------------------------
        canvas = tk.Canvas(form_win, highlightthickness=0)
        scrollbar = ttk.Scrollbar(form_win, orient="vertical", command=canvas.yview)
        
        scrollable_frame = ttk.Frame(canvas)
        scrollable_frame.columnconfigure(1, weight=1)
        
        canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas_window = canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        
        scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(canvas_window, width=e.width))

        # Enable mouse scrollwheel
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        form_win.bind_all("<MouseWheel>", _on_mousewheel)

        self.form_vars.clear()
        self.form_widgets.clear()

        # Build Fields INSIDE scrollable_frame
        for i, col in enumerate(COLUMNS):
            label_text = col + " (*):" if col in ["Ngày đặt", "Nhà CC", "Hàng hóa", "Phương thức VC", "T/g SX"] else col + ":"
            ttk.Label(scrollable_frame, text=label_text).grid(row=i, column=0, padx=15, pady=4, sticky="w")
            
            if col == "ID":
                var = tk.StringVar()
                if is_editing:
                    var.set(current_values[i])
                else:
                    new_id = datetime.now().strftime("%Y%m%d-%H%M")
                    var.set(new_id)
                ent = ttk.Entry(scrollable_frame, textvariable=var, state="readonly")
                ent.grid(row=i, column=1, padx=15, pady=4, sticky="ew")
                self.form_vars[col] = var
                self.form_widgets[col] = ent
                
            elif col in CHECKBOX_COLUMNS:
                var = tk.StringVar()
                if is_editing:
                    current_val = current_values[i]
                    if current_val not in ["☐", "☒", "☑"]:
                        current_val = "☑" if current_val in ["True", "☑", "1"] else "☐"
                else:
                    current_val = "☐"
                var.set(current_val)
                
                # Checkbox label with styling logic handled in update_field_states
                cb_label = tk.Label(scrollable_frame, textvariable=var, font=("Helvetica", 16), cursor="hand2")
                cb_label.grid(row=i, column=1, padx=15, pady=4, sticky="w")
                
                self.form_vars[col] = var
                self.form_widgets[col] = cb_label
                
            elif col == "Phương thức VC":
                var = tk.StringVar()
                if is_editing:
                    var.set(current_values[i])
                combo = ttk.Combobox(scrollable_frame, textvariable=var, values=SHIPPING_METHODS)
                combo.grid(row=i, column=1, padx=15, pady=4, sticky="ew")
                self.form_vars[col] = var
                self.form_widgets[col] = combo
                var.trace_add("write", self.update_field_states)
                
            elif col == "Trạng thái":
                var = tk.StringVar()
                method_idx = COLUMNS.index("Phương thức VC")
                current_method = current_values[method_idx] if is_editing else SHIPPING_METHODS[0]
                valid_statuses = STATUS_MAP.get(current_method, STATUS_MAP["Khác..."])
                
                if is_editing and current_values[i] in valid_statuses:
                    var.set(current_values[i])
                else:
                    var.set(valid_statuses[0])

                def cycle_status(direction, v=var):
                    current = v.get()
                    cmethod = self.form_vars["Phương thức VC"].get()
                    statuses = STATUS_MAP.get(cmethod, STATUS_MAP["Khác..."])
                    idx = statuses.index(current) if current in statuses else 0
                    new_idx = idx + direction
                    if 0 <= new_idx < len(statuses):
                        v.set(statuses[new_idx])

                status_frame = ttk.Frame(scrollable_frame)
                status_frame.grid(row=i, column=1, padx=15, pady=4, sticky="ew")
                status_frame.columnconfigure(1, weight=1)

                btn_left = ttk.Button(status_frame, text="◀", width=3, command=lambda: cycle_status(-1))
                btn_left.grid(row=0, column=0)
                status_ent = ttk.Entry(status_frame, textvariable=var, state="readonly", justify="center")
                status_ent.grid(row=0, column=1, padx=5, sticky="ew")
                btn_right = ttk.Button(status_frame, text="▶", width=3, command=lambda: cycle_status(1))
                btn_right.grid(row=0, column=2)

                self.form_vars[col] = var
                self.form_widgets[col] = status_frame

            elif col == "Ước ngày xong hàng":
                var = tk.StringVar()
                if is_editing:
                    var.set(current_values[i] if current_values[i] else "")
                ent = ttk.Entry(scrollable_frame, textvariable=var, state="readonly")
                ent.grid(row=i, column=1, padx=15, pady=4, sticky="ew")
                self.form_vars[col] = var
                self.form_widgets[col] = ent
                
            else:
                var = tk.StringVar()
                if is_editing:
                    if current_values[i] not in ("☑", "☐"):
                        var.set(current_values[i] if current_values[i] else "")
                    else:
                        var.set("")
                ent = ttk.Entry(scrollable_frame, textvariable=var)
                ent.grid(row=i, column=1, padx=15, pady=4, sticky="ew")
                self.form_vars[col] = var
                self.form_widgets[col] = ent

                if col == "Ngày đặt":
                    if not is_editing or var.get() == "":
                        var.set("__/__/____")
                    ent.bind('<Key>', lambda e, v=var, w=ent: self.handle_date_keypress(e, w, v))
                    ent.bind('<Control-v>', lambda e: "break")
                    var.trace_add("write", self.calculate_estimated_date)
                    
                if col == "T/g SX":
                    var.trace_add("write", self.calculate_estimated_date)

        self.update_field_states()
        self.calculate_estimated_date()

        # -------------------------------------------------------------
        # FIXED BUTTON AREA (Pinned to the bottom of form_win)
        # -------------------------------------------------------------
        btn_frame = ttk.Frame(form_win)
        btn_frame.grid(row=1, column=0, columnspan=2, pady=10)

        submit_btn = ttk.Button(
            btn_frame, 
            text="Lưu thay đổi" if is_editing else "Tạo mới (Submit)", 
            command=lambda: self.save_data(form_win, item_id, source_tree)
        )
        submit_btn.pack(side="left", padx=5)

        if is_editing:
            delete_btn = ttk.Button(
                btn_frame, 
                text="Xóa đơn hàng", 
                command=lambda: self.delete_data(form_win, item_id, source_tree)
            )
            delete_btn.pack(side="left", padx=5)

    def delete_data(self, window, item_id, source_tree):
        confirm = messagebox.askyesno("Xác nhận xóa", "Bạn có chắc chắn muốn xóa đơn hàng này?\nHành động này không thể hoàn tác.", parent=window)
        if confirm:
            db_id = source_tree.item(item_id, "values")[0]
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            cursor.execute('DELETE FROM orders WHERE "ID" = ?', (db_id,))
            conn.commit()
            conn.close()
            source_tree.delete(item_id)
            
            # Clean close
            window.unbind_all("<MouseWheel>")
            window.destroy()
            
            if self.notebook.tab(self.notebook.select(), "text") == "Gantt Chart":
                self.draw_gantt_chart()

    def save_data(self, window, item_id, source_tree):
        required_text_fields = ["Nhà CC", "Hàng hóa", "Phương thức VC"]
        for req in required_text_fields:
            if not self.form_vars[req].get().strip():
                messagebox.showerror("Lỗi", f"Vui lòng nhập thông tin: {req}", parent=window)
                return

        tgsx_val = self.form_vars["T/g SX"].get().strip()
        if not tgsx_val:
            messagebox.showerror("Lỗi", "Vui lòng nhập thông tin: T/g SX", parent=window)
            return
            
        try:
            int(tgsx_val)
        except ValueError:
            messagebox.showerror("Lỗi", "Cột 'T/g SX' (Thời gian sản xuất) phải là một số (số ngày).", parent=window)
            return

        date_val = self.form_vars["Ngày đặt"].get()
        if date_val == "__/__/____":
            messagebox.showerror("Lỗi", "Vui lòng nhập Ngày đặt.", parent=window)
            return
            
        if "_" in date_val:
            messagebox.showerror("Lỗi", "Vui lòng nhập đầy đủ Ngày đặt (DD/MM/YYYY).", parent=window)
            return

        try:
            datetime.strptime(date_val, "%d/%m/%Y")
        except ValueError:
            messagebox.showerror("Lỗi định dạng ngày", "Ngày không có thực.\nVui lòng nhập đúng định dạng: DD/MM/YYYY", parent=window)
            return 

        clean_row_values = []
        tree_display_values = []
        method_val = self.form_vars["Phương thức VC"].get()
        
        for col in COLUMNS:
            val = self.form_vars[col].get()
            if col in CHECKBOX_COLUMNS:
                clean_row_values.append(val)
                tree_display_values.append(val)
            elif col == "Trạng thái":
                clean_row_values.append(val)
                tree_display_values.append(self.format_status_for_display(val, method_val))
            else:
                clean_row_values.append(val)
                tree_display_values.append(val)
        
        new_status = clean_row_values[COLUMNS.index("Trạng thái")]
        target_tree = self.tree_completed if new_status == "Hoàn thành" else self.tree_active

        if item_id:
            if source_tree == target_tree:
                source_tree.item(item_id, values=tree_display_values)
            else:
                source_tree.delete(item_id)
                target_tree.insert("", tk.END, values=tree_display_values)
                
            db_id = clean_row_values[0]
            self.db_update(db_id, clean_row_values)
        else:
            target_tree.insert("", tk.END, values=tree_display_values)
            self.db_insert(clean_row_values)
        
        # Clean close
        window.unbind_all("<MouseWheel>")
        window.destroy()
        
        if self.notebook.tab(self.notebook.select(), "text") == "Gantt Chart":
            self.draw_gantt_chart()

def main():
    root = tk.Tk()
    
    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")
        
    style.map('TEntry', fieldbackground=[('disabled', '#e0e0e0'), ('readonly', '#f0f0f0')])
    style.map('TCombobox', fieldbackground=[('disabled', '#e0e0e0')])
    style.configure('TNotebook', tabposition='sw')
        
    app = ProcurementApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()