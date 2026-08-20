# notifications.py
import tkinter as tk
from tkinter import ttk
from datetime import datetime, timedelta
from config import COLUMNS
import database as db

class NotificationManager:
    def __init__(self, root, tree_active):
        self.root = root
        self.tree_active = tree_active
        self.notif_win = None
        
        # Check notifications after 5 minutes
        self.root.after(300000, self.check_and_show_notifications)

    def open_test_notif_dialog(self):
        active_items = self.tree_active.get_children()
        if not active_items: return 
            
        test_win = tk.Toplevel(self.root)
        test_win.title("Test Notification")
        test_win.geometry("350x150")
        test_win.attributes("-topmost", True)
        
        ttk.Label(test_win, text="Chọn đơn hàng để Test Thông Báo:").pack(pady=10)
        
        order_choices = []
        order_map = {}
        
        for item_id in active_items:
            vals = self.tree_active.item(item_id, "values")
            order_id = vals[COLUMNS.index("ID")]
            name = vals[COLUMNS.index("Nhà CC")]
            
            display_str = f"{order_id} - {name}"
            order_choices.append(display_str)
            order_map[display_str] = {"id": order_id, "name": name, "stage": "TEST (Mô phỏng)"}
            
        combo = ttk.Combobox(test_win, values=order_choices, state="readonly", width=40)
        combo.pack(pady=5)
        if order_choices: combo.set(order_choices[0])
            
        def trigger_test():
            selected = combo.get()
            if selected in order_map:
                self.display_notification_box([order_map[selected]])
            test_win.destroy()
            
        ttk.Button(test_win, text="Hiện thông báo", command=trigger_test).pack(pady=10)

    def check_and_show_notifications(self):
        confirmed_set = db.get_confirmed_notifications()
        pending_notifs = []
        today = datetime.now().date()
        date_format = "%d/%m/%Y"
        
        for item_id in self.tree_active.get_children():
            vals = self.tree_active.item(item_id, "values")
            order_id = vals[COLUMNS.index("ID")]
            date_str = vals[COLUMNS.index("Ngày đặt")]
            tgsx_str = vals[COLUMNS.index("T/g SX")]
            name = vals[COLUMNS.index("Nhà CC")]
            
            if "_" not in date_str and tgsx_str.isdigit():
                try:
                    start_date = datetime.strptime(date_str, date_format).date()
                    duration = int(tgsx_str)
                    
                    if duration > 0:
                        stage1_date = start_date + timedelta(days=int(duration / 3))
                        stage2_date = start_date + timedelta(days=int(duration * 2 / 3))
                        
                        if today >= stage2_date:
                            if (order_id, "2/3") not in confirmed_set:
                                pending_notifs.append({"id": order_id, "name": name, "stage": "2/3"})
                        elif today >= stage1_date:
                            if (order_id, "1/3") not in confirmed_set:
                                pending_notifs.append({"id": order_id, "name": name, "stage": "1/3"})
                except ValueError: pass
        
        if pending_notifs: self.display_notification_box(pending_notifs)

    def display_notification_box(self, pending_notifs):
        if self.notif_win and self.notif_win.winfo_exists():
            self.notif_win.destroy()

        self.notif_win = tk.Toplevel(self.root)
        self.notif_win.title("Thông báo Tiến độ")
        
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        
        window_width, window_height = 300, 500
        x_pos, y_pos = screen_width - window_width - 20, screen_height - window_height - 80 
        
        self.notif_win.geometry(f"{window_width}x{window_height}+{x_pos}+{y_pos}")
        self.notif_win.attributes("-topmost", True)
        
        view_frame = ttk.Frame(self.notif_win)
        view_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        txt = tk.Text(view_frame, wrap=tk.WORD, font=("Helvetica", 10))
        vsb = ttk.Scrollbar(view_frame, command=txt.yview)
        txt.configure(yscrollcommand=vsb.set)
        
        txt.pack(side="left", fill=tk.BOTH, expand=True)
        vsb.pack(side="right", fill="y")
        
        txt.insert(tk.END, f"Cảnh báo Thời gian sản xuất:\n{'-'*30}\n\n")
        for n in pending_notifs:
            txt.insert(tk.END, f"• Nhà CC: {n['name']}\n  Đã đạt mốc: {n['stage']} thời gian\n\n")
        txt.configure(state=tk.DISABLED)
        
        btn_frame = ttk.Frame(self.notif_win)
        btn_frame.pack(fill=tk.X, pady=10, padx=10)
        
        btn_snooze = ttk.Button(btn_frame, text="Tạm ẩn", command=self.notif_win.destroy)
        btn_snooze.pack(side="left", expand=True, fill=tk.X, padx=5)
        
        btn_confirm = ttk.Button(btn_frame, text="Xác nhận", command=lambda: self.confirm_notifications(pending_notifs, self.notif_win))
        btn_confirm.pack(side="right", expand=True, fill=tk.X, padx=5)

        self.notif_win.after(10000, self.notif_win.destroy)

    def confirm_notifications(self, pending_notifs, window):
        db.save_confirmed_notifications(pending_notifs)
        window.destroy()