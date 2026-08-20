# Project Statement: Procurement Order Tracker

## 1. Project Overview
The Procurement Order Tracker is a custom Python-based desktop application designed to manage and visualize procurement, logistics, and technical operations for industrial equipment. It tracks the lifecycle of an order from placement to completion, featuring a multi-tab interface, a real-time Gantt chart timeline, and an automated, mathematically calculated milestone notification system.

**Architecture (Modular MVC-Style):**
*   `config.py`: Centralized configurations, field definitions, dictionaries, and color maps.
*   `database.py`: Isolated SQLite interaction layer (CRUD operations).
*   `gantt_chart.py`: Matplotlib rendering engine (`GanttChartManager`).
*   `notifications.py`: Alert engine and timer logic (`NotificationManager`).
*   `ui_form.py`: Scrollable popup form and dynamic data-entry logic (`OrderFormWindow`).
*   `main.py`: The master controller that initializes the Tkinter UI, sets up the dual Treeviews, and orchestrates the other modules.

**Environment:** Python 3.13 (WinPython), using `tkinter`, `ttk`, `sqlite3`, and `matplotlib`.

---

## 2. Detailed Feature Specifications

### 2.1 Dual Treeview Management (Data Tables)
*   **Two Independent Tabs:**
    *   **"List đơn"**: Displays all active, in-progress orders.
    *   **"Đơn đã xong"**: Displays only orders with the status "Hoàn thành".
*   **Auto-Routing Logic:** If an order's status is changed to "Hoàn thành", it instantly moves to the "Đơn đã xong" tab. If a completed order's status is reverted, it moves back to "List đơn".
*   **Read-Only Completed Tab:** Checkbox toggling and file attachments are strictly disabled in the "Đơn đã xong" tab.
*   **Table UI Constraints:** 
    *   Horizontal scrollbar is enabled.
    *   Columns are set to minimum readable widths (`stretch=tk.NO`) to fit maximum data without aggressive squeezing.
*   **In-Table Interactions:**
    *   **Checkboxes:** Single-clicking a checkbox cell directly cycles its 3 states. Double-clicking no longer opens the file explorer (completely removed).
    *   **Status Cycling:** Clicking the left (`◀`) or right (`▶`) side of a "Trạng thái" cell cycles the status backward or forward through the logical timeline.

### 2.2 Smart Sorting System
*   **Clickable Headers:** Every column header acts as a sorting toggle.
*   **Sort Indicators:** Displays `▲` or `▼` next to the currently sorted header.
*   **Default Sort:** Automatically sorts by "Trạng thái" (Logical Order) on application load.
*   **Data-Type Specific Sorting:**
    *   *Dates ("Ngày đặt", "Ước ngày xong hàng"):* Parsed and sorted chronologically. Empty dates fall to the bottom.
    *   *Numbers ("% thanh toán", "T/g SX"):* Sorted mathematically.
    *   *Checkboxes:* Sorted by state completion (`☐` -> `☒` -> `☑`).
    *   *Trạng thái:* Sorted logically based on the real-world timeline sequence, bypassing the literal string text and `◀/▶` characters.

### 2.3 Smart Entry Form (Popup)
*   **Split UI Architecture (500x600 px Window):** 
    *   **Scrollable Input Area:** Holds all entry fields inside a Canvas. Responds to the mouse wheel. Mouse wheel bindings are strictly unbound upon window close or tab-switching to prevent global scrolling bugs.
    *   **Fixed Action Area:** "Lưu thay đổi" / "Tạo mới" and "Xóa đơn hàng" buttons are permanently pinned to the bottom of the popup so they are always in view regardless of scroll position.
*   **Custom Field Ordering:** Fields are explicitly ordered: `Hàng hóa` -> `Phương thức VC` -> `T/g SX` -> `Ước ngày xong hàng` -> `Xuất xứ` (Header shortened to `Xx`).
*   **Custom 3-State Checkbox Labels:** 
    *   Checkboxes use Unicode labels cycling in order: `☐` (Empty) -> `☒` (Dash/Pending) -> `☑` (Checked). 
    *   Text color dynamically changes to **Red** for the first two states (`☐`, `☒`), and **Black** for the completed state (`☑`).
*   **Auto-Calculations & Logic:**
    *   *Estimated Date:* "Ước ngày xong hàng" automatically calculates based on "Ngày đặt" + "T/g SX".
    *   *Auto-Origin:* Selecting "Tiểu ngạch bộ", "Tiểu ngạch bay", or "Chính ngạch bộ" automatically populates "Xuất xứ" with "TQ".
    *   *Disabled Fields:* Selecting "Tiểu ngạch" strictly disables and greys out fields for `CO`, `Tên khai`, `Tem NK`, `BOL`, and `INV`.
    *   *Date Input Protection:* Keystroke blocker prevents users from deleting the `/` formatting characters in date fields.

### 2.4 Interactive Gantt Chart
*   **Data Source:** Only plots records from the active "List đơn" tab. "Hoàn thành" records are explicitly ignored.
*   **Sort Order:** Bars are sorted top-to-bottom by "Ước ngày xong hàng" (Earliest completion date at the top).
*   **Dynamic Visuals:**
    *   Colors are explicitly mapped to "Phương thức vận chuyển" (e.g., Sea = Light Blue, Air = Light Red).
    *   Bar height utilizes 90% of the row space (50/55 ratio) for a clean 5px proportional margin.
*   **Smart Labeling:**
    *   Format: `Nhà CC - Hàng hóa - PT VC - Trạng thái` (Left-aligned, black text).
    *   *Smart Pinning:* Default placement is 0.2 days inward from the bar's start. However, if a bar started in the past but is ongoing today, the text label is forced to align with the *current day line*, ensuring it is always instantly visible upon opening the tab.
*   **Live Updates:** Automatically redraws when an order is created, modified, or deleted while the Gantt tab is active.
*   **Bounded Panning:** Enforces custom mathematical X/Y axis limits so the user cannot drag the chart off-screen into empty whitespace.

### 2.5 Automated Notification System
*   **Milestone Logic:** Calculates 1/3 and 2/3 duration points based on "Ngày đặt" and "T/g SX". 
    *   *Override:* Reaching the 2/3 milestone automatically overrides the 1/3 milestone notification.
*   **Trigger Timing:** Checks the database exactly 5 minutes (300,000 ms) after application launch.
*   **Notification UI (Singleton Window):**
    *   Strictly ensures only 1 notification box is open at a time.
    *   Positioned at the absolute **Bottom-Right** of the screen.
    *   Size: 300x500 px. Contains a scrollable text view of all orders hitting milestones.
    *   **Auto-Destruct:** Window disappears automatically after 10 seconds (10,000 ms).
*   **User Actions:**
    *   *Tạm ẩn (Snooze):* Closes the box. Alerts will reappear on the next app launch.
    *   *Xác nhận (Confirm):* Saves the specific order ID and stage to the SQLite database so it never triggers again.
*   **Test Notification Tool:**
    *   A dedicated button next to "Thêm đơn hàng".
    *   Opens a dropdown listing currently active orders. Bypasses the 5-minute timer and milestone math to instantly spawn the notification box for testing purposes. Shows stage as `TEST (Mô phỏng)`. Does not interfere with real milestones.

---

## 3. Data Structure & Business Rules

### 3.1 SQLite Database Schema (`procurement_data.db`)
**Table: `orders`** (All fields stored as `TEXT`)
1.  **ID:** Auto-generated timestamp (`YYYYMMDD-HHMM`).
2.  **Ngày đặt:** Date (`DD/MM/YYYY`).
3.  **Nhà CC:** Supplier Name.
4.  **Hàng hóa:** Item description.
5.  **Phương thức VC:** Shipping Method.
6.  **T/g SX:** Production time (Days).
7.  **Ước ngày xong hàng:** Auto-calculated Estimated Date.
8.  **Xuất xứ:** Auto-filled / Manual Origin.
9.  **Cho khách:** Client.
10. **CO:** 3-state check (`☐`, `☒`, `☑`).
11. **CQ:** 3-state check.
12. **Tên khai:** 3-state check.
13. **Tem NK:** 3-state check.
14. **BOL:** 3-state check.
15. **INV:** 3-state check.
16. **Ảnh:** 3-state check.
17. **% thanh toán:** Percentage value.
18. **Trạng thái:** Current status string.
19. **Ảnh thùng:** 3-state check.
20. **Shipping mark:** 3-state check.
21. **Số vận đơn:** Tracking number.

**Table: `notifications`**
*   `order_id`: Maps to `orders.ID`.
*   `stage`: Text string tracking confirmed milestone (e.g., "1/3", "2/3", or "TEST (Mô phỏng)").
*   *Primary Key:* Composite `(order_id, stage)`.

### 3.2 Constants & Mappings (`config.py`)
*   **Logical Status Progression (Strict Sequence):**
    `Chờ TT` > `Đang sx` > `Đang ra sân bay` > `Đang ra cảng` > `Đang ra biên` > `Giao đầu TQ` > `Đang VC` > `Đang bay` > `Đang trên tàu` > `Đang thông quan` > `Đang vc về` > `Hoàn thành`
*   **Shipping Methods:** `Air`, `Sea`, `Tiểu ngạch bộ`, `Tiểu ngạch bay`, `Chính ngạch bộ`, `Khác...`
*   **Method-to-Color Mapping:**
    *   Air: `#ff9999`
    *   Sea: `#66b2ff`
    *   Tiểu ngạch bộ: `#99ff99`
    *   Tiểu ngạch bay: `#ffcc99`
    *   Chính ngạch bộ: `#c2c2f0`
    *   Khác...: `#e0e0e0`