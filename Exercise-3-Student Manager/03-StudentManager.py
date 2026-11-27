import os
import tkinter as tk
from tkinter import messagebox, ttk

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "studentMarks.txt")


def load_students(path):
    records = []
    if not os.path.exists(path):
        messagebox.showwarning("Missing File", f"Could not find {path}")
        return records
    with open(path, "r", encoding="utf-8") as f:
        lines = [line.strip() for line in f if line.strip()]
    for line in lines[1:]:
        parts = [p.strip() for p in line.split(",")]
        if len(parts) == 6:
            records.append({
                "code": int(parts[0]),
                "name": parts[1],
                "cw": [int(parts[2]), int(parts[3]), int(parts[4])],
                "exam": int(parts[5]),
            })
    return records


def save_students(path, records):
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"{len(records)}\n")
        for s in records:
            f.write(f"{s['code']},{s['name']},{s['cw'][0]},{s['cw'][1]},{s['cw'][2]},{s['exam']}\n")


def total_score(s):
    return sum(s["cw"]) + s["exam"]


def percentage(s):
    return (total_score(s) / 160) * 100


def grade(pct):
    if pct >= 70:
        return "A"
    if pct >= 60:
        return "B"
    if pct >= 50:
        return "C"
    if pct >= 40:
        return "D"
    return "F"


class StudentApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Student Manager")
        self.root.geometry("980x580")
        self.root.configure(bg="#f1f5f9")
        self.students = load_students(DATA_FILE)
        self.bar_job = None

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", rowheight=28, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))

        sidebar = tk.Frame(root, bg="#1e293b", width=190)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        tk.Label(sidebar, text="Student Manager", fg="white", bg="#1e293b", font=("Segoe UI", 13, "bold")).pack(pady=(20, 14))

        for text, cmd in [
            ("1. All Students", self.show_all),
            ("2. Find Student", self.show_find),
            ("3. Highest Score", lambda: self.show_extreme(True)),
            ("4. Lowest Score", lambda: self.show_extreme(False)),
            ("5. Sort Records", self.show_sort),
            ("6. Add Student", self.show_add),
        ]:
            tk.Button(
                sidebar, text=text, command=cmd, fg="#e2e8f0", bg="#1e293b",
                activebackground="#2563eb", activeforeground="white",
                relief="flat", bd=0, anchor="w", padx=16, pady=9, font=("Segoe UI", 10)
            ).pack(fill="x")

        self.content = tk.Frame(root, bg="#f1f5f9", padx=20, pady=18)
        self.content.pack(side="left", fill="both", expand=True)

        self.status = tk.Label(root, text=f"Loaded {len(self.students)} students", bg="white", fg="#475569", anchor="w", padx=14, pady=6)
        self.status.pack(side="bottom", fill="x")

        self.show_all()

    def clear_content(self):
        if self.bar_job:
            self.root.after_cancel(self.bar_job)
            self.bar_job = None
        for widget in self.content.winfo_children():
            widget.destroy()

    def make_table(self, parent, rows_data):
        cols = ("name", "code", "cw", "exam", "pct", "grade")
        tree = ttk.Treeview(parent, columns=cols, show="headings", height=11)
        for col, title, w in [
            ("name", "Name", 200), ("code", "Code", 90), ("cw", "Coursework", 110),
            ("exam", "Exam", 90), ("pct", "Percentage", 100), ("grade", "Grade", 70)
        ]:
            tree.heading(col, text=title)
            tree.column(col, width=w, anchor="center" if col != "name" else "w")
        tree.pack(fill="both", expand=True)
        for s in rows_data:
            pct = percentage(s)
            tree.insert("", "end", values=(s["name"], s["code"], f"{sum(s['cw'])}/60", f"{s['exam']}/100", f"{pct:.1f}%", grade(pct)))
        return tree

    def show_all(self):
        self.clear_content()
        tk.Label(self.content, text="All Student Records", font=("Segoe UI", 16, "bold"), bg="#f1f5f9").pack(anchor="w")

        top = tk.Frame(self.content, bg="#f1f5f9")
        top.pack(fill="x", pady=8)
        tk.Label(top, text="Search:", bg="#f1f5f9", font=("Segoe UI", 10)).pack(side="left")
        search_var = tk.StringVar()
        tk.Entry(top, textvariable=search_var, width=25, font=("Segoe UI", 10)).pack(side="left", padx=8)

        holder = tk.Frame(self.content, bg="#f1f5f9")
        holder.pack(fill="both", expand=True)

        def fill(*_):
            for w in holder.winfo_children():
                w.destroy()
            q = search_var.get().strip().lower()
            filtered = [s for s in self.students if not q or q in s["name"].lower() or q in str(s["code"])]
            self.make_table(holder, filtered)

        search_var.trace_add("write", fill)
        fill()

        avg = sum(percentage(s) for s in self.students) / len(self.students) if self.students else 0
        tk.Label(
            self.content,
            text=f"Students: {len(self.students)}   |   Average Percentage: {avg:.1f}%",
            bg="white", font=("Segoe UI", 10, "bold"), padx=14, pady=10
        ).pack(fill="x", pady=(10, 0))

    def make_card(self, parent, s):
        card = tk.Frame(parent, bg="white", padx=22, pady=18)
        card.pack(anchor="nw")
        pct = percentage(s)
        g = grade(pct)

        tk.Label(card, text=s["name"], font=("Segoe UI", 16, "bold"), bg="white").pack(anchor="w")
        tk.Label(card, text=f"Code: {s['code']}   |   Grade: {g}", font=("Segoe UI", 11, "bold"), fg="#2563eb", bg="white").pack(anchor="w", pady=(2, 10))
        tk.Label(card, text=f"Coursework: {sum(s['cw'])} / 60 ({s['cw']})", font=("Segoe UI", 10), bg="white").pack(anchor="w")
        tk.Label(card, text=f"Exam: {s['exam']} / 100", font=("Segoe UI", 10), bg="white").pack(anchor="w")
        tk.Label(card, text=f"Overall: {total_score(s)} / 160 ({pct:.1f}%)", font=("Segoe UI", 10, "bold"), bg="white").pack(anchor="w", pady=(0, 10))

        canvas = tk.Canvas(card, width=320, height=16, bg="#e2e8f0", highlightthickness=0)
        canvas.pack(anchor="w")
        bar = canvas.create_rectangle(0, 0, 0, 16, fill="#2563eb", outline="")

        def step_bar(step=0):
            prog = min(step / 15, 1.0)
            canvas.coords(bar, 0, 0, int(320 * (pct / 100) * prog), 16)
            if step < 15:
                self.bar_job = self.root.after(20, step_bar, step + 1)

        step_bar()

    def show_find(self):
        self.clear_content()
        tk.Label(self.content, text="Individual Student Record", font=("Segoe UI", 16, "bold"), bg="#f1f5f9").pack(anchor="w", pady=(0, 10))
        if not self.students:
            return

        row = tk.Frame(self.content, bg="#f1f5f9")
        row.pack(fill="both", expand=True)

        lb = tk.Listbox(row, width=28, height=18, font=("Segoe UI", 10))
        lb.pack(side="left", fill="y", padx=(0, 16))
        for s in self.students:
            lb.insert("end", f"{s['code']} - {s['name']}")

        holder = tk.Frame(row, bg="#f1f5f9")
        holder.pack(side="left", fill="both", expand=True)

        def on_pick(_=None):
            sel = lb.curselection()
            idx = sel[0] if sel else 0
            for w in holder.winfo_children():
                w.destroy()
            self.make_card(holder, self.students[idx])

        lb.bind("<<ListboxSelect>>", on_pick)
        lb.selection_set(0)
        on_pick()

    def show_extreme(self, highest):
        self.clear_content()
        title = "Highest Total Score" if highest else "Lowest Total Score"
        tk.Label(self.content, text=title, font=("Segoe UI", 16, "bold"), bg="#f1f5f9").pack(anchor="w", pady=(0, 10))
        if not self.students:
            return
        target = max(self.students, key=total_score) if highest else min(self.students, key=total_score)
        self.make_card(self.content, target)

    def show_sort(self):
        self.clear_content()
        tk.Label(self.content, text="Sort Student Records", font=("Segoe UI", 16, "bold"), bg="#f1f5f9").pack(anchor="w", pady=(0, 10))

        bar = tk.Frame(self.content, bg="#f1f5f9")
        bar.pack(fill="x", pady=(0, 10))

        field_var = tk.StringVar(value="Total")
        order_var = tk.StringVar(value="Descending")

        ttk.Combobox(bar, textvariable=field_var, values=["Total", "Name", "Coursework", "Exam"], state="readonly", width=14).pack(side="left", padx=(0, 8))
        ttk.Combobox(bar, textvariable=order_var, values=["Ascending", "Descending"], state="readonly", width=14).pack(side="left", padx=(0, 8))

        holder = tk.Frame(self.content, bg="#f1f5f9")
        holder.pack(fill="both", expand=True)

        keys = {
            "Total": total_score,
            "Name": lambda s: s["name"].lower(),
            "Coursework": lambda s: sum(s["cw"]),
            "Exam": lambda s: s["exam"],
        }

        def apply_sort():
            for w in holder.winfo_children():
                w.destroy()
            rev = order_var.get() == "Descending"
            ordered = sorted(self.students, key=keys[field_var.get()], reverse=rev)
            self.make_table(holder, ordered)
            self.status.config(text=f"Sorted by {field_var.get()} ({order_var.get()})")

        tk.Button(bar, text="Sort", command=apply_sort, bg="#2563eb", fg="white", relief="flat", padx=14, pady=4).pack(side="left")
        apply_sort()

    def show_add(self):
        self.clear_content()
        tk.Label(self.content, text="Add Student Record", font=("Segoe UI", 16, "bold"), bg="#f1f5f9").pack(anchor="w", pady=(0, 10))

        form = tk.Frame(self.content, bg="white", padx=20, pady=18)
        form.pack(anchor="nw")

        fields = [
            ("Student Code (1000-9999):", tk.StringVar()),
            ("Student Name:", tk.StringVar()),
            ("Coursework 1 (0-20):", tk.StringVar()),
            ("Coursework 2 (0-20):", tk.StringVar()),
            ("Coursework 3 (0-20):", tk.StringVar()),
            ("Exam Mark (0-100):", tk.StringVar()),
        ]

        for idx, (label, var) in enumerate(fields):
            tk.Label(form, text=label, bg="white", font=("Segoe UI", 10)).grid(row=idx, column=0, sticky="w", pady=5, padx=(0, 12))
            tk.Entry(form, textvariable=var, width=24, font=("Segoe UI", 10)).grid(row=idx, column=1, pady=5)

        def submit():
            try:
                code = int(fields[0][1].get().strip())
                name = fields[1][1].get().strip()
                cw1 = int(fields[2][1].get().strip())
                cw2 = int(fields[3][1].get().strip())
                cw3 = int(fields[4][1].get().strip())
                exam = int(fields[5][1].get().strip())
            except ValueError:
                messagebox.showerror("Invalid Input", "Enter valid numbers for code and marks.")
                return

            if not name or not (1000 <= code <= 9999):
                messagebox.showerror("Invalid Input", "Name is required and code must be 1000-9999.")
                return
            if not all(0 <= m <= 20 for m in (cw1, cw2, cw3)) or not (0 <= exam <= 100):
                messagebox.showerror("Invalid Input", "Coursework must be 0-20 and exam must be 0-100.")
                return

            self.students.append({"code": code, "name": name, "cw": [cw1, cw2, cw3], "exam": exam})
            save_students(DATA_FILE, self.students)
            self.status.config(text=f"Added {name} and saved to studentMarks.txt")
            messagebox.showinfo("Saved", f"Added {name} to studentMarks.txt")
            self.show_all()

        tk.Button(form, text="Save Student", command=submit, bg="#2563eb", fg="white", relief="flat", padx=16, pady=6).grid(row=len(fields), column=1, sticky="e", pady=(12, 0))


if __name__ == "__main__":
    root = tk.Tk()
    StudentApp(root)
    root.mainloop()