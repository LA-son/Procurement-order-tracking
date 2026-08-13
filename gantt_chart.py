# gantt_chart.py
import tkinter as tk
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure
import matplotlib.dates as mdates
from config import COLUMNS, METHOD_COLORS

class GanttChartManager:
    def __init__(self, parent_frame):
        self.fig = Figure(figsize=(10, 6), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.fig.subplots_adjust(left=0.01, right=0.95, top=0.9, bottom=0.1)

        self.canvas = FigureCanvasTkAgg(self.fig, master=parent_frame)
        self.canvas_widget = self.canvas.get_tk_widget()
        self.canvas_widget.pack(fill=tk.BOTH, expand=True)

        self.toolbar = NavigationToolbar2Tk(self.canvas, parent_frame)
        self.toolbar.update()
        self.canvas_widget.pack(fill=tk.BOTH, expand=True)
        
        self.cid_xlim = None
        self.cid_ylim = None
        
        self.min_x = 0
        self.max_x = 0
        self.min_y = 0
        self.max_y = 0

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
            if x0 < self.min_x: x0, x1 = self.min_x, x0 + dx
            elif x1 > self.max_x: x1, x0 = self.max_x, x1 - dx
                
        dy = y0 - y1
        max_dy = self.min_y - self.max_y
        if dy > max_dy:
            y0, y1 = self.min_y, self.max_y
        else:
            if y1 < self.max_y: y1, y0 = self.max_y, y1 + dy
            elif y0 > self.min_y: y0, y1 = self.min_y, y0 - dy
                
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
        ax._enforcing_bounds = False

    def draw(self, tree_active, clean_db_values_func):
        self.ax.clear()
        
        if self.cid_xlim: self.fig.canvas.mpl_disconnect(self.cid_xlim)
        if self.cid_ylim: self.fig.canvas.mpl_disconnect(self.cid_ylim)
        
        orders = []
        date_format = "%d/%m/%Y"
        
        for item_id in tree_active.get_children():
            vals = tree_active.item(item_id, "values")
            date_str = vals[COLUMNS.index("Ngày đặt")]
            tgsx_str = vals[COLUMNS.index("T/g SX")]
            est_date_str = vals[COLUMNS.index("Ước ngày xong hàng")]
            method_str = vals[COLUMNS.index("Phương thức VC")]
            status_str = clean_db_values_func(vals)[COLUMNS.index("Trạng thái")]
            name_str = vals[COLUMNS.index('Nhà CC')] 
            hanghoa_str = vals[COLUMNS.index('Hàng hóa')]
            
            if status_str == "Hoàn thành": continue
            
            if "_" not in date_str and tgsx_str.isdigit():
                try:
                    start_date = datetime.strptime(date_str, date_format)
                    duration = int(tgsx_str)
                    try: est_date = datetime.strptime(est_date_str, date_format)
                    except ValueError: est_date = start_date + timedelta(days=duration)
                    
                    if duration > 0:
                        orders.append({
                            "name": name_str, "hanghoa": hanghoa_str, "method": method_str,
                            "start": start_date, "duration": duration, "status": status_str, "est_date": est_date
                        })
                except ValueError: pass
        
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
            
            if start < (today_num - 1) and bar_end > today_num: text_x = today_num - 0.5 
            else: text_x = start + 0.2 
            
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