# Project Statement: Procurement Order Tracker

## 1. Project Overview
The Procurement Order Tracker is a custom Python-based desktop application designed to manage and visualize procurement, logistics, and technical operations for industrial equipment[cite: 1]. It tracks the lifecycle of an order from placement to completion, featuring a multi-tab interface, a real-time Gantt chart timeline, and an automated, mathematically calculated milestone notification system[cite: 1].

**Architecture (Modular MVC-Style):**
*   `config.py`: Centralized configurations, field definitions, dictionaries, and color maps[cite: 1].
*   `database.py`: Isolated SQLite interaction layer (CRUD operations)[cite: 1].
*   `gantt_chart.py`: Matplotlib rendering engine (`GanttChartManager`)[cite: 1].
*   `notifications.py`: Alert engine and timer logic (`NotificationManager`)[cite: 1].
*   `ui_form.py`: Scrollable popup form and dynamic data-entry logic (`OrderFormWindow`)[cite: 1].
*   `main.py`: The master controller that initializes the Tkinter UI, sets up the dual Treeviews, and orchestrates the other modules[cite: 1].

**Environment:** Python 3.13 (WinPython), using `tkinter`, `ttk`, `sqlite3`, and `matplotlib`[cite: 1].

---

## 2. Detailed Feature Specifications

### 2.1 Dual Treeview Management (Data Tables)
*   **Two Independent Tabs:**
    *   **"List đơn"**: Displays all active, in-progress orders[cite: 1].
    *   **"Đơn đã xong"**: Displays only orders with the status "Hoàn thành"[cite: 1].
*   **Auto-Routing Logic:** If an order's status is changed to "Hoàn thành", it instantly moves to the "Đơn đã xong" tab[cite: 1]. If a completed order's status is reverted, it moves back to "List đơn"[cite: 1].
*   **Read-Only Completed Tab:** Checkbox toggling and file attachments are strictly disabled in the "Đơn đã xong" tab[cite: 1].
*   **Table UI Constraints:** 
    *   Horizontal scrollbar is enabled[cite: 1].
    *   Columns are set to minimum readable widths (`stretch=tk.NO`) to fit maximum data without aggressive squeezing[cite: 1].
*   **In-Table Interactions:**
    *   **Checkboxes:** Single-clicking a checkbox cell directly cycles its 3 states[cite: 1]. Double-clicking no longer opens the file explorer (completely removed)[cite: 1].
    *   **Status Cycling:** Clicking the left (`◀`) or right (`▶`) side of a "Trạng thái" cell cycles the status backward or forward through the logical timeline[cite: 1].

### 2.2 Smart Sorting System
*   **Clickable Headers:** Every column header acts as a sorting toggle[cite: 1].
*   **Sort Indicators:** Displays `▲` or `▼` next to the currently sorted header[cite: 1].
*   **Default Sort:** Automatically sorts by "Trạng thái" (Logical Order) on application load[cite: 1].
*   **Data-Type Specific Sorting:**
    *   *Dates ("Ngày đặt", "Ước ngày xong hàng"):* Parsed and sorted chronologically[cite: 1]. Empty dates fall to the bottom[cite: 1].
    *   *Numbers ("% thanh toán", "T/g SX"):* Sorted mathematically[cite: 1].
    *   *Checkboxes:* Sorted by state completion (`☐` -> `☒` -> `☑`)[cite: 1].
    *   *Trạng thái:* Sorted logically based on the real-world timeline sequence, bypassing the literal string text and `◀/▶` characters[cite: 1].

### 2.3 Smart Entry Form (Popup)
*   **Split UI Architecture (500x600 px Window):** 
    *   **Scrollable Input Area:** Holds all entry fields inside a Canvas[cite: 1]. Responds to the mouse wheel[cite: 1]. Mouse wheel bindings are strictly unbound upon window close or tab-switching to prevent global scrolling bugs[cite: 1].
    *   **Fixed Action Area:** "Lưu thay đổi" / "Tạo mới" and "Xóa đơn hàng" buttons are permanently pinned to the bottom of the popup so they are always in view regardless of scroll position[cite: 1].
*   **Custom Field Ordering:** Fields are explicitly ordered: `Hàng hóa` -> `Phương thức VC` -> `T/g SX` -> `Ước ngày xong hàng` -> `Xuất xứ` (Header shortened to `Xx`)[cite: 1].
*   **Custom 3-State Checkbox Labels:** 
    *   Checkboxes use Unicode labels cycling in order: `☐` (Empty) -> `☒` (Dash/Pending) -> `☑` (Checked)[cite: 1]. 
    *   Text color dynamically changes to **Red** for the first two states (`☐`, `☒`), and **Black** for the completed state (`☑`)[cite: 1].
*   **Auto-Calculations & Logic:**
    *   *Estimated Date:* "Ước ngày xong hàng" automatically calculates based on "Ngày đặt" + "T/g SX"[cite: 1].
    *   *Auto-Origin:* Selecting "Tiểu ngạch bộ", "Tiểu ngạch bay", or "Chính ngạch bộ" automatically populates "Xuất xứ" with "TQ"[cite: 1].
    *   *Disabled Fields:* Selecting "Tiểu ngạch" strictly disables and greys out fields for `CO`, `Tên khai`, `Tem NK`, `BOL`, and `INV`[cite: 1].
    *   *Date Input Protection:* Keystroke blocker prevents users from deleting the `/` formatting characters in date fields[cite: 1].

### 2.4 Interactive Gantt Chart
*   **Data Source:** Only plots records from the active "List đơn" tab[cite: 1]. "Hoàn thành" records are explicitly ignored[cite: 1].
*   **Sort Order:** Bars are sorted top-to-bottom by "Ước ngày xong hàng" (Earliest completion date at the top)[cite: 1].
*   **Dynamic Visuals:**
    *   Colors are explicitly mapped to "Phương thức vận chuyển" (e.g., Sea = Light Blue, Air = Light Red)[cite: 1].
    *   Bar height utilizes 90% of the row space (50/55 ratio) for a clean 5px proportional margin[cite: 1].
*   **Smart Labeling:**
    *   Format: `Nhà CC - Hàng hóa - PT VC - Trạng thái` (Left-aligned, black text)[cite: 1].
    *   *Smart Pinning:* Default placement is 0.2 days inward from the bar's start[cite: 1]. However, if a bar started in the past but is ongoing today, the text label is forced to align with the *current day line*, ensuring it is always instantly visible upon opening the tab[cite: 1].
*   **Live Updates:** Automatically redraws when an order is created, modified, or deleted while the Gantt tab is active[cite: 1].
*   **Bounded Panning:** Enforces custom mathematical X/Y axis limits so the user cannot drag the chart off-screen into empty whitespace[cite: 1].

### 2.5 Automated Notification System
*   **Milestone Logic:** Calculates 1/3 and 2/3 duration points based on "Ngày đặt" and "T/g SX"[cite: 1]. 
    *   *Override:* Reaching the 2/3 milestone automatically overrides the 1/3 milestone notification[cite: 1].
*   **Trigger Timing:** Checks the database exactly 1 minute (60,000 ms) after application launch[cite: 5].
*   **Queue System:** If there are multiple notifications at the same time, they are pushed sequentially[cite: 5]. The system waits 30 seconds after one notification is closed before displaying the next one[cite: 5].
*   **Notification UI (Singleton Window):**
    *   Strictly ensures only 1 notification box is open at a time, acting as a standalone container for a single notification[cite: 1, 5].
    *   Positioned at the absolute **Bottom-Right** of the screen[cite: 1].
    *   Size: 300x200 px. Visually clear with no bullet points[cite: 5].
    *   **Auto-Destruct:** Window disappears automatically after 10 seconds (10,000 ms), acting as a default "Delay" action[cite: 1].
*   **User Actions:**
    *   *Delay:* Closes the box for the current notification[cite: 5]. Alerts will reappear on the next app launch.
    *   *Confirm:* Saves the specific order ID and stage to the SQLite database so it never triggers again[cite: 1, 5].
*   **Test Notification Tool:**
    *   A dedicated button next to "Thêm đơn hàng"[cite: 1].
    *   Opens a dropdown listing currently active orders[cite: 1]. Bypasses the 1-minute timer and milestone math to instantly queue the notification box for testing purposes[cite: 1, 5]. Shows stage as `TEST (Mô phỏng)`[cite: 1]. Does not interfere with real milestones[cite: 1].

---

## 3. Data Structure & Business Rules

### 3.1 SQLite Database Schema (`procurement_data.db`)
**Table: `orders`** (All fields stored as `TEXT`)[cite: 1]
1.  **ID:** Auto-generated timestamp (`YYYYMMDD-HHMM`)[cite: 1].
2.  **Ngày đặt:** Date (`DD/MM/YYYY`)[cite: 1].
3.  **Nhà CC:** Supplier Name[cite: 1].
4.  **Hàng hóa:** Item description[cite: 1].
5.  **Phương thức VC:** Shipping Method[cite: 1].
6.  **T/g SX:** Production time (Days)[cite: 1].
7.  **Ước ngày xong hàng:** Auto-calculated Estimated Date[cite: 1].
8.  **Xuất xứ:** Auto-filled / Manual Origin[cite: 1].
9.  **Cho khách:** Client[cite: 1].
10. **CO:** 3-state check (`☐`, `☒`, `☑`)[cite: 1].
11. **CQ:** 3-state check[cite: 1].
12. **Tên khai:** 3-state check[cite: 1].
13. **Tem NK:** 3-state check[cite: 1].
14. **BOL:** 3-state check[cite: 1].
15. **INV:** 3-state check[cite: 1].
16. **Ảnh:** 3-state check[cite: 1].
17. **% thanh toán:** Percentage value[cite: 1].
18. **Trạng thái:** Current status string[cite: 1].
19. **Ảnh thùng:** 3-state check[cite: 1].
20. **Shipping mark:** 3-state check[cite: 1].
21. **Số vận đơn:** Tracking number[cite: 1].

**Table: `notifications`**
*   `order_id`: Maps to `orders.ID`[cite: 1].
*   `stage`: Text string tracking confirmed milestone (e.g., "1/3", "2/3", or "TEST (Mô phỏng)")[cite: 1].
*   *Primary Key:* Composite `(order_id, stage)`[cite: 1].

### 3.2 Constants & Mappings (`config.py`)
*   **Logical Status Progression (Strict Sequence):**
    `Chờ TT` > `Đang sx` > `Đang ra sân bay` > `Đang ra cảng` > `Đang ra biên` > `Giao đầu TQ` > `Đang VC` > `Đang bay` > `Đang trên tàu` > `Đang thông quan` > `Đang vc về` > `Hoàn thành`[cite: 1]
*   **Shipping Methods:** `Air`, `Sea`, `Tiểu ngạch bộ`, `Tiểu ngạch bay`, `Chính ngạch bộ`, `Khác...`[cite: 1]
*   **Method-to-Color Mapping:**
    *   Air: `#ff9999`[cite: 1]
    *   Sea: `#66b2ff`[cite: 1]
    *   Tiểu ngạch bộ: `#99ff99`[cite: 1]
    *   Tiểu ngạch bay: `#ffcc99`[cite: 1]
    *   Chính ngạch bộ: `#c2c2f0`[cite: 1]
    *   Khác...: `#e0e0e0`[cite: 1]