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
        ]:
            tk.Button(
                sidebar, text=text, command=cmd, fg="#e2e8f0", bg="#1e293b",
                activebackground="#2563eb", activeforeground="white",
                relief="flat", bd=0, anchor="w", padx=16, pady=10, font=("Segoe UI", 10)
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

    def show_all(self):
        self.clear_content()
        tk.Label(self.content, text="All Student Records", font=("Segoe UI", 16, "bold"), bg="#f1f5f9").pack(anchor="w")

        top = tk.Frame(self.content, bg="#f1f5f9")
        top.pack(fill="x", pady=8)
        tk.Label(top, text="Search:", bg="#f1f5f9", font=("Segoe UI", 10)).pack(side="left")
        search_var = tk.StringVar()
        tk.Entry(top, textvariable=search_var, width=25, font=("Segoe UI", 10)).pack(side="left", padx=8)

        cols = ("name", "code", "cw", "exam", "pct", "grade")
        tree = ttk.Treeview(self.content, columns=cols, show="headings", height=12)
        for col, title, w in [
            ("name", "Name", 200), ("code", "Code", 90), ("cw", "Coursework", 110),
            ("exam", "Exam", 90), ("pct", "Percentage", 100), ("grade", "Grade", 70)
        ]:
            tree.heading(col, text=title)
            tree.column(col, width=w, anchor="center" if col != "name" else "w")
        tree.pack(fill="both", expand=True)

        def fill(*_):
            tree.delete(*tree.get_children())
            q = search_var.get().strip().lower()
            for s in self.students:
                if not q or q in s["name"].lower() or q in str(s["code"]):
                    pct = percentage(s)
                    tree.insert("", "end", values=(s["name"], s["code"], f"{sum(s['cw'])}/60", f"{s['exam']}/100", f"{pct:.1f}%", grade(pct)))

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


if __name__ == "__main__":
    root = tk.Tk()
    StudentApp(root)
    root.mainloop()