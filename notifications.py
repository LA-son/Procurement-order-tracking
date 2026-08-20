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
        self.pending_queue = []
        self.is_showing = False
        self.timer_id = None
        
        # Check notifications after 1 minute (changed from 5 mins)
        self.root.after(60000, self.check_and_show_notifications)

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
                self.pending_queue.append(order_map[selected])
                if not self.is_showing:
                    self.show_next_notification()
            test_win.destroy()
            
        ttk.Button(test_win, text="Hiện thông báo", command=trigger_test).pack(pady=10)

    def check_and_show_notifications(self):
        confirmed_set = db.get_confirmed_notifications()
        new_notifs = []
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
                                new_notifs.append({"id": order_id, "name": name, "stage": "2/3"})
                        elif today >= stage1_date:
                            if (order_id, "1/3") not in confirmed_set:
                                new_notifs.append({"id": order_id, "name": name, "stage": "1/3"})
                except ValueError: pass
        
        if new_notifs: 
            self.pending_queue.extend(new_notifs)
            if not self.is_showing:
                self.show_next_notification()

    def show_next_notification(self):
        if not self.pending_queue:
            self.is_showing = False
            return
            
        self.is_showing = True
        current_notif = self.pending_queue.pop(0)

        if self.notif_win and self.notif_win.winfo_exists():
            self.notif_win.destroy()

        self.notif_win = tk.Toplevel(self.root)
        self.notif_win.title("Thông báo Tiến độ")
        
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        
        window_width, window_height = 300, 200
        x_pos, y_pos = screen_width - window_width - 20, screen_height - window_height - 80 
        
        self.notif_win.geometry(f"{window_width}x{window_height}+{x_pos}+{y_pos}")
        self.notif_win.attributes("-topmost", True)
        
        # Container for the single notification
        container = tk.Frame(self.notif_win, bd=2, relief="groove")
        container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        ttk.Label(container, text="Cảnh báo Thời gian sản xuất:", font=("Helvetica", 10, "bold")).pack(pady=(5,10))
        
        # Display text without bullet points
        info_text = f"Nhà CC: {current_notif['name']}\nĐã đạt mốc: {current_notif['stage']} thời gian"
        ttk.Label(container, text=info_text, justify="left", font=("Helvetica", 10)).pack(padx=10, pady=5, anchor="w")
        
        btn_frame = ttk.Frame(container)
        btn_frame.pack(fill=tk.X, pady=10, padx=10, side="bottom")

        def handle_action(action):
            # Cancel the auto-destruct timer if user clicked a button
            if self.timer_id:
                self.notif_win.after_cancel(self.timer_id)
                self.timer_id = None
                
            if action == "confirm":
                db.save_confirmed_notifications([current_notif])
                
            self.notif_win.destroy()
            
            # If there are more notifications, wait 30 seconds before pushing the next one
            if self.pending_queue:
                self.root.after(30000, self.show_next_notification)
            else:
                self.is_showing = False
        
        btn_delay = ttk.Button(btn_frame, text="Delay", command=lambda: handle_action("delay"))
        btn_delay.pack(side="left", expand=True, fill=tk.X, padx=5)
        
        btn_confirm = ttk.Button(btn_frame, text="Confirm", command=lambda: handle_action("confirm"))
        btn_confirm.pack(side="right", expand=True, fill=tk.X, padx=5)

        # Auto-destruct triggers a "delay" action after 10 seconds
        self.timer_id = self.notif_win.after(10000, lambda: handle_action("delay"))