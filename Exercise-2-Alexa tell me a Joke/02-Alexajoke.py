from tkinter import *
from tkinter import messagebox
from PIL import Image, ImageTk
import os
import random

root = Tk()
root.title("Alexa Tell Me A Joke")
root.geometry("1280x720")
root.minsize(960, 540)

script_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(script_dir)

jokes_file = "randomJokes.txt"
bg_file = "BGAlexa.png"
icon_file = "clown.png"

pink_bg = "#ecd6d4"
red_fg = "#8b0000"
red_hover = "#a61c1c"
dark_red = "#5c0000"
dark_red_hover = "#7a0a0a"
disabled_bg = "#d9b9b6"
disabled_fg = "#f5e6e4"
outline_fg = "#fff7f6"

font_family = "Georgia"
star_font = "Segoe UI Symbol"
type_delay = 25

jokes = []
current_joke = None
last_index = None
jokes_told = 0
punchline_shown = False
typing_id = None
fullscreen = False
ratings = {}

bg_raw = None
bg_photo = None
app_icon = None
last_win_size = (0, 0)
button_items = []
star_buttons = []
punchline_outline = []


def search_dirs():
    return [
        script_dir,
        os.path.join(script_dir, "Resources"),
        os.path.join(script_dir, "resources"),
        os.path.join(parent_dir, "A1 - Resources"),
        os.path.join(parent_dir, "Resources"),
        os.path.join(parent_dir, "resources"),
    ]


def get_asset_path(filename):
    for folder in search_dirs():
        full_path = os.path.join(folder, filename)
        if os.path.exists(full_path):
            return full_path
    return None


def set_window_icon():
    global app_icon
    path = get_asset_path(icon_file)
    if path is None:
        return
    try:
        img = Image.open(path)
        app_icon = ImageTk.PhotoImage(img)
        root.iconphoto(False, app_icon)
    except Exception:
        pass


def load_jokes():
    path = get_asset_path(jokes_file)
    if path is None:
        messagebox.showerror(
            "File Not Found",
            "Could not find " + jokes_file + ".\n\nChecked:\n" + "\n".join(search_dirs())
        )
        return []

    joke_list = []
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if "?" not in line:
                    continue
                setup, punchline = line.split("?", 1)
                setup = setup.strip() + "?"
                punchline = punchline.strip()
                if setup != "?" and punchline:
                    joke_list.append((setup, punchline))
    except Exception as err:
        messagebox.showerror("Error", "Could not read jokes:\n" + str(err))
        return []

    if not joke_list:
        messagebox.showwarning("Empty", "No valid jokes found in " + jokes_file)
    return joke_list


def load_bg():
    global bg_raw
    path = get_asset_path(bg_file)
    if path is None:
        messagebox.showwarning(
            "Missing Image",
            "Could not find " + bg_file + " in a Resources folder."
        )
        return
    try:
        bg_raw = Image.open(path).convert("RGB")
    except Exception as err:
        messagebox.showwarning("Image Error", "Could not load background:\n" + str(err))


def update_bg(w, h):
    global bg_photo
    if bg_raw is None:
        return
    resized = bg_raw.resize((w, h), Image.LANCZOS)
    bg_photo = ImageTk.PhotoImage(resized)
    canvas.itemconfig(bg_item, image=bg_photo)


def pick_joke():
    global last_index
    if len(jokes) == 1:
        last_index = 0
        return jokes[0]

    idx = random.randrange(len(jokes))
    while idx == last_index:
        idx = random.randrange(len(jokes))

    last_index = idx
    return jokes[idx]


def cancel_typing():
    global typing_id
    if typing_id is not None:
        root.after_cancel(typing_id)
        typing_id = None


def set_punchline(text):
    canvas.itemconfig(punchline_item, text=text)
    for item in punchline_outline:
        canvas.itemconfig(item, text=text)


def animate_text(item, text, i=0, punchline=False):
    global typing_id
    part = text[:i]
    if punchline:
        set_punchline(part)
    else:
        canvas.itemconfig(item, text=part)

    if i < len(text):
        typing_id = root.after(type_delay, animate_text, item, text, i + 1, punchline)
    else:
        typing_id = None


def update_counter():
    canvas.itemconfig(counter_item, text="Jokes told: " + str(jokes_told))


def update_ratings():
    score = ratings.get(last_index)

    for num, btn in enumerate(star_buttons, start=1):
        if score is not None and num <= score:
            btn.config(text="★")
        else:
            btn.config(text="☆")

    if current_joke is None:
        msg = "Tell a joke first, then rate it"
    elif score is None:
        msg = "Not rated yet"
    else:
        msg = "You rated this joke " + str(score) + "/5"

    if ratings:
        avg = sum(ratings.values()) / len(ratings)
        msg += "\nAverage rating: " + format(avg, ".1f") + " from " + str(len(ratings)) + " joke(s)"

    canvas.itemconfig(rating_msg_item, text=msg)


def toggle_btn(btn, active):
    if active:
        btn.config(state="normal", bg=red_fg, fg=pink_bg)
    else:
        btn.config(state="disabled", bg=disabled_bg, fg=disabled_fg)


def tell_joke(event=None):
    global current_joke, jokes_told, punchline_shown
    if not jokes:
        messagebox.showinfo("No Jokes", "No jokes available to tell.")
        return

    cancel_typing()
    current_joke = pick_joke()
    jokes_told += 1
    punchline_shown = False

    set_punchline("")
    animate_text(setup_item, current_joke[0], 0, False)

    toggle_btn(punchline_btn, True)
    toggle_btn(next_btn, True)
    for btn in star_buttons:
        toggle_btn(btn, True)

    update_counter()
    update_ratings()


def show_punchline(event=None):
    global punchline_shown
    if current_joke is None:
        messagebox.showinfo("Hold on", "Ask Alexa for a joke first!")
        return
    if punchline_shown:
        return

    cancel_typing()
    punchline_shown = True
    canvas.itemconfig(setup_item, text=current_joke[0])
    animate_text(punchline_item, current_joke[1], 0, True)
    toggle_btn(punchline_btn, False)


def next_joke(event=None):
    if current_joke is None:
        messagebox.showinfo("Hold on", "Ask Alexa for a joke first!")
        return
    tell_joke()


def rate_joke(score):
    if current_joke is None:
        messagebox.showinfo("Hold on", "Ask Alexa for a joke first, then rate it!")
        return
    ratings[last_index] = score
    update_ratings()


def toggle_fullscreen(event=None):
    global fullscreen
    fullscreen = not fullscreen
    root.attributes("-fullscreen", fullscreen)
    if fullscreen:
        fullscreen_btn.config(text="Exit Full Screen")
    else:
        fullscreen_btn.config(text="Full Screen")


def exit_fullscreen(event=None):
    if fullscreen:
        toggle_fullscreen()


def quit_app(event=None):
    if messagebox.askyesno("Quit", "Are you sure you want to quit?"):
        cancel_typing()
        root.destroy()


def add_hover(btn, normal_bg, hover_bg):
    def on_enter(event):
        if str(btn["state"]) == "normal":
            btn.config(bg=hover_bg)

    def on_leave(event):
        if str(btn["state"]) == "normal":
            btn.config(bg=normal_bg)

    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)


def make_btn(text, cmd, rx, ry, rw, rh, bg_col=red_fg, hover_col=red_hover, outline=False):
    btn = Button(
        canvas,
        text=text,
        command=cmd,
        bg=bg_col,
        fg=pink_bg,
        activebackground=hover_col,
        activeforeground=pink_bg,
        disabledforeground=disabled_fg,
        relief="flat",
        bd=0,
        highlightthickness=2 if outline else 0,
        highlightbackground=outline_fg,
        highlightcolor=outline_fg,
        cursor="hand2"
    )
    win_id = canvas.create_window(0, 0, window=btn)
    button_items.append((win_id, btn, rx, ry, rw, rh))
    add_hover(btn, bg_col, hover_col)
    return btn


def layout_ui(w, h):
    big_sz = max(12, int(h / 32))
    med_sz = max(10, int(h / 48))
    sm_sz = max(8, int(h / 62))
    btn_sz = max(9, int(h / 58))
    star_sz = max(12, int(h / 36))

    lx = w * 0.275
    rx = w * 0.73
    wrap = int(w * 0.36)
    py = h * 0.55

    canvas.coords(setup_item, lx, h * 0.30)
    canvas.itemconfig(setup_item, font=(font_family, big_sz, "bold"), width=wrap)

    shifts = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    for item, (dx, dy) in zip(punchline_outline, shifts):
        canvas.coords(item, lx + dx, py + dy)
        canvas.itemconfig(item, font=(font_family, big_sz, "bold italic"), width=wrap)

    canvas.coords(punchline_item, lx, py)
    canvas.itemconfig(punchline_item, font=(font_family, big_sz, "bold italic"), width=wrap)

    canvas.coords(counter_item, lx, h * 0.79)
    canvas.itemconfig(counter_item, font=(font_family, med_sz, "bold"))

    canvas.coords(shortcut_item, lx, h * 0.855)
    canvas.itemconfig(shortcut_item, font=(font_family, sm_sz), width=wrap)

    canvas.coords(rating_title_item, rx, h * 0.69)
    canvas.itemconfig(rating_title_item, font=(font_family, med_sz, "bold"))

    canvas.coords(rating_msg_item, rx, h * 0.855)
    canvas.itemconfig(rating_msg_item, font=(font_family, sm_sz))

    for win_id, btn, bx, by, bw, bh in button_items:
        canvas.coords(win_id, bx * w, by * h)
        canvas.itemconfig(win_id, width=int(bw * w), height=int(bh * h))
        if btn in star_buttons:
            btn.config(font=(star_font, star_sz))
        else:
            btn.config(font=(font_family, btn_sz, "bold"))


def handle_resize(event):
    global last_win_size
    size = (event.width, event.height)
    if size == last_win_size or event.width < 50 or event.height < 50:
        return
    last_win_size = size
    update_bg(event.width, event.height)
    layout_ui(event.width, event.height)


def center_window(w, h):
    x = (root.winfo_screenwidth() - w) // 2
    y = (root.winfo_screenheight() - h) // 2
    root.geometry(f"{w}x{h}+{x}+{max(y, 0)}")


center_window(1280, 720)
set_window_icon()

canvas = Canvas(root, bg=pink_bg, highlightthickness=0)
canvas.pack(fill="both", expand=True)

bg_item = canvas.create_image(0, 0, anchor="nw")

setup_item = canvas.create_text(
    0, 0,
    text="Press the button and I will tell you a joke!",
    fill=red_fg,
    anchor="n",
    justify="center"
)

for _ in range(4):
    outline_item = canvas.create_text(
        0, 0,
        text="",
        fill=outline_fg,
        anchor="n",
        justify="center"
    )
    punchline_outline.append(outline_item)

punchline_item = canvas.create_text(
    0, 0,
    text="",
    fill=dark_red,
    anchor="n",
    justify="center"
)

counter_item = canvas.create_text(
    0, 0,
    text="Jokes told: 0",
    fill=red_fg,
    anchor="center"
)

shortcut_item = canvas.create_text(
    0, 0,
    text="Enter = joke  |  P = punchline  |  N = next  |  1-5 = rate  |  F11 = full screen  |  Q = quit",
    fill=red_fg,
    anchor="center",
    justify="center"
)

rating_title_item = canvas.create_text(
    0, 0,
    text="Rate this joke",
    fill=red_fg,
    anchor="center"
)

rating_msg_item = canvas.create_text(
    0, 0,
    text="Tell a joke first, then rate it",
    fill=dark_red,
    anchor="center",
    justify="center"
)

alexa_btn = make_btn("Alexa tell me a Joke", tell_joke, 0.73, 0.33, 0.30, 0.065)
punchline_btn = make_btn("Show Punchline", show_punchline, 0.73, 0.42, 0.30, 0.065)
next_btn = make_btn("Next Joke", next_joke, 0.73, 0.51, 0.30, 0.065, outline=True)
fullscreen_btn = make_btn("Full Screen", toggle_fullscreen, 0.6525, 0.60, 0.145, 0.065)
quit_btn = make_btn("Quit", quit_app, 0.8075, 0.60, 0.145, 0.065, dark_red, dark_red_hover)

for star_num in range(1, 6):
    star_btn = make_btn(
        "☆",
        lambda val=star_num: rate_joke(val),
        0.73 + (star_num - 3) * 0.056,
        0.765,
        0.05,
        0.07
    )
    star_buttons.append(star_btn)

toggle_btn(punchline_btn, False)
toggle_btn(next_btn, False)
for star_btn in star_buttons:
    toggle_btn(star_btn, False)

canvas.bind("<Configure>", handle_resize)
root.protocol("WM_DELETE_WINDOW", quit_app)

root.bind("<Return>", tell_joke)
root.bind("<p>", show_punchline)
root.bind("<n>", next_joke)
root.bind("<q>", quit_app)
root.bind("<F11>", toggle_fullscreen)
root.bind("<f>", toggle_fullscreen)
root.bind("<Escape>", exit_fullscreen)
for star_num in range(1, 6):
    root.bind(f"<Key-{star_num}>", lambda event, val=star_num: rate_joke(val))

load_bg()
jokes = load_jokes()
if not jokes:
    toggle_btn(alexa_btn, False)
    canvas.itemconfig(setup_item, text="No jokes available.")

root.mainloop()