# main.py
import tkinter as tk
from tkinter import ttk
from datetime import datetime

from config import *
import database as db
from gantt_chart import GanttChartManager
from notifications import NotificationManager
from ui_form import OrderFormWindow

class ProcurementApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Procurement Order Tracker")
        
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        self.root.geometry(f"{screen_width}x{screen_height}")
        
        try: self.root.state('zoomed')
        except tk.TclError: pass

        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=1)

        # 1. Setup UI Layout
        self.top_frame = ttk.Frame(self.root, padding=10)
        self.top_frame.grid(row=0, column=0, sticky="ew")
        
        self.add_btn = ttk.Button(self.top_frame, text="Thêm đơn hàng (Add Order)", command=self.open_form_window)
        self.add_btn.pack(side="left", padx=(0, 5))

        self.notebook = ttk.Notebook(self.root)
        self.notebook.grid(row=1, column=0, sticky="nsew")

        self.tab_active = ttk.Frame(self.notebook)
        self.tab_completed = ttk.Frame(self.notebook)
        self.tab_gantt = ttk.Frame(self.notebook, padding=5)

        self.notebook.add(self.tab_active, text="List đơn")
        self.notebook.add(self.tab_completed, text="Đơn đã xong")
        self.notebook.add(self.tab_gantt, text="Gantt Chart")
        
        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_changed)

        self.active_form_window = None

        # 2. Setup Data Sources
        self.tree_active = self.create_treeview(self.tab_active)
        self.tree_completed = self.create_treeview(self.tab_completed)

        db.setup_database()
        self.load_data()

        # 3. Initialize External Managers
        self.gantt = GanttChartManager(self.tab_gantt)
        self.notifications = NotificationManager(self.root, self.tree_active)

        self.test_notif_btn = ttk.Button(self.top_frame, text="Test Notification", command=self.notifications.open_test_notif_dialog)
        self.test_notif_btn.pack(side="left")

    def create_treeview(self, parent_frame):
        parent_frame.columnconfigure(0, weight=1)
        parent_frame.rowconfigure(0, weight=1)

        tree = ttk.Treeview(parent_frame, columns=COLUMNS, show="headings")
        
        for col in COLUMNS:
            display_text = HEADER_DISPLAY_NAMES.get(col, col) 
            tree.heading(col, text=display_text, command=lambda c=col, t=tree: self.treeview_sort_column(t, c, False))
            
            if col in CHECKBOX_COLUMNS: tree.column(col, width=35, anchor="center", stretch=tk.NO) 
            elif col == "Xuất xứ": tree.column(col, width=40, anchor="center", stretch=tk.NO)
            elif col in ["ID", "Ngày đặt", "Ước ngày xong hàng"]: tree.column(col, width=80, anchor="center", stretch=tk.NO)
            elif col in ["% thanh toán", "T/g SX"]: tree.column(col, width=45, anchor="center", stretch=tk.NO)
            elif col == "Trạng thái": tree.column(col, width=120, anchor="center", stretch=tk.NO)
            else: tree.column(col, width=100, stretch=tk.NO)

        tree.grid(row=0, column=0, sticky="nsew")
        
        vsb = ttk.Scrollbar(parent_frame, orient="vertical", command=tree.yview)
        hsb = ttk.Scrollbar(parent_frame, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        tree.bind('<ButtonRelease-1>', self.on_single_click)
        tree.bind('<Double-1>', self.on_double_click)
        
        return tree

    def load_data(self):
        rows = db.get_all_orders()
        for item in self.tree_active.get_children(): self.tree_active.delete(item)
        for item in self.tree_completed.get_children(): self.tree_completed.delete(item)
            
        method_idx = COLUMNS.index("Phương thức VC")
        status_idx = COLUMNS.index("Trạng thái")
        
        for row in rows:
            row_list = list(row)
            method = row_list[method_idx]
            clean_status = row_list[status_idx]
            
            for j, c in enumerate(COLUMNS):
                if c in CHECKBOX_COLUMNS:
                    if row_list[j] not in ["☐", "☒", "☑"]:
                        row_list[j] = "☑" if row_list[j] in ["True", "☑", "1"] else "☐"

            row_list[status_idx] = format_status_for_display(clean_status, method)
            
            if clean_status == "Hoàn thành": self.tree_completed.insert("", tk.END, values=row_list)
            else: self.tree_active.insert("", tk.END, values=row_list)
        
        self.treeview_sort_column(self.tree_active, "Trạng thái", False)
        self.treeview_sort_column(self.tree_completed, "Trạng thái", False)

    def treeview_sort_column(self, tree, col, reverse):
        for c in COLUMNS: tree.heading(c, text=HEADER_DISPLAY_NAMES.get(c, c))
        indicator = " ▼" if reverse else " ▲"
        tree.heading(col, text=HEADER_DISPLAY_NAMES.get(col, col) + indicator)
        data_list = [(tree.set(k, col), k) for k in tree.get_children('')]

        def sort_key(item):
            val = item[0]
            if val == "" or val == "☐": return "\uffff" if not reverse else "" 

            if col in CHECKBOX_COLUMNS:
                return {"☐": 0, "☒": 1, "☑": 2}.get(val, -1)
            elif col in ["Ngày đặt", "Ước ngày xong hàng"]:
                if "_" in val: return datetime.max if not reverse else datetime.min
                try: return datetime.strptime(val, "%d/%m/%Y")
                except ValueError: return datetime.max if not reverse else datetime.min
            elif col in ["% thanh toán", "T/g SX"]:
                try: return float(val)
                except ValueError: return float('inf') if not reverse else -float('inf')
            elif col == "Trạng thái":
                clean_status = val.replace("◀", "").replace("▶", "").strip()
                if clean_status in LOGICAL_STATUS_ORDER: return LOGICAL_STATUS_ORDER.index(clean_status)
                else: return 999 if not reverse else -1 
            else: return str(val).lower()

        data_list.sort(key=sort_key, reverse=reverse)
        for index, (val, k) in enumerate(data_list): tree.move(k, '', index)
        tree.heading(col, command=lambda: self.treeview_sort_column(tree, col, not reverse))

    def on_tab_changed(self, event):
        if self.active_form_window:
            self.active_form_window.close()

        if event.widget.tab(event.widget.select(), "text") == "Gantt Chart":
            self.gantt.draw(self.tree_active)

    def on_single_click(self, event):
        tree = event.widget
        if tree.identify_region(event.x, event.y) != "cell": return
        row_id, col_id = tree.identify_row(event.y), tree.identify_column(event.x)
        if not row_id or not col_id: return
            
        col_index = int(col_id.replace('#', '')) - 1
        col_name = COLUMNS[col_index]
        current_values = list(tree.item(row_id, "values"))
        method_index = COLUMNS.index("Phương thức VC")
        
        if col_name in DISABLED_FOR_TIEU_NGACH and current_values[method_index] in ["Tiểu ngạch bộ", "Tiểu ngạch bay"]: return 
        
        if col_name in CHECKBOX_COLUMNS:
            if tree == self.tree_completed: return
            current_val = current_values[col_index]
            if current_val == "☐": new_val = "☒"
            elif current_val == "☒": new_val = "☑"
            else: new_val = "☐"
            
            current_values[col_index] = new_val
            tree.item(row_id, values=current_values)
            db.update_order(current_values[0], get_clean_db_values(current_values))
            
        elif col_name == "Trạng thái":
            bbox = tree.bbox(row_id, col_id)
            if bbox:
                raw_status = get_clean_db_values(current_values)[col_index]
                method = current_values[method_index]
                statuses = STATUS_MAP.get(method, STATUS_MAP["Khác..."])
                if raw_status not in statuses: raw_status = statuses[0]
                idx = statuses.index(raw_status)
                
                if (event.x - bbox[0]) < bbox[2] / 2: new_idx = max(0, idx - 1)
                else: new_idx = min(len(statuses) - 1, idx + 1)
                    
                if new_idx != idx:
                    new_status = statuses[new_idx]
                    current_values[col_index] = format_status_for_display(new_status, method)
                    
                    if (raw_status == "Hoàn thành" and new_status != "Hoàn thành") or \
                       (raw_status != "Hoàn thành" and new_status == "Hoàn thành"):
                        tree.delete(row_id)
                        if new_status == "Hoàn thành": self.tree_completed.insert("", tk.END, values=current_values)
                        else: self.tree_active.insert("", tk.END, values=current_values)
                    else: tree.item(row_id, values=current_values)
                    db.update_order(current_values[0], get_clean_db_values(current_values))

    def on_double_click(self, event):
        tree = event.widget
        if tree.identify_region(event.x, event.y) != "cell": return
        row_id, col_id = tree.identify_row(event.y), tree.identify_column(event.x)
        if not row_id or not col_id: return
        
        col_name = COLUMNS[int(col_id.replace('#', '')) - 1]
        if col_name in CHECKBOX_COLUMNS or col_name == "Trạng thái": return
        self.open_form_window(item_id=row_id)

    def open_form_window(self, item_id=None):
        if self.active_form_window:
            self.active_form_window.close()
            
        self.active_form_window = OrderFormWindow(
            self.root, 
            item_id, 
            self.tree_active, 
            self.tree_completed, 
            self.form_closed_callback
        )

    def form_closed_callback(self):
        self.active_form_window = None
        if self.notebook.tab(self.notebook.select(), "text") == "Gantt Chart":
            self.gantt.draw(self.tree_active)


if __name__ == "__main__":
    root = tk.Tk()
    style = ttk.Style(root)
    if "clam" in style.theme_names(): style.theme_use("clam")
    style.map('TEntry', fieldbackground=[('disabled', '#e0e0e0'), ('readonly', '#f0f0f0')])
    style.map('TCombobox', fieldbackground=[('disabled', '#e0e0e0')])
    style.configure('TNotebook', tabposition='sw')
    
    app = ProcurementApp(root)
    root.mainloop()