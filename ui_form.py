# ui_form.py
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta
from config import *
import database as db

class OrderFormWindow:
    def __init__(self, parent_root, item_id, tree_active, tree_completed, on_close_callback):
        self.root = parent_root
        self.item_id = item_id
        self.tree_active = tree_active
        self.tree_completed = tree_completed
        self.on_close_callback = on_close_callback # Used to alert main.py to redraw graphs
        
        self.form_vars = {}
        self.form_widgets = {}

        self.win = tk.Toplevel(self.root)
        self.win.protocol("WM_DELETE_WINDOW", self.close)

        is_editing = self.item_id is not None
        source_tree = self.tree_completed if is_editing and self.tree_completed.exists(self.item_id) else self.tree_active

        if is_editing:
            self.win.title("Sửa thông tin đơn hàng (Edit Order)")
            current_values = get_clean_db_values(source_tree.item(self.item_id, "values"))
        else:
            self.win.title("Nhập thông tin đơn hàng (New Order)")
            current_values = None
            
        self.win.geometry("500x600") 
        self.win.rowconfigure(0, weight=1); self.win.columnconfigure(0, weight=1)

        canvas = tk.Canvas(self.win, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.win, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        scrollable_frame.columnconfigure(1, weight=1)
        
        canvas.grid(row=0, column=0, sticky="nsew"); scrollbar.grid(row=0, column=1, sticky="ns")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas_window = canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        
        scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(canvas_window, width=e.width))
        self.win.bind_all("<MouseWheel>", lambda event: canvas.yview_scroll(int(-1*(event.delta/120)), "units"))

        for i, col in enumerate(COLUMNS):
            label_text = col + " (*):" if col in ["Ngày đặt", "Nhà CC", "Hàng hóa", "Phương thức VC", "T/g SX"] else col + ":"
            ttk.Label(scrollable_frame, text=label_text).grid(row=i, column=0, padx=15, pady=4, sticky="w")
            
            if col == "ID":
                var = tk.StringVar()
                var.set(current_values[i] if is_editing else datetime.now().strftime("%Y%m%d-%H%M"))
                ent = ttk.Entry(scrollable_frame, textvariable=var, state="readonly")
                ent.grid(row=i, column=1, padx=15, pady=4, sticky="ew")
                self.form_vars[col], self.form_widgets[col] = var, ent
                
            elif col in CHECKBOX_COLUMNS:
                var = tk.StringVar()
                if is_editing:
                    cv = current_values[i]
                    var.set(cv if cv in ["☐", "☒", "☑"] else ("☑" if cv in ["True", "☑", "1"] else "☐"))
                else: var.set("☐")
                
                cb_label = tk.Label(scrollable_frame, textvariable=var, font=("Helvetica", 16), cursor="hand2")
                cb_label.grid(row=i, column=1, padx=15, pady=4, sticky="w")
                self.form_vars[col], self.form_widgets[col] = var, cb_label
                
            elif col == "Phương thức VC":
                var = tk.StringVar()
                if is_editing: var.set(current_values[i])
                combo = ttk.Combobox(scrollable_frame, textvariable=var, values=SHIPPING_METHODS)
                combo.grid(row=i, column=1, padx=15, pady=4, sticky="ew")
                self.form_vars[col], self.form_widgets[col] = var, combo
                var.trace_add("write", self.update_field_states)
                
            elif col == "Trạng thái":
                var = tk.StringVar()
                method_idx = COLUMNS.index("Phương thức VC")
                current_method = current_values[method_idx] if is_editing else SHIPPING_METHODS[0]
                valid_statuses = STATUS_MAP.get(current_method, STATUS_MAP["Khác..."])
                var.set(current_values[i] if is_editing and current_values[i] in valid_statuses else valid_statuses[0])

                def cycle_status(direction, v=var):
                    current, cmethod = v.get(), self.form_vars["Phương thức VC"].get()
                    statuses = STATUS_MAP.get(cmethod, STATUS_MAP["Khác..."])
                    idx = statuses.index(current) if current in statuses else 0
                    new_idx = idx + direction
                    if 0 <= new_idx < len(statuses): v.set(statuses[new_idx])

                status_frame = ttk.Frame(scrollable_frame)
                status_frame.grid(row=i, column=1, padx=15, pady=4, sticky="ew")
                status_frame.columnconfigure(1, weight=1)

                ttk.Button(status_frame, text="◀", width=3, command=lambda: cycle_status(-1)).grid(row=0, column=0)
                ttk.Entry(status_frame, textvariable=var, state="readonly", justify="center").grid(row=0, column=1, padx=5, sticky="ew")
                ttk.Button(status_frame, text="▶", width=3, command=lambda: cycle_status(1)).grid(row=0, column=2)
                self.form_vars[col], self.form_widgets[col] = var, status_frame

            elif col == "Ước ngày xong hàng":
                var = tk.StringVar()
                if is_editing: var.set(current_values[i] if current_values[i] else "")
                ent = ttk.Entry(scrollable_frame, textvariable=var, state="readonly")
                ent.grid(row=i, column=1, padx=15, pady=4, sticky="ew")
                self.form_vars[col], self.form_widgets[col] = var, ent
                
            else:
                var = tk.StringVar()
                if is_editing: var.set(current_values[i] if current_values[i] not in ("☑", "☐", "☒") else "")
                ent = ttk.Entry(scrollable_frame, textvariable=var)
                ent.grid(row=i, column=1, padx=15, pady=4, sticky="ew")
                self.form_vars[col], self.form_widgets[col] = var, ent

                if col == "Ngày đặt":
                    if not is_editing or var.get() == "": var.set("__/__/____")
                    ent.bind('<Key>', lambda e, v=var, w=ent: self.handle_date_keypress(e, w, v))
                    ent.bind('<Control-v>', lambda e: "break")
                    var.trace_add("write", self.calculate_estimated_date)
                if col == "T/g SX": var.trace_add("write", self.calculate_estimated_date)

        self.update_field_states()
        self.calculate_estimated_date()

        btn_frame = ttk.Frame(self.win)
        btn_frame.grid(row=1, column=0, columnspan=2, pady=10)

        ttk.Button(btn_frame, text="Lưu thay đổi" if is_editing else "Tạo mới (Submit)", command=lambda: self.save_data(source_tree)).pack(side="left", padx=5)
        if is_editing: ttk.Button(btn_frame, text="Xóa đơn hàng", command=lambda: self.delete_data(source_tree)).pack(side="left", padx=5)

    def close(self):
        self.win.unbind_all("<MouseWheel>")
        self.win.destroy()
        if self.on_close_callback:
            self.on_close_callback()

    def toggle_form_cb(self, col_name):
        v, w = self.form_vars[col_name], self.form_widgets[col_name]
        c = v.get()
        if c == "☐": v.set("☒"); w.config(fg="red")
        elif c == "☒": v.set("☑"); w.config(fg="black")
        else: v.set("☐"); w.config(fg="red")

    def update_field_states(self, *args):
        current_method = self.form_vars["Phương thức VC"].get()
        should_disable = current_method in ["Tiểu ngạch bộ", "Tiểu ngạch bay"]
        new_state = "disabled" if should_disable else "normal"
        
        for col in DISABLED_FOR_TIEU_NGACH:
            if col in self.form_widgets:
                if col in CHECKBOX_COLUMNS:
                    if should_disable:
                        self.form_vars[col].set("☐")
                        self.form_widgets[col].unbind("<Button-1>")
                        self.form_widgets[col].config(fg="#a0a0a0", cursor="arrow") 
                    else:
                        self.form_widgets[col].bind("<Button-1>", lambda e, c=col: self.toggle_form_cb(c))
                        self.form_widgets[col].config(fg="red" if self.form_vars[col].get() in ["☐", "☒"] else "black", cursor="hand2")
                else:
                    self.form_widgets[col].configure(state=new_state)
                    if should_disable: self.form_vars[col].set("")
                        
        for col in CHECKBOX_COLUMNS:
            if col not in DISABLED_FOR_TIEU_NGACH or not should_disable:
                if col in self.form_widgets:
                    self.form_widgets[col].bind("<Button-1>", lambda e, c=col: self.toggle_form_cb(c))
                    self.form_widgets[col].config(fg="red" if self.form_vars[col].get() in ["☐", "☒"] else "black", cursor="hand2")
                        
        if "Trạng thái" in self.form_vars:
            current_status = self.form_vars["Trạng thái"].get()
            valid_statuses = STATUS_MAP.get(current_method, STATUS_MAP["Khác..."])
            if current_status not in valid_statuses: self.form_vars["Trạng thái"].set(valid_statuses[0])

        if current_method and current_method not in ["Air", "Sea", "Khác..."]:
            if "Xuất xứ" in self.form_vars: self.form_vars["Xuất xứ"].set("TQ")

    def handle_date_keypress(self, event, entry_widget, var):
        keysym, char = event.keysym, event.char
        if keysym in ('Left', 'Right', 'Up', 'Down', 'Tab'): return
        entry_widget.selection_clear()
        cursor_pos, current_text = entry_widget.index(tk.INSERT), var.get()

        if keysym == 'BackSpace':
            if cursor_pos > 0:
                new_pos = cursor_pos - 1
                if new_pos in (2, 5): new_pos -= 1
                var.set(current_text[:new_pos] + '_' + current_text[new_pos+1:])
                entry_widget.icursor(new_pos)
            return "break"
        elif keysym == 'Delete':
            if cursor_pos < 10 and cursor_pos not in (2, 5): var.set(current_text[:cursor_pos] + '_' + current_text[cursor_pos+1:])
            return "break"
        elif char.isdigit():
            if cursor_pos in (2, 5): cursor_pos += 1; entry_widget.icursor(cursor_pos)
            if cursor_pos < 10:
                var.set(current_text[:cursor_pos] + char + current_text[cursor_pos+1:])
                new_pos = cursor_pos + 1
                if new_pos in (2, 5): new_pos += 1
                entry_widget.icursor(new_pos)
            return "break"
        else: return "break"

    def calculate_estimated_date(self, *args):
        if "Ngày đặt" not in self.form_vars or "T/g SX" not in self.form_vars or "Ước ngày xong hàng" not in self.form_vars: return
        date_val, tgsx_val = self.form_vars["Ngày đặt"].get(), self.form_vars["T/g SX"].get().strip()
        try:
            est_date = datetime.strptime(date_val, "%d/%m/%Y") + timedelta(days=int(tgsx_val))
            self.form_vars["Ước ngày xong hàng"].set(est_date.strftime("%d/%m/%Y"))
        except ValueError: self.form_vars["Ước ngày xong hàng"].set("")

    def delete_data(self, source_tree):
        if messagebox.askyesno("Xác nhận xóa", "Bạn có chắc chắn muốn xóa đơn hàng này?\nHành động này không thể hoàn tác.", parent=self.win):
            db.delete_order(source_tree.item(self.item_id, "values")[0])
            source_tree.delete(self.item_id)
            self.close()

    def save_data(self, source_tree):
        for req in ["Nhà CC", "Hàng hóa", "Phương thức VC"]:
            if not self.form_vars[req].get().strip(): return messagebox.showerror("Lỗi", f"Vui lòng nhập thông tin: {req}", parent=self.win)

        tgsx_val = self.form_vars["T/g SX"].get().strip()
        if not tgsx_val: return messagebox.showerror("Lỗi", "Vui lòng nhập thông tin: T/g SX", parent=self.win)
        try: int(tgsx_val)
        except ValueError: return messagebox.showerror("Lỗi", "Cột 'T/g SX' phải là số.", parent=self.win)

        date_val = self.form_vars["Ngày đặt"].get()
        if date_val == "__/__/____" or "_" in date_val: return messagebox.showerror("Lỗi", "Vui lòng nhập đầy đủ Ngày đặt (DD/MM/YYYY).", parent=self.win)
        try: datetime.strptime(date_val, "%d/%m/%Y")
        except ValueError: return messagebox.showerror("Lỗi định dạng ngày", "Ngày không có thực.", parent=self.win)

        clean_row_values, tree_display_values = [], []
        method_val = self.form_vars["Phương thức VC"].get()
        
        for col in COLUMNS:
            val = self.form_vars[col].get()
            if col in CHECKBOX_COLUMNS: clean_row_values.append(val); tree_display_values.append(val)
            elif col == "Trạng thái": clean_row_values.append(val); tree_display_values.append(format_status_for_display(val, method_val))
            else: clean_row_values.append(val); tree_display_values.append(val)
        
        new_status = clean_row_values[COLUMNS.index("Trạng thái")]
        target_tree = self.tree_completed if new_status == "Hoàn thành" else self.tree_active

        if self.item_id:
            if source_tree == target_tree: source_tree.item(self.item_id, values=tree_display_values)
            else: source_tree.delete(self.item_id); target_tree.insert("", tk.END, values=tree_display_values)
            db.update_order(clean_row_values[0], clean_row_values)
        else:
            target_tree.insert("", tk.END, values=tree_display_values)
            db.insert_order(clean_row_values)
        
        self.close()