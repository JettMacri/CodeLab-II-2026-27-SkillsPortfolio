import csv
import datetime
import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk

# folder paths for rescources, data file and window icon so it works from anywhere
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
RES_DIR = os.path.join(SCRIPT_DIR, "rescources")
DATA_PATH = os.path.join(RES_DIR, "studentMarks.txt")
ICON_PATH = os.path.join(RES_DIR, "studenticon.png")

# mark limits and layout sizes (3x20 coursework + 100 exam = 160 total)
MIN_CODE, MAX_CODE = 1000, 9999
MAX_CW, MAX_EXAM, MAX_TOTAL = 20, 100, 160
REPORT_WIDTH = 79
BAR_W, BAR_H = 440, 18
FONT = "Segoe UI"

# colour palette for topbar, cards, buttons and grades
TOP_BG, TOP_HOVER, TOP_FG = "#141c2b", "#233049", "#cbd5e1"
ACCENT, ACCENT_HOVER = "#0ea5e9", "#0284c7"
AMBER, AMBER_HOVER = "#d97706", "#b45309"
BG, CARD, FIELD = "#eef2f6", "#ffffff", "#f8fafc"
FG, MUTED, BORDER = "#0f172a", "#64748b", "#cbd5e1"
TRACK, FLASH = "#e2e8f0", "#bae6fd"
OK, ERR, DANGER_HOVER = "#15803d", "#dc2626", "#b91c1c"
SEC, SEC_HOVER = "#475569", "#334155"

GRADE_COLORS = {"A": "#15803d", "B": "#0284c7", "C": "#b45309", "D": "#c2410c", "F": "#b91c1c"}
TABLE_COLS = (
    ("name", "Name", 220, "w"),
    ("code", "Student No.", 110, "center"),
    ("coursework", "Coursework /60", 130, "center"),
    ("exam", "Exam /100", 100, "center"),
    ("total", "Total /160", 100, "center"),
    ("percentage", "Percentage", 110, "center"),
    ("grade", "Grade", 80, "center"),
)
FORM_FIELDS = (
    ("code", "Student number (1000-9999)"),
    ("name", "Full name"),
    ("c1", "Coursework 1 (0-20)"),
    ("c2", "Coursework 2 (0-20)"),
    ("c3", "Coursework 3 (0-20)"),
    ("exam", "Exam mark (0-100)"),
)
NAV_ITEMS = (
    ("all", "1. Roster"),
    ("find", "2. Lookup"),
    ("highest", "3. Top Mark"),
    ("lowest", "4. Low Mark"),
    ("sort", "5. Sort"),
    ("add", "6. Add"),
    ("delete", "7. Delete"),
    ("update", "8. Edit"),
)

# runtime state for loaded students, active tab and after() timer IDs
students = []
current_view = None
status_job = None
views, nav_buttons = {}, {}

# quick score, percentage, grade and rank helpers
cw_sum = lambda s: sum(s["marks"])
total_pts = lambda s: cw_sum(s) + s["exam"]
pct_of = lambda s: total_pts(s) * 100 / MAX_TOTAL
# grade boundaries: A >= 70, B >= 60, C >= 50, D >= 40, else F
grade_of = lambda p: "A" if p >= 70 else "B" if p >= 60 else "C" if p >= 50 else "D" if p >= 40 else "F"
avg_pct = lambda: sum(pct_of(s) for s in students) / len(students) if students else 0.0
# rank starts at 1 plus how many other students beat this total score
rank_of = lambda s: 1 + sum(1 for o in students if total_pts(o) > total_pts(s))
by_code = lambda code: next((s for s in students if s["code"] == code), None)

SORT_KEYS = {
    "Overall score": total_pts,
    "Percentage": pct_of,
    "Coursework": cw_sum,
    "Exam": lambda s: s["exam"],
    "Name": lambda s: s["name"].lower(),
}


# count how many students fall into each grade band for the summary chips
def grade_counts():
    counts = {g: 0 for g in GRADE_COLORS}
    for s in students:
        counts[grade_of(pct_of(s))] += 1
    return counts


# check that input is a whole number inside the allowed range, or return an error msg
def parse_int(text, low, high, label):
    val_str = text.strip()
    if not val_str:
        return None, f"{label} is required."
    try:
        num = int(val_str)
    except ValueError:
        return None, f"{label} must be a whole number."
    return (num, None) if low <= num <= high else (None, f"{label} must be between {low} and {high}.")


# validate all student fields and prevent duplicate student numbers (ignore=current student when editing)
def validate_student(code_txt, name_txt, cw_txts, exam_txt, ignore=None):
    errs = []
    code, err = parse_int(code_txt, MIN_CODE, MAX_CODE, "Student number")
    if err:
        errs.append(err)
    elif any(o is not ignore and o["code"] == code for o in students):
        dup = next(o for o in students if o is not ignore and o["code"] == code)
        errs.append(f"Student number {code} already belongs to {dup['name']}.")

    name = name_txt.strip()
    if not name:
        errs.append("Name cannot be empty.")
    elif "," in name:
        # commas break the simple comma-separated format in studentMarks.txt
        errs.append("Name cannot contain commas.")

    marks = []
    for i, txt in enumerate(cw_txts, 1):
        m, err = parse_int(txt, 0, MAX_CW, f"Coursework {i}")
        if err:
            errs.append(err)
        else:
            marks.append(m)

    exam, err = parse_int(exam_txt, 0, MAX_EXAM, "Exam mark")
    if err:
        errs.append(err)

    if errs:
        return None, errs
    return {"code": code, "name": name, "marks": marks, "exam": exam}, []


# parse one comma-separated line from studentMarks.txt into a student dict
def parse_line(line):
    parts = [p.strip() for p in line.split(",")]
    if len(parts) != 6:
        return None
    rec, errs = validate_student(parts[0], parts[1], parts[2:5], parts[5])
    return None if errs else rec


# load student records from rescources/studentMarks.txt on startup and warn if anything looks off
def load_students():
    students.clear()
    os.makedirs(RES_DIR, exist_ok=True)
    if not os.path.exists(DATA_PATH):
        messagebox.showwarning("File Not Found", f"Could not find {DATA_PATH}.\nA new file will be created on save.")
        return
    try:
        # utf-8-sig strips a BOM if the file was saved from notepad or excel
        with open(DATA_PATH, "r", encoding="utf-8-sig") as f:
            lines = [line.strip() for line in f if line.strip()]
    except (OSError, UnicodeDecodeError) as e:
        messagebox.showerror("Read Error", f"Could not read file:\n{e}")
        return
    if not lines:
        return

    notes = []
    # first line is normally the student count, but handle files without a count header too
    try:
        declared = int(lines[0])
        records = lines[1:]
    except ValueError:
        declared, records = None, lines
        notes.append("First line was not a count; all lines read as records.")

    skipped = 0
    for line in records:
        rec = parse_line(line)
        if rec:
            students.append(rec)
        else:
            skipped += 1

    if skipped:
        notes.append(f"{skipped} invalid or duplicate line(s) skipped.")
    if declared is not None and declared != len(students):
        notes.append(f"Header said {declared}, loaded {len(students)}. Count will update on save.")
    if notes:
        messagebox.showwarning("Data Notice", "\n\n".join(notes))


# write records safely using a temp file before replacing so data isnt lost on error
def save_students():
    os.makedirs(RES_DIR, exist_ok=True)
    tmp = DATA_PATH + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(f"{len(students)}\n")
            for s in students:
                row = [str(s["code"]), s["name"], *(str(m) for m in s["marks"]), str(s["exam"])]
                f.write(",".join(row) + "\n")
        os.replace(tmp, DATA_PATH)
        return True
    except OSError as e:
        messagebox.showerror("Save Error", f"Could not save studentMarks.txt:\n{e}")
        return False


# blend two hex colours smoothly (t from 0.0 to 1.0) for fades and row highlights
def mix_hex(c1, c2, t):
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(a, b))


# show a status message in the bottom bar and gently fade its colour back to neutral
def set_status(msg, color=ACCENT):
    global status_job
    if status_job:
        root.after_cancel(status_job)
    status_lbl.config(text=msg, fg=color)

    def step_fade(i=0):
        global status_job
        steps = 40
        status_lbl.config(fg=mix_hex(color, TOP_FG, i / steps))
        status_job = root.after(50, lambda: step_fade(i + 1)) if i < steps else None

    step_fade(0)


# briefly highlight a row in the table after adding or editing a student
def flash_row(tree, student):
    iid = str(student["code"])
    if not tree.exists(iid):
        return
    gtag = "g_" + grade_of(pct_of(student))
    tree.see(iid)

    def step_flash(i=0):
        steps = 30
        if i < steps:
            tree.tag_configure("flash", background=mix_hex(FLASH, CARD, i / steps))
            tree.item(iid, tags=(gtag, "flash"))
            root.after(40, lambda: step_flash(i + 1))
        else:
            tree.item(iid, tags=(gtag,))

    step_flash(0)


# reusable styled entry and button builders
def make_entry(parent, var, width):
    return tk.Entry(
        parent, textvariable=var, width=width, font=(FONT, 11), relief="flat", bg=FIELD, fg=FG,
        insertbackground=FG, highlightthickness=1, highlightbackground=BORDER, highlightcolor=ACCENT
    )


def make_btn(parent, text, cmd, bg=ACCENT, hover=ACCENT_HOVER):
    btn = tk.Button(
        parent, text=text, command=cmd, font=(FONT, 10, "bold"), fg="white", bg=bg,
        activebackground=hover, activeforeground="white", relief="flat", bd=0, padx=15, pady=7, cursor="hand2"
    )
    btn.bind("<Enter>", lambda e: btn.config(bg=hover))
    btn.bind("<Leave>", lambda e: btn.config(bg=bg))
    return btn


# searchable listbox used in lookup, edit and delete tabs
class StudentPicker(tk.Frame):
    def __init__(self, parent, on_select):
        super().__init__(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        self.on_select, self.shown, self.q_var = on_select, [], tk.StringVar()
        tk.Label(self, text="Filter by name or ID", font=(FONT, 10, "bold"), fg=FG, bg=CARD).pack(anchor="w", padx=14, pady=(14, 4))
        ent = make_entry(self, self.q_var, 28)
        ent.pack(fill="x", padx=14, ipady=5)
        ent.bind("<Return>", lambda e: self.pick_first())

        box = tk.Frame(self, bg=CARD)
        box.pack(fill="both", expand=True, padx=14, pady=10)
        sb = ttk.Scrollbar(box, orient="vertical")
        self.lb = tk.Listbox(
            box, font=(FONT, 10), width=30, activestyle="none", relief="flat", highlightthickness=0,
            bg=FIELD, fg=FG, selectbackground=ACCENT, selectforeground="white", exportselection=False, yscrollcommand=sb.set
        )
        sb.config(command=self.lb.yview)
        self.lb.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.lb.bind("<<ListboxSelect>>", lambda e: self.current() and self.on_select(self.current()))

        self.count_lbl = tk.Label(self, text="", font=(FONT, 9), fg=MUTED, bg=CARD)
        self.count_lbl.pack(anchor="w", padx=14, pady=(0, 12))
        self.q_var.trace_add("write", lambda *a: self.refresh())

    # rebuild filtered list while keeping current selection if still visible
    def refresh(self):
        prev = self.current()
        q = self.q_var.get().strip().lower()
        self.shown = [s for s in students if q in s["name"].lower() or q in str(s["code"])]
        self.lb.delete(0, "end")
        for i, s in enumerate(self.shown):
            self.lb.insert("end", f"{s['code']}  |  {s['name']}")
            if s is prev:
                self.lb.selection_set(i)
                self.lb.see(i)
        self.count_lbl.config(text=f"{len(self.shown)} / {len(students)} shown")

    def current(self):
        sel = self.lb.curselection()
        return self.shown[sel[0]] if sel else None

    # pressing Enter selects the top filtered match
    def pick_first(self):
        if not self.shown:
            set_status("No student matches that search.", ERR)
            return
        self.lb.selection_clear(0, "end")
        self.lb.selection_set(0)
        self.lb.see(0)
        self.on_select(self.shown[0])

    # programmatically clear filter and select a specific student
    def select_student(self, student):
        self.q_var.set("")
        self.refresh()
        for i, s in enumerate(self.shown):
            if s is student:
                self.lb.selection_clear(0, "end")
                self.lb.selection_set(i)
                self.lb.see(i)
                self.on_select(student)
                break


# summary card showing marks, rank, grade badge and animated percentage bar
class StudentCard(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=24, pady=20)
        self.student, self.anim_job = None, None
        top = tk.Frame(self, bg=CARD)
        top.pack(fill="x")
        left = tk.Frame(top, bg=CARD)
        left.pack(side="left", fill="x", expand=True)
        self.name_lbl = tk.Label(left, text="", font=(FONT, 18, "bold"), fg=FG, bg=CARD, anchor="w", justify="left", wraplength=310)
        self.name_lbl.pack(anchor="w")
        self.code_lbl = tk.Label(left, text="", font=(FONT, 10), fg=MUTED, bg=CARD)
        self.code_lbl.pack(anchor="w")
        self.badge = tk.Label(top, text="-", font=(FONT, 28, "bold"), fg="white", bg=MUTED, padx=14, pady=4)
        self.badge.pack(side="right")

        tk.Frame(self, bg=BORDER, height=1).pack(fill="x", pady=14)
        rows = tk.Frame(self, bg=CARD)
        rows.pack(fill="x")
        rows.grid_columnconfigure(0, weight=1)
        titles = (
            "Coursework 1 (out of 20)", "Coursework 2 (out of 20)", "Coursework 3 (out of 20)",
            "Coursework total (out of 60)", "Exam mark (out of 100)", "Overall score (out of 160)", "Class rank"
        )
        self.val_lbls = []
        for r, title in enumerate(titles):
            tk.Label(rows, text=title, font=(FONT, 10), fg=MUTED, bg=CARD, anchor="w").grid(row=r, column=0, sticky="w", pady=3)
            lbl = tk.Label(rows, text="-", font=(FONT, 10, "bold"), fg=FG, bg=CARD, anchor="e")
            lbl.grid(row=r, column=1, sticky="e", pady=3)
            self.val_lbls.append(lbl)

        pct_row = tk.Frame(self, bg=CARD)
        pct_row.pack(fill="x", pady=(16, 6))
        tk.Label(pct_row, text="Overall percentage", font=(FONT, 10, "bold"), fg=FG, bg=CARD).pack(side="left")
        self.pct_lbl = tk.Label(pct_row, text="0.0%", font=(FONT, 15, "bold"), fg=ACCENT, bg=CARD)
        self.pct_lbl.pack(side="right")

        # grade boundary lines at 40, 50, 60 and 70 percent
        self.cv = tk.Canvas(self, width=BAR_W, height=38, bg=CARD, highlightthickness=0)
        self.cv.pack(anchor="w")
        self.cv.create_rectangle(0, 0, BAR_W, BAR_H, fill=TRACK, outline="")
        self.fill_bar = self.cv.create_rectangle(0, 0, 0, BAR_H, fill=ACCENT, outline="")
        for b in (40, 50, 60, 70):
            x = BAR_W * b / 100
            self.cv.create_line(x, 0, x, BAR_H + 4, fill="#94a3b8")
            self.cv.create_text(x, BAR_H + 14, text=str(b), font=(FONT, 8), fill=MUTED)
        self.clear()

    def stop_anim(self):
        if self.anim_job:
            self.after_cancel(self.anim_job)
            self.anim_job = None

    def set_bar(self, pct, color):
        self.cv.coords(self.fill_bar, 0, 0, BAR_W * pct / 100, BAR_H)
        self.cv.itemconfig(self.fill_bar, fill=color)
        self.pct_lbl.config(text=f"{pct:.1f}%", fg=color)

    def clear(self, msg="Select a student"):
        self.stop_anim()
        self.student = None
        self.name_lbl.config(text=msg, fg=MUTED)
        self.code_lbl.config(text="")
        self.badge.config(text="-", bg=MUTED)
        for lbl in self.val_lbls:
            lbl.config(text="-")
        self.set_bar(0, ACCENT)

    def show(self, student, animate=True):
        self.stop_anim()
        self.student = student
        pct = pct_of(student)
        g = grade_of(pct)
        color = GRADE_COLORS[g]
        m = student["marks"]
        self.name_lbl.config(text=student["name"], fg=FG)
        self.code_lbl.config(text=f"ID #{student['code']}")
        self.badge.config(text=g, bg=color)
        vals = [f"{m[0]} / 20", f"{m[1]} / 20", f"{m[2]} / 20", f"{cw_sum(student)} / 60", f"{student['exam']} / 100", f"{total_pts(student)} / 160", f"{rank_of(student)} of {len(students)}"]
        for lbl, v in zip(self.val_lbls, vals):
            lbl.config(text=v)
        if not animate:
            self.set_bar(pct, color)
            return

        # cubic ease-out so the bar speeds up then settles smoothly
        def step(i=0):
            steps = 30
            ease = 1 - (1 - i / steps) ** 3
            self.set_bar(pct * ease, color)
            self.anim_job = self.after(20, lambda: step(i + 1)) if i < steps else None

        step(0)


# form helpers for adding and editing records
def make_form(parent):
    fvars = {}
    parent.grid_columnconfigure((0, 1), weight=1)
    for idx, (k, txt) in enumerate(FORM_FIELDS):
        r, c = (idx // 2) * 2, idx % 2
        tk.Label(parent, text=txt, font=(FONT, 10), fg=MUTED, bg=CARD).grid(row=r, column=c, sticky="w", padx=10, pady=(10, 3))
        v = tk.StringVar()
        make_entry(parent, v, 26).grid(row=r + 1, column=c, sticky="ew", padx=10, ipady=6)
        fvars[k] = v
    return fvars


def read_form(fvars, ignore=None):
    return validate_student(fvars["code"].get(), fvars["name"].get(), [fvars[k].get() for k in ("c1", "c2", "c3")], fvars["exam"].get(), ignore)


def fill_form(fvars, s):
    fvars["code"].set(str(s["code"]))
    fvars["name"].set(s["name"])
    for i, k in enumerate(("c1", "c2", "c3")):
        fvars[k].set(str(s["marks"][i]))
    fvars["exam"].set(str(s["exam"]))


def clear_form(fvars):
    for v in fvars.values():
        v.set("")


def show_errs(title, errs):
    messagebox.showerror(title, "\n".join(f"- {e}" for e in errs))
    set_status(errs[0], ERR)


def fill_tree(tree, items):
    tree.delete(*tree.get_children())
    for s in items:
        p = pct_of(s)
        g = grade_of(p)
        tree.insert("", "end", iid=str(s["code"]), values=(s["name"], s["code"], cw_sum(s), s["exam"], total_pts(s), f"{p:.1f}%", g), tags=("g_" + g,))


def make_table(parent):
    box = tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
    box.pack(fill="both", expand=True, padx=26, pady=(0, 10))
    tree = ttk.Treeview(box, columns=[c[0] for c in TABLE_COLS], show="headings", selectmode="browse")
    for cid, head, w, anc in TABLE_COLS:
        tree.heading(cid, text=head, anchor=anc)
        tree.column(cid, width=w, anchor=anc)
    sb = ttk.Scrollbar(box, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=sb.set)
    tree.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")
    for g, col in GRADE_COLORS.items():
        tree.tag_configure("g_" + g, foreground=col)
    return tree


# configure clam theme and strip default mappings so selection colours stay clean
def init_styles():
    st = ttk.Style()
    st.theme_use("clam")
    st.configure("Treeview", background=CARD, fieldbackground=CARD, foreground=FG, rowheight=32, borderwidth=0, font=(FONT, 10))
    st.configure("Treeview.Heading", background=TRACK, foreground=FG, font=(FONT, 10, "bold"), relief="flat", padding=7)
    base_bg = [x for x in st.map("Treeview", query_opt="background") if x[:2] != ("!disabled", "!selected")]
    base_fg = [x for x in st.map("Treeview", query_opt="foreground") if x[:2] != ("!disabled", "!selected")]
    st.map("Treeview", background=[("selected", "#e0f2fe")] + base_bg, foreground=[("selected", FG)] + base_fg)
    st.map("Treeview.Heading", background=[("active", BORDER)])
    st.configure("Card.TCheckbutton", background=CARD, foreground=FG, font=(FONT, 10))


# tab frame builder and navigation switcher
def make_view(name, title, sub):
    fr = tk.Frame(content, bg=BG)
    fr.grid(row=0, column=0, sticky="nsew")
    ban = tk.Frame(fr, bg=BG)
    ban.pack(fill="x", padx=26, pady=(18, 12))
    tk.Frame(ban, bg=ACCENT, width=4).pack(side="left", fill="y", padx=(0, 12))
    tbox = tk.Frame(ban, bg=BG)
    tbox.pack(side="left", fill="x")
    tk.Label(tbox, text=title, font=(FONT, 19, "bold"), fg=FG, bg=BG).pack(anchor="w")
    tk.Label(tbox, text=sub, font=(FONT, 10), fg=MUTED, bg=BG).pack(anchor="w")
    views[name] = fr
    return fr


def show_view(name):
    global current_view
    current_view = name
    views[name].tkraise()
    for k, b in nav_buttons.items():
        b.config(bg=ACCENT if k == name else TOP_BG, fg="white" if k == name else TOP_FG)
    if name in VIEW_HOOKS:
        VIEW_HOOKS[name]()


# refresh roster table, summary totals and grade counters
def refresh_roster():
    q = search_var.get().strip().lower()
    rows = [s for s in students if q in s["name"].lower() or q in str(s["code"])]
    fill_tree(roster_tree, rows)
    count_lbl.config(text=f"{len(rows)} / {len(students)} records")
    tot_lbl.config(text=f"Students: {len(students)}")
    avg_lbl.config(text=f"Class Avg: {avg_pct():.1f}%")
    counts = grade_counts()
    for g, chip in chips.items():
        chip.config(text=f"{g}: {counts[g]}")


# keep pickers, cards and forms in sync after changes
def sync_all():
    refresh_roster()
    for p in (find_picker, del_picker, upd_picker):
        p.refresh()
    for c in (find_card, del_card):
        if c.student is not None:
            c.show(c.student, animate=False) if c.student in students else c.clear()
    if upd_picker.current() is None:
        clear_form(upd_vars)


# jump to lookup tab when double-clicking a roster row
def on_row_double_click(e):
    if roster_tree.identify_region(e.x, e.y) != "cell" or not roster_tree.selection():
        return
    s = by_code(int(roster_tree.selection()[0]))
    if s:
        show_view("find")
        find_picker.select_student(s)


# display highest or lowest overall scorer (handles ties)
def show_extreme(key, highest):
    card = extreme_cards[key]
    word = "highest" if highest else "lowest"
    if not students:
        card.clear("No student records")
        set_status("There are no student records to display.", ERR)
        return
    target = (max if highest else min)(total_pts(s) for s in students)
    tied = [s for s in students if total_pts(s) == target]
    card.show(tied[0])
    if len(tied) == 1:
        set_status(f"{tied[0]['name']} holds the {word} score: {target} / 160.", OK)
    else:
        set_status(f"{len(tied)} tied for {word} score {target} / 160 ({', '.join(s['name'] for s in tied)}).", ACCENT)


# sort records for preview or save order back to file (rolls back if save fails)
def run_sort(save=False):
    col, order = sort_col_var.get(), sort_ord_var.get()
    ordered = sorted(students, key=SORT_KEYS[col], reverse=(order == "Descending"))
    fill_tree(sort_tree, ordered)
    sort_lbl.config(text=f"Sorted by {col.lower()} ({order.lower()})")
    if not save:
        set_status(f"Sorted by {col.lower()} ({order.lower()}).", ACCENT)
        return
    old = list(students)
    students[:] = ordered
    if save_students():
        sync_all()
        set_status(f"Sorted by {col.lower()} and saved to studentMarks.txt.", OK)
    else:
        students[:] = old


# add, edit and delete record actions (each rolls back memory if save_students fails)
def add_record():
    rec, errs = read_form(add_vars)
    if errs:
        show_errs("Cannot Add Student", errs)
        return
    students.append(rec)
    if not save_students():
        students.remove(rec)
        return
    clear_form(add_vars)
    sync_all()
    show_view("all")
    flash_row(roster_tree, rec)
    set_status(f"Added {rec['name']} ({rec['code']}) and saved.", OK)


def save_edit():
    s = upd_picker.current()
    if not s:
        messagebox.showwarning("No Student Selected", "Pick a student from the list first.")
        return
    upd, errs = read_form(upd_vars, ignore=s)
    if errs:
        show_errs("Cannot Update Student", errs)
        return
    old = {"code": s["code"], "name": s["name"], "marks": list(s["marks"]), "exam": s["exam"]}
    s.update(upd)
    if not save_students():
        s.update(old)
        return
    sync_all()
    show_view("all")
    flash_row(roster_tree, s)
    set_status(f"Updated {s['name']} and saved.", OK)


def delete_record():
    s = del_picker.current()
    if not s:
        messagebox.showwarning("No Student Selected", "Pick a student from the list first.")
        return
    if not messagebox.askyesno("Confirm Delete", f"Delete {s['name']} (ID #{s['code']})?\nThis cannot be undone."):
        set_status("Delete cancelled.", ACCENT)
        return
    idx = students.index(s)
    students.remove(s)
    if not save_students():
        students.insert(idx, s)
        return
    sync_all()
    set_status(f"Deleted {s['name']}. {len(students)} students remain.", OK)


# export class summary as formatted .txt or .csv spreadsheet
def build_txt():
    counts = grade_counts()
    top = max(students, key=total_pts)
    low = min(students, key=total_pts)
    stamp = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
    lines = [
        "STUDENT MARKS REPORT", f"Generated: {stamp}", "=" * REPORT_WIDTH,
        f"{'Code':<8}{'Name':<26}{'Coursework':>12}{'Exam':>8}{'Total':>8}{'Percent':>10}{'Grade':>7}",
        "-" * REPORT_WIDTH,
    ]
    for s in students:
        p = pct_of(s)
        lines.append(f"{s['code']:<8}{s['name']:<26}{cw_sum(s):>12}{s['exam']:>8}{total_pts(s):>8}{f'{p:.1f}%':>10}{grade_of(p):>7}")
    lines += [
        "-" * REPORT_WIDTH,
        f"Total students: {len(students)}",
        f"Average percentage: {avg_pct():.1f}%",
        f"Highest overall mark: {top['name']} ({total_pts(top)}/160)",
        f"Lowest overall mark: {low['name']} ({total_pts(low)}/160)",
        "Grade breakdown: " + "  ".join(f"{g}={c}" for g, c in counts.items()),
    ]
    return "\n".join(lines) + "\n"


def write_csv(path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Student Code", "Name", "Coursework Total (/60)", "Exam (/100)", "Total (/160)", "Percentage", "Grade"])
        for s in students:
            p = pct_of(s)
            w.writerow([s["code"], s["name"], cw_sum(s), s["exam"], total_pts(s), f"{p:.1f}", grade_of(p)])
        w.writerow([])
        w.writerow(["Total students", len(students)])
        w.writerow(["Average percentage", f"{avg_pct():.1f}"])
        for g, c in grade_counts().items():
            w.writerow([f"Grade {g}", c])


def export_report():
    if not students:
        messagebox.showinfo("Nothing To Export", "There are no student records to export.")
        return
    default = "student_report_" + datetime.date.today().strftime("%Y%m%d")
    path = filedialog.asksaveasfilename(
        title="Export Report", initialdir=SCRIPT_DIR, initialfile=default,
        defaultextension=".txt", filetypes=[("Text report", "*.txt"), ("CSV file", "*.csv")]
    )
    if not path:
        return
    try:
        if path.lower().endswith(".csv"):
            write_csv(path)
        else:
            with open(path, "w", encoding="utf-8") as f:
                f.write(build_txt())
    except OSError as e:
        messagebox.showerror("Export Failed", f"Could not write report:\n{e}")
        return
    set_status(f"Report exported to {path}", OK)
    messagebox.showinfo("Export Complete", f"Report saved to:\n{path}")


def quit_app():
    if messagebox.askyesno("Quit", "Are you sure you want to quit?"):
        root.destroy()


# main window setup, centering and icon
root = tk.Tk()
root.title("Student Marks Tracker")
root.minsize(1050, 650)
root.configure(bg=BG)
sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
root.geometry(f"1200x720+{(sw - 1200) // 2}+{max((sh - 720) // 2, 0)}")

# keep app_icon referenced so python doesnt garbage-collect the tkinter image
if os.path.exists(ICON_PATH):
    app_icon = ImageTk.PhotoImage(Image.open(ICON_PATH))
    root.iconphoto(False, app_icon)

init_styles()

# top navigation bar and quick action buttons
topbar = tk.Frame(root, bg=TOP_BG, height=54)
topbar.pack(side="top", fill="x")
topbar.pack_propagate(False)
tk.Label(topbar, text="MARKS TRACKER", font=(FONT, 13, "bold"), fg="#38bdf8", bg=TOP_BG).pack(side="left", padx=(18, 6))
tk.Label(topbar, text="|", font=(FONT, 13), fg=SEC_HOVER, bg=TOP_BG).pack(side="left", padx=4)
nav_strip = tk.Frame(topbar, bg=TOP_BG)
nav_strip.pack(side="left", fill="y", pady=10)

tk.Button(
    topbar, text="Quit", command=quit_app, font=(FONT, 10, "bold"), fg="white", bg="#991b1b",
    activebackground=DANGER_HOVER, activeforeground="white", relief="flat", bd=0, padx=12, pady=6, cursor="hand2"
).pack(side="right", padx=(6, 16), pady=10)
tk.Button(
    topbar, text="Export", command=export_report, font=(FONT, 10, "bold"), fg=FG, bg="#f59e0b",
    activebackground=AMBER_HOVER, activeforeground="white", relief="flat", bd=0, padx=12, pady=6, cursor="hand2"
).pack(side="right", padx=4, pady=10)

for key, caption in NAV_ITEMS:
    b = tk.Button(
        nav_strip, text=caption, command=lambda n=key: show_view(n), font=(FONT, 10, "bold"),
        fg=TOP_FG, bg=TOP_BG, activebackground=TOP_HOVER, activeforeground="white", relief="flat", bd=0, padx=11, pady=6, cursor="hand2"
    )
    b.pack(side="left", padx=2)
    b.bind("<Enter>", lambda e, n=key, btn=b: btn.config(bg=TOP_HOVER) if current_view != n else None)
    b.bind("<Leave>", lambda e, n=key, btn=b: btn.config(bg=TOP_BG) if current_view != n else None)
    nav_buttons[key] = b

# bottom status strip
bot = tk.Frame(root, bg=TOP_BG, height=30)
bot.pack(side="bottom", fill="x")
bot.pack_propagate(False)
status_lbl = tk.Label(bot, text="Ready", font=(FONT, 9), fg=TOP_FG, bg=TOP_BG, anchor="w", padx=16)
status_lbl.pack(side="left", fill="y")
tk.Label(bot, text="Ctrl + 1..8 tabs", font=(FONT, 9), fg=MUTED, bg=TOP_BG, padx=16).pack(side="right", fill="y")

# stacked tab container (all 8 views sit in grid cell 0,0 and tkraise swaps them)
content = tk.Frame(root, bg=BG)
content.pack(fill="both", expand=True)
content.grid_rowconfigure(0, weight=1)
content.grid_columnconfigure(0, weight=1)

# 1. Roster tab- to check student record and class averages
all_v = make_view("all", "Student Roster", "Search records, inspect class averages, and double-click a row")
bar = tk.Frame(all_v, bg=BG)
bar.pack(fill="x", padx=26, pady=(0, 10))
tk.Label(bar, text="Search:", font=(FONT, 10, "bold"), fg=FG, bg=BG).pack(side="left")
search_var = tk.StringVar()
make_entry(bar, search_var, 26).pack(side="left", padx=8, ipady=4)
count_lbl = tk.Label(bar, text="", font=(FONT, 9), fg=MUTED, bg=BG)
count_lbl.pack(side="left", padx=6)
make_btn(bar, "Export Report", export_report, AMBER, AMBER_HOVER).pack(side="right")

strip = tk.Frame(all_v, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
strip.pack(side="bottom", fill="x", padx=26, pady=(0, 18))
tot_lbl = tk.Label(strip, text="", font=(FONT, 10, "bold"), fg=FG, bg=CARD)
tot_lbl.pack(side="left", padx=(18, 16), pady=10)
avg_lbl = tk.Label(strip, text="", font=(FONT, 10, "bold"), fg=ACCENT, bg=CARD)
avg_lbl.pack(side="left", pady=10)
chip_box = tk.Frame(strip, bg=CARD)
chip_box.pack(side="right", padx=12)
chips = {}
for g, col in GRADE_COLORS.items():
    ch = tk.Label(chip_box, text=f"{g}: 0", font=(FONT, 9, "bold"), fg="white", bg=col, padx=10, pady=3)
    ch.pack(side="left", padx=3)
    chips[g] = ch

roster_tree = make_table(all_v)
roster_tree.bind("<Double-1>", on_row_double_click)
search_var.trace_add("write", lambda *a: refresh_roster())

# 2. Lookup tab- look up with name id or anyother deatils provided
find_v = make_view("find", "Student Lookup", "Pick a student on the right to view marks and grade breakdown")
find_split = tk.Frame(find_v, bg=BG)
find_split.pack(fill="both", expand=True, padx=26, pady=(0, 18))
find_card = StudentCard(find_split)
find_picker = StudentPicker(find_split, lambda s: (find_card.show(s), set_status(f"Viewing record for {s['name']}.")))
find_card.pack(side="left", anchor="n", padx=(0, 20))
find_picker.pack(side="left", fill="y")

# 3 & 4. Top and low mark tabs- to see the top marks and low marks easy and fast with grading as well
extreme_cards = {}
for k, t, sub in (("highest", "Top Score Spotlight", "Highest total"), ("lowest", "Lowest Score Spotlight", "Lowest total")):
    ev = make_view(k, t, sub)
    extreme_cards[k] = StudentCard(ev)
    extreme_cards[k].pack(anchor="nw", padx=26, pady=(0, 18))

# 5. Sort tab- sort according to makrs attendance and everything
sort_v = make_view("sort", "Sort Records", "Order students by mark category or name")
sbar = tk.Frame(sort_v, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
sbar.pack(fill="x", padx=26, pady=(0, 10))
tk.Label(sbar, text="Field", font=(FONT, 10, "bold"), fg=FG, bg=CARD).pack(side="left", padx=(14, 6), pady=10)
sort_col_var = tk.StringVar(value="Overall score")
ttk.Combobox(sbar, textvariable=sort_col_var, values=list(SORT_KEYS), state="readonly", width=16).pack(side="left")
tk.Label(sbar, text="Direction", font=(FONT, 10, "bold"), fg=FG, bg=CARD).pack(side="left", padx=(16, 6))
sort_ord_var = tk.StringVar(value="Descending")
ttk.Combobox(sbar, textvariable=sort_ord_var, values=("Ascending", "Descending"), state="readonly", width=12).pack(side="left")
sort_save_var = tk.BooleanVar(value=False)
ttk.Checkbutton(sbar, text="Save order to studentMarks.txt", variable=sort_save_var, style="Card.TCheckbutton").pack(side="left", padx=18)
make_btn(sbar, "Run Sort", lambda: run_sort(sort_save_var.get())).pack(side="right", padx=14, pady=7)
sort_lbl = tk.Label(sort_v, text="", font=(FONT, 9), fg=MUTED, bg=BG, anchor="w")
sort_lbl.pack(fill="x", padx=28, pady=(0, 6))
sort_tree = make_table(sort_v)

# 6. Add student- tab u can add student and their details
add_v = make_view("add", "New Student Entry", "Enter marks and student details to append a record")
acard = tk.Frame(add_v, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
acard.pack(anchor="nw", padx=26, pady=(0, 18))
aform = tk.Frame(acard, bg=CARD)
aform.pack(padx=20, pady=(10, 6))
add_vars = make_form(aform)
arow = tk.Frame(acard, bg=CARD)
arow.pack(fill="x", padx=30, pady=(8, 20))
make_btn(arow, "Save Record", add_record, OK, "#166534").pack(side="left")
make_btn(arow, "Clear", lambda: clear_form(add_vars), SEC, SEC_HOVER).pack(side="left", padx=10)

# 7. Delete student tab- delete student data and history
del_v = make_view("delete", "Remove Record", "Choose a student to review before deleting")
dbody = tk.Frame(del_v, bg=BG)
dbody.pack(fill="both", expand=True, padx=26, pady=(0, 18))
del_picker = StudentPicker(dbody, lambda s: del_card.show(s))
dright = tk.Frame(dbody, bg=BG)
del_card = StudentCard(dright)
del_picker.pack(side="left", fill="y", padx=(0, 20))
dright.pack(side="left", anchor="n")
del_card.pack(anchor="w")
make_btn(dright, "Delete Record", delete_record, ERR, DANGER_HOVER).pack(anchor="w", pady=12)

# 8. Edit student tab- pick a student and update their details or marks
upd_v = make_view("update", "Edit Record", "Select a student from the list to modify marks or details")
ubody = tk.Frame(upd_v, bg=BG)
ubody.pack(fill="both", expand=True, padx=26, pady=(0, 18))
upd_picker = StudentPicker(ubody, lambda s: (fill_form(upd_vars, s), set_status(f"Editing {s['name']}. Click Save Changes to apply.")))
ucard = tk.Frame(ubody, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
tk.Label(ucard, text="Student Details & Marks", font=(FONT, 12, "bold"), fg=FG, bg=CARD).pack(anchor="w", padx=30, pady=(16, 0))
uform = tk.Frame(ucard, bg=CARD)
uform.pack(padx=20, pady=(0, 6))
upd_vars = make_form(uform)
urow = tk.Frame(ucard, bg=CARD)
urow.pack(fill="x", padx=30, pady=(8, 20))
make_btn(urow, "Save Changes", save_edit, OK, "#166534").pack(side="left")
make_btn(urow, "Reset", lambda: (fill_form(upd_vars, upd_picker.current()), set_status("Form reset.")) if upd_picker.current() else clear_form(upd_vars), SEC, SEC_HOVER).pack(side="left", padx=10)
upd_picker.pack(side="left", fill="y", padx=(0, 20))
ucard.pack(side="left", anchor="n")

# tab refresh callbacks and keyboard shortcuts
VIEW_HOOKS = {
    "all": lambda: (refresh_roster(), set_status(f"Showing {len(students)} records. Double-click a row to inspect.")),
    "find": find_picker.refresh,
    "highest": lambda: show_extreme("highest", True),
    "lowest": lambda: show_extreme("lowest", False),
    "sort": lambda: run_sort(False),
    "delete": del_picker.refresh,
    "update": upd_picker.refresh,
}

# bind Ctrl+1 through Ctrl+8 to switch tabs quickly
for idx, (k, _) in enumerate(NAV_ITEMS, 1):
    root.bind(f"<Control-Key-{idx}>", lambda e, n=k: show_view(n))

root.protocol("WM_DELETE_WINDOW", quit_app)

# startup sequence: load file, sync widgets, open roster and show status
load_students()
sync_all()
show_view("all")
set_status(f"Loaded {len(students)} records from {DATA_PATH}")
root.mainloop()