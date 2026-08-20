# config.py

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
    "Chờ TT", "Đang sx", "Đang ra sân bay", "Đang ra cảng", "Đang ra biên", 
    "Giao đầu TQ", "Đang VC", "Đang bay", "Đang trên tàu", "Đang thông quan", 
    "Đang vc về", "Hoàn thành"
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

# --- GLOBAL UTILITY FUNCTIONS ---
def format_status_for_display(raw_status, method):
    statuses = STATUS_MAP.get(method, STATUS_MAP["Khác..."])
    if raw_status not in statuses: raw_status = statuses[0]
    idx = statuses.index(raw_status)
    return f"{'◀ ' if idx > 0 else '  '}{raw_status}{' ▶' if idx < len(statuses) - 1 else '  '}"

def get_clean_db_values(treeview_values):
    clean_vals = list(treeview_values)
    status_idx = COLUMNS.index("Trạng thái")
    clean_vals[status_idx] = clean_vals[status_idx].replace("◀", "").replace("▶", "").strip()
    return clean_vals