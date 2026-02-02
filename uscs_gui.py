import csv
import math
import tkinter as tk
from tkinter import filedialog, messagebox

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

sieve_data = []


def add_row():
    try:
        size = float(entry_size.get())
        finer = float(entry_finer.get())
        if not (0 <= finer <= 100):
            raise ValueError
        sieve_data.append((size, finer))
        sieve_data.sort(key=lambda x: x[0], reverse=True)
        refresh_listbox()
        entry_size.delete(0, tk.END)
        entry_finer.delete(0, tk.END)
    except:
        messagebox.showerror("Error", "Invalid sieve data")


def refresh_listbox():
    listbox.delete(0, tk.END)
    for size, finer in sieve_data:
        listbox.insert(tk.END, f"{size:>8.3f} mm | {finer:>6.2f} %")


def load_csv():
    filepath = filedialog.askopenfilename(
        filetypes=[("CSV Files", "*.csv"), ("Text Files", "*.txt")]
    )
    if not filepath:
        return

    try:
        sieve_data.clear()
        with open(filepath, newline="") as f:
            reader = csv.reader(f)
            for row in reader:
                if not row:
                    continue
                try:
                    size = float(row[0])
                    finer = float(row[1])
                    sieve_data.append((size, finer))
                except ValueError:
                    continue

        sieve_data.sort(key=lambda x: x[0], reverse=True)
        refresh_listbox()

        output.delete("1.0", tk.END)
        output.insert(tk.END, f"Loaded {len(sieve_data)} points.\n")
        fig.clear()
        canvas.draw()
    except Exception as e:
        messagebox.showerror("Error", f"Error reading file: {e}")


def clear_table():
    sieve_data.clear()
    listbox.delete(0, tk.END)
    output.delete("1.0", tk.END)
    fig.clear()
    canvas.draw()


def log_interp(target_x, x1, y1, x2, y2):
    if x1 <= 0 or x2 <= 0 or target_x <= 0:
        return 0

    log_tx = math.log10(target_x)
    log_x1 = math.log10(x1)
    log_x2 = math.log10(x2)

    if log_x2 == log_x1:
        return y1

    return y1 + (y2 - y1) * (log_tx - log_x1) / (log_x2 - log_x1)


def get_percent_at_size(data, target_size):
    sizes = [d[0] for d in data]
    fines = [d[1] for d in data]

    if target_size in sizes:
        idx = sizes.index(target_size)
        return fines[idx]

    for i in range(len(sizes) - 1):
        D_large = sizes[i]
        D_small = sizes[i + 1]
        P_large = fines[i]
        P_small = fines[i + 1]

        if D_small < target_size < D_large:
            return log_interp(target_size, D_large, P_large, D_small, P_small)

    if target_size < sizes[-1] and len(sizes) >= 2:
        return log_interp(target_size, sizes[-2], fines[-2], sizes[-1], fines[-1])

    return 0


def get_size_at_percent(data, target_percent):
    sizes = [d[0] for d in data]
    fines = [d[1] for d in data]

    if target_percent < min(fines):
        return 0
    if target_percent > max(fines):
        return sizes[0]

    for i in range(len(fines) - 1):
        P_large = fines[i]
        P_small = fines[i + 1]
        D_large = sizes[i]
        D_small = sizes[i + 1]

        if P_small <= target_percent <= P_large:
            ratio = (
                (target_percent - P_large) / (P_small - P_large)
                if (P_small != P_large)
                else 0
            )
            log_d = math.log10(D_large) + ratio * (
                math.log10(D_small) - math.log10(D_large)
            )
            return 10**log_d
    return 0


def get_LL_PL():
    try:
        val_LL = entry_LL.get()
        val_PL = entry_PL.get()
        if not val_LL or not val_PL:
            return None, None
        return float(val_LL), float(val_PL)
    except:
        return None, None


def run_uscs():
    if len(sieve_data) < 2:
        messagebox.showerror("Error", "Enter at least 2 points")
        return

    data = sorted(sieve_data, key=lambda x: x[0], reverse=True)
    sizes = np.array([d[0] for d in data])
    fines = np.array([d[1] for d in data])

    fines_200 = get_percent_at_size(data, 0.075)
    passing_4 = get_percent_at_size(data, 4.75)

    fines_200 = max(0, min(100, fines_200))
    passing_4 = max(0, min(100, passing_4))

    gravel = 100 - passing_4
    sand = passing_4 - fines_200

    output.delete("1.0", tk.END)
    output.insert(tk.END, "=== GRAIN SIZE RESULTS ===\n")
    output.insert(tk.END, f"% Gravel = {gravel:.1f} %\n")
    output.insert(tk.END, f"% Sand   = {sand:.1f} %\n")
    output.insert(tk.END, f"% Fines  = {fines_200:.1f} % (< 0.075mm)\n\n")

    fig.clear()
    ax = fig.add_subplot(111)
    ax.semilogx(sizes, fines, "bo-", label="Data")
    ax.set_xlabel("Particle Size (mm)")
    ax.set_ylabel("Cumulative % Finer")
    ax.set_title("Grain Size Distribution")
    ax.grid(True, which="both", linestyle="--", alpha=0.5)
    ax.axvline(x=0.075, color="orange", linestyle="--", alpha=0.8, label="No.200")
    ax.legend()

    organic = var_org.get()

    if fines_200 < 50:
        D10 = get_size_at_percent(data, 10)
        D30 = get_size_at_percent(data, 30)
        D60 = get_size_at_percent(data, 60)

        Cu = D60 / D10 if D10 > 0 else 0
        Cc = (D30**2) / (D10 * D60) if (D10 > 0 and D60 > 0) else 0

        soil_main = "Gravel" if gravel > sand else "Sand"
        base = "G" if soil_main == "Gravel" else "S"
        well_graded = (
            (Cu >= 4 and 1 <= Cc <= 3) if base == "G" else (Cu >= 6 and 1 <= Cc <= 3)
        )

        LL, PL = get_LL_PL()
        fines_symbol = ""
        if LL is not None and PL is not None:
            PI = LL - PL
            A_line = 0.73 * (LL - 20)
            if (PI >= 7) and (PI >= A_line):
                fines_symbol = "C"
            elif (PI < 4) or (PI < A_line):
                fines_symbol = "M"
            else:
                fines_symbol = "M-C"

        output.insert(tk.END, "--- COARSE-GRAINED ---\n")
        output.insert(tk.END, f"D10={D10:.3f}, D30={D30:.3f}, D60={D60:.3f}\n")
        output.insert(tk.END, f"Cu={Cu:.2f}, Cc={Cc:.2f}\n\n")

        if fines_200 < 5:
            symbol = base + ("W" if well_graded else "P")
            name = f"{'Well' if well_graded else 'Poorly'} graded {soil_main}"
        elif fines_200 > 12:
            fx = "C" if "C" in fines_symbol else "M"
            symbol = base + fx
            name = f"{soil_main} with {'Clay' if fx == 'C' else 'Silt'}"
        else:
            p1 = base + ("W" if well_graded else "P")
            fx = "C" if "C" in fines_symbol else "M"
            symbol = f"{p1}-{base}{fx}"
            name = f"{soil_main} with fines (Dual)"

    else:
        LL, PL = get_LL_PL()
        if LL is None:
            messagebox.showerror("Need Data", "Fines >= 50%. Enter LL and PL.")
            return
        PI = LL - PL
        A_line = 0.73 * (LL - 20)

        output.insert(tk.END, "--- FINE-GRAINED ---\n")
        output.insert(tk.END, f"LL={LL}, PL={PL}, PI={PI:.1f}\n")

        if organic:
            symbol = "OH" if LL >= 50 else "OL"
            name = "Organic Soil"
        else:
            if LL >= 50:
                symbol = "CH" if PI >= A_line else "MH"
                name = "Fat Clay" if symbol == "CH" else "Elastic Silt"
            else:
                if (PI > 7) and (PI >= A_line):
                    symbol, name = "CL", "Lean Clay"
                elif (PI < 4) or (PI < A_line):
                    symbol, name = "ML", "Silt"
                else:
                    symbol, name = "CL-ML", "Silty Clay"

    output.insert(tk.END, "------------------------\n")
    output.insert(tk.END, f"SYMBOL : {symbol}\n")
    output.insert(tk.END, f"NAME   : {name}\n")
    canvas.draw()


root = tk.Tk()
root.title("USCS Soil Classification")

frame_input = tk.Frame(root)
frame_input.grid(row=0, column=0, columnspan=2, padx=5, pady=5, sticky="w")

tk.Label(frame_input, text="Size (mm):").pack(side=tk.LEFT)
entry_size = tk.Entry(frame_input, width=8)
entry_size.pack(side=tk.LEFT)

tk.Label(frame_input, text="% Finer:").pack(side=tk.LEFT)
entry_finer = tk.Entry(frame_input, width=8)
entry_finer.pack(side=tk.LEFT)

tk.Button(frame_input, text="Add Point", command=add_row).pack(side=tk.LEFT, padx=5)
tk.Button(frame_input, text="Load CSV", command=load_csv).pack(side=tk.LEFT, padx=2)
tk.Button(frame_input, text="Clear", command=clear_table).pack(side=tk.LEFT, padx=2)

listbox = tk.Listbox(root, width=40, height=8)
listbox.grid(row=1, column=0, columnspan=2, padx=5)

frame_att = tk.Frame(root)
frame_att.grid(row=2, column=0, columnspan=2, padx=5, pady=5, sticky="w")

tk.Label(frame_att, text="LL:").pack(side=tk.LEFT)
entry_LL = tk.Entry(frame_att, width=6)
entry_LL.pack(side=tk.LEFT, padx=2)

tk.Label(frame_att, text="PL:").pack(side=tk.LEFT)
entry_PL = tk.Entry(frame_att, width=6)
entry_PL.pack(side=tk.LEFT, padx=2)

var_org = tk.IntVar()
tk.Checkbutton(frame_att, text="Organic?", variable=var_org).pack(side=tk.LEFT, padx=5)

tk.Button(
    root,
    text="RUN CLASSIFICATION",
    command=run_uscs,
    bg="lightblue",
    font=("Arial", 10, "bold"),
).grid(row=3, column=0, columnspan=2, pady=5, sticky="ew", padx=5)

output = tk.Text(root, width=45, height=12)
output.grid(row=4, column=0, columnspan=2, padx=5, pady=5)

fig = plt.Figure(figsize=(5, 5), dpi=100)
canvas = FigureCanvasTkAgg(fig, master=root)
canvas.get_tk_widget().grid(row=0, column=2, rowspan=5, padx=5, pady=5)

root.mainloop()
